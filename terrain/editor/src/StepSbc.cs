using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Modify one part per pass. Retain every unrelated link,
// including the two-triangle links used by the native wall strips.
sealed class StepSbc {
    public readonly Collision Source;
    internal byte[] Actions=new byte[0];
    public readonly List<V> Points;
    public readonly List<Tri> Faces;
    public readonly List<int> Slots;
    public readonly HashSet<int> NewFaces=new HashSet<int>();
    public readonly int Part,VertexStart,FaceStart,LinkStart,VertexCount,FaceCount,LinkCount;
    readonly Queue<int> replace;
    public StepSbc(Collision src,int[] remove,int role=0){
        Source=src;
        Bin.Check(src.Member.Leaf.StartsWith("m01a08d-a-") || src.Member.Leaf.StartsWith("m01a04d-a-") ||
            src.Member.Leaf=="m01a09d-a-g00-shell" || src.Member.Leaf=="m01a07d-a-g00" ||
            src.Member.Leaf=="m01a07d-a-g00-shell" ||
            src.Member.Leaf=="m15a02d-a-w00" || AreaFit.ShellSamples(src.Member.Leaf)>0 ||
            (new[]{"m04a09","m02a06","m15a01","m02a01"}.Contains(src.Member.Leaf.Split('d')[0]) &&
             AreaCatalog.Layer(src.Member.Leaf) && !src.Member.Leaf.EndsWith("-cam")),
            "Unexpected step layer");
        Bin.Check(role==0 || (role==4 && remove.Length==0 &&
            (src.Member.Leaf=="m01a04d-a-w00" || src.Member.Leaf=="m01a04d-a-w00-shell")),
            "Only the exposed west bridge end accepts a second pass");
        Part=Enumerable.Range(0,src.Parts).Single(j=>Bin.I(src.Bytes,140+72*j)==role);
        int rec=72+72*Part;
        VertexStart=Bin.I(src.Bytes,rec+60);VertexCount=Bin.I(src.Bytes,rec+64);
        FaceStart=Bin.I(src.Bytes,rec+52);FaceCount=Bin.I(src.Bytes,rec+56);
        LinkStart=Bin.I(src.Bytes,rec+44);LinkCount=Bin.I(src.Bytes,rec+48);
        Points=src.Original.Skip(VertexStart).Take(VertexCount).ToList();
        Faces=src.Faces.Skip(FaceStart).Take(FaceCount)
            .Select(t=>new Tri(t.A-VertexStart,t.B-VertexStart,t.C-VertexStart,0)).ToList();
        Slots=Enumerable.Range(FaceStart,FaceCount).Select(i=>FieldLayout.Slot(src,i)).ToList();
        replace=new Queue<int>(remove);
    }
    // A part can have unrelated paired links ahead of the local cuts.
    // Resolve every replacement to a single existing link. Keep the paired
    // links and their order intact, even when face and link numbers differ.
    internal int LinkFor(int i){
        if(i>=FaceCount)return LinkCount+i-FaceCount;
        if(LinkCount==FaceCount)return i;
        int first=72+72*Source.Parts+10*LinkStart;
        return Enumerable.Range(0,LinkCount).Single(j=>Bin.H(Source.Bytes,first+10*j)==i &&
            Bin.H(Source.Bytes,first+10*j+2)==65535);
    }
    public void Replace(IEnumerable<int> ids){foreach(int i in ids)replace.Enqueue(i);}
    public int Add(V p){Points.Add(p);return Points.Count-1;}
    public void Face(int a,int b,int c,int slot){
        var t=new Tri(a,b,c,0);
        if(replace.Count!=0){
            int i=replace.Dequeue();
            int at=72+72*Source.Parts+10*(LinkStart+LinkFor(i));
            Bin.Check(i>=0 && i<FaceCount && Bin.H(Source.Bytes,at)==i &&
                Bin.H(Source.Bytes,at+2)==65535,"Expected a single triangle link");
            NewFaces.Add(i);Faces[i]=t;Slots[i]=slot;
        }else{
            NewFaces.Add(Faces.Count);Faces.Add(t);Slots.Add(slot);
        }
    }
    public byte[] Write(){
        Bin.Check(replace.Count==0,"Incomplete step ring");
        return Source.EncodeStep(this);
    }
}

sealed partial class Collision {
    internal byte[] EncodeStep(StepSbc fit){
        var p=fit.Points.ToArray();var f=fit.Faces;
        int rec=72+72*fit.Part,first=72+72*Parts;
        int more=f.Count-fit.FaceCount,added=p.Length-fit.VertexCount,n=fit.LinkCount+more;
        int oldGrid=Grid-40;
        for(int j=0;j<fit.Part;j++){
            int cells=Bin.H(Bytes,oldGrid+40)*Bin.H(Bytes,oldGrid+42);
            int endPool=oldGrid+46+8*cells;
            oldGrid=endPool+4+2*Bin.I(Bytes,endPool)+28*Bin.I(Bytes,120+72*j);
        }
        int width=Bin.H(Bytes,oldGrid+40),height=Bin.H(Bytes,oldGrid+42);
        int oldPool=oldGrid+46+width*height*8+4;
        int oldEnd=oldPool+2*Bin.I(Bytes,oldPool-4)+28*fit.LinkCount;
        var cellsById=Enumerable.Range(0,width*height).Select(k=>new List<int>()).ToArray();
        var boxes=new byte[n*28];var pad=new V(1,1,1);
        V low=V.Read(Bytes,rec),high=V.Read(Bytes,rec+16);
        Bin.Check(fit.Source==this && Bin.Name(Bytes,oldGrid,4)=="grco" && n<65535 &&
            f.Count<65535 && p.Length<65535 && more>=0 && added>=0,"Unknown step index");
        int linkAt=first+10*fit.LinkStart;
        for(int i=0;i<n;i++){
            int box=i*28;
            int face=i<fit.LinkCount?Bin.H(Bytes,linkAt+10*i):fit.FaceCount+i-fit.LinkCount;
            if(fit.NewFaces.Contains(face)){
                var t=f[face];
                Bin.Check(t.Low(p).Equals(V.Max(low,t.Low(p))) && t.High(p).Equals(V.Min(high,t.High(p))),
                    "Step outside source envelope");
                (t.Low(p)-pad).Write(boxes,box);(t.High(p)+pad).Write(boxes,box+16);
                Bin.Set(boxes,box+12,i);
            }else Buffer.BlockCopy(Bytes,FaceBoxes[fit.FaceStart+face],boxes,box,28);
            V a=V.Read(boxes,box),b=V.Read(boxes,box+16);
            for(int x=PartCell(a.X,low.X,high.X,width);x<=PartCell(b.X,low.X,high.X,width);x++)
                for(int z=PartCell(a.Z,low.Z,high.Z,height);z<=PartCell(b.Z,low.Z,high.Z,height);z++)
                    cellsById[x+z*width].Add(i);
        }
        int total=cellsById.Sum(c=>c.Count);
        int fa=FaceAt+10*more+32*fit.FaceStart,va=VertAt+42*more+16*fit.VertexStart;
        int gr=oldGrid+42*more+16*added+fit.Actions.Length,table=gr+46,end=table+width*height*8,pool=end+4;
        int suffix=pool+2*total+boxes.Length;
        var d=new byte[suffix+Bytes.Length-oldEnd];
        // Insert only inside the selected part. The other parts use their
        // original local indices, link structures, cell pools and boxes.
        int oldL=linkAt+10*fit.LinkCount,oldF=FaceAt+32*(fit.FaceStart+fit.FaceCount);
        int oldV=VertAt+16*(fit.VertexStart+fit.VertexCount);
        Buffer.BlockCopy(Bytes,0,d,0,oldL);
        Buffer.BlockCopy(Bytes,oldL,d,oldL+10*more,oldF-oldL);
        Buffer.BlockCopy(Bytes,oldF,d,oldF+42*more,oldV-oldF);
        int attr=VertAt+16*Original.Length+32*Bin.H(Bytes,18);
        Bin.Check(attr<=oldGrid && fit.Actions.Length<=128 && fit.Actions.Length%32==0,"Unexpected ledge attributes");
        int growth=42*more+16*added;
        Buffer.BlockCopy(Bytes,oldV,d,oldV+growth,attr-oldV);
        Buffer.BlockCopy(fit.Actions,0,d,attr+growth,fit.Actions.Length);
        Buffer.BlockCopy(Bytes,attr,d,attr+growth+fit.Actions.Length,oldGrid+46-attr);
        FieldStreams.U16(d,18,Bin.H(Bytes,18)+fit.Actions.Length/32);
        Buffer.BlockCopy(Bytes,oldEnd,d,suffix,Bytes.Length-oldEnd);
        Bin.Set(d,20,Links+more);Bin.Set(d,24,Faces.Length+more);Bin.Set(d,28,Original.Length+added);
        for(int k=fit.Part;k<Parts;k++){
            int at=72+72*k+(k==fit.Part?48:44);
            Bin.Set(d,at,Bin.I(Bytes,at)+more);Bin.Set(d,at+8,Bin.I(Bytes,at+8)+more);
            Bin.Set(d,at+16,Bin.I(Bytes,at+16)+added);
        }
        for(int j=0;j<p.Length;j++)p[j].Write(d,va+16*j);
        foreach(int i in fit.NewFaces){
            int at=fa+32*i,link=linkAt+10*fit.LinkFor(i);
            int slot=fit.Slots[i];
            Bin.Check(slot>=0 && slot<Bin.H(d,18),"Missing terrain material");
            FieldStreams.U16(d,link,i);FieldStreams.U16(d,link+8,slot);
            for(int j=1;j<4;j++)FieldStreams.U16(d,link+2*j,65535);
            var t=f[i];var normal=t.Cross(p).Unit;
            Bin.Check(normal.Length>.9999,"Invalid step face");
            normal.Write(d,at);
            for(int j=0;j<3;j++)FieldStreams.U16(d,at+12+2*j,t[j]);
            FieldStreams.U16(d,at+18,slot);
        }
        // A zero flag on an authored boundary stays zero. Recompute both
        // neighbours of a cut, including those outside the replacement ring.
        var edges=new Dictionary<long,List<int>>();
        for(int i=0;i<f.Count;i++)for(int k=0;k<3;k++){
            int a=f[i][k],b=f[i][(k+1)%3];
            long key=((long)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);
            List<int> ids;
            if(!edges.TryGetValue(key,out ids))edges.Add(key,ids=new List<int>());
            ids.Add(3*i+k);
        }
        // Cutting one sheet can turn a former four-way seam into a
        // two-face edge even if neither surviving face was replaced.
        var retired=new HashSet<long>();
        foreach(int index in fit.NewFaces.Where(id=>id<fit.FaceCount)){
            var t=Faces[fit.FaceStart+index];
            for(int j=0;j<3;j++){
                int a=t[j]-fit.VertexStart,b=t[(j+1)%3]-fit.VertexStart;
                retired.Add(((long)Math.Min(a,b)<<32)|(uint)Math.Max(a,b));
            }
        }
        foreach(var item in edges){
            var pair=item.Value;
            if(!pair.Any(id=>fit.NewFaces.Contains(id/3)) && !(pair.Count==2 && retired.Contains(item.Key)))continue;
            if(pair.Count>2){
                // Native material seams can join three independent sheets.
                // Permit this only at an unchanged edge with zero flags.
                var tri=f[pair[0]/3];int k=pair[0]%3;
                int a=tri[k]+fit.VertexStart,b=tri[(k+1)%3]+fit.VertexStart;
                int matches=0;
                foreach(int i in Enumerable.Range(fit.FaceStart,fit.FaceCount))for(int j=0;j<3;j++){
                    int x=Faces[i][j],y=Faces[i][(j+1)%3];
                    if(((x==a && y==b) || (x==b && y==a)) && Bytes[FaceAt+32*i+24+j]==0)matches++;
                }
                Bin.Check(matches==pair.Count,"Non-manifold step edge "+Member.Leaf+" "+a+"/"+b);
                foreach(int id in pair)d[fa+32*(id/3)+24+id%3]=0;
                continue;
            }
            foreach(int id in pair){
                int i=id/3,k=id%3,pos=fa+32*i+24+k;
                bool fresh=fit.NewFaces.Contains(i);
                if(pair.Count==1){d[pos]=0;continue;}
                int other=pair[0]==id?pair[1]:pair[0],j=other/3;
                if(!fresh && d[pos]<2)continue;
                if(fresh && !fit.NewFaces.Contains(j) && d[fa+32*j+24+other%3]==0){d[pos]=0;continue;}
                if(fit.Slots[i]!=fit.Slots[j] && fresh){d[pos]=0;continue;}
                int opposite=f[j][(other%3+2)%3];
                d[pos]=(byte)(f[i].Cross(p).Unit.Dot(p[opposite]-p[f[i][k]])>5?4:2);
            }
        }
        int offset=0;Bin.Set(d,end,total);
        for(int x=0;x<width;x++)for(int z=0;z<height;z++){
            int cell=x+z*width,at=table+cell*8;
            Bin.Set(d,at,cellsById[cell].Count);Bin.Set(d,at+4,offset);
            foreach(int id in cellsById[cell])FieldStreams.U16(d,pool+2*offset++,id);
        }
        Buffer.BlockCopy(boxes,0,d,pool+2*total,boxes.Length);
        var read=InspectField(d,Member);
        int start=fit.VertexStart;
        Bin.Check(read.Original.SequenceEqual(Original.Take(start).Concat(p).Concat(Original.Skip(start+fit.VertexCount))) &&
            read.Faces.Skip(fit.FaceStart).Take(f.Count).SequenceEqual(f.Select(t=>
                new Tri(start+t.A,start+t.B,start+t.C,fit.Part))),"Step collision read-back");
        return d;
    }
}
}
