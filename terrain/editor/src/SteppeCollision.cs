using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// The m01 combat areas contain one grco grid per part. A link can address
// two faces. The lookup table, vertex indices and box IDs are all local to
// the part. Keep XZ, paired faces, supplementary parts and all opaque data.
sealed partial class Collision {
    public bool SteppeLayout;
    public bool[] Fixed;
    public int[] FaceBoxes;
    static int PartCell(float value,float low,float high,int count) {
        return Math.Max(0,Math.Min(count-1,(int)(((double)value-low)*count/((double)high-low))));
    }
    void Freeze(Tri t) {Fixed[t.A]=Fixed[t.B]=Fixed[t.C]=true;}
    void CheckSteppeIndex() {
        var d=Bytes;
        int grid=Grid-40,nextLink=0;
        Fixed=new bool[Original.Length];
        FaceBoxes=new int[Faces.Length];
        for(int part=0;part<Parts;part++) {
            int a=72+72*part;
            int first=Bin.I(d,a+44),n=Bin.I(d,a+48),face=Bin.I(d,a+52),nf=Bin.I(d,a+56);
            int start=Bin.I(d,a+60),size=Bin.I(d,a+64);
            bool supplemental=Bin.I(d,a+68)!=0;
            Bin.Check(first==nextLink && n>0 && n<=Links-first,"Invalid link range");
            nextLink+=n;
            V low=V.Read(d,a),high=V.Read(d,a+16);
            Bin.Check(Bin.Name(d,grid,4)=="grco" && V.Read(d,grid+8).Equals(low) &&
                V.Read(d,grid+24).Equals(high) && high.X>low.X && high.Z>low.Z,"Part grid bounds mismatch");
            for(int i=start;i<start+size;i++) {
                Bin.Check(Original[i].Y>=low.Y && Original[i].Y<=high.Y,"SBC outside part");
                if(supplemental || Original[i].Y<=low.Y || Original[i].Y>=high.Y)Fixed[i]=true;
                if(Points[i].Y!=Original[i].Y)Bin.Check(!Fixed[i] && Points[i].Y>low.Y && Points[i].Y<high.Y,
                    "Edit touches a supplementary part or its bounds");
            }
            if(supplemental)for(int i=0;i<Original.Length;i++) {
                var p=Original[i];
                if(p.X>=low.X-200 && p.X<=high.X+200 && p.Z>=low.Z-200 && p.Z<=high.Z+200 &&
                    p.Y>=low.Y-600 && p.Y<=high.Y+600)Fixed[i]=true;
            }
            int width=Bin.H(d,grid+40),height=Bin.H(d,grid+42);
            Bin.Check(width==Math.Max(1,(int)((high.X-low.X)/300)) && height==Math.Max(1,(int)((high.Z-low.Z)/300)) &&
                width<=128 && height<=128 && Bin.H(d,grid+44)==257,"Unknown grid mode");
            int table=grid+46,pool=table+width*height*8+4,count=Bin.I(d,pool-4);
            int boxes=checked(pool+count*2);
            Bin.Check(count>0 && boxes+28L*n<=d.Length,"Bad grid pool");
            var expected=Enumerable.Range(0,width*height).Select(i=>new List<int>()).ToArray();
            for(int j=0;j<n;j++) {
                int link=72+72*Parts+10*(first+j),t=Bin.H(d,link),s=Bin.H(d,link+2);
                int box=boxes+28*j;
                Bin.Check(t<nf && Bin.I(d,box+12)==j && FaceBoxes[face+t]==0,"Part box ID");
                FaceBoxes[face+t]=box;
                V min=Faces[face+t].Low(Original),max=Faces[face+t].High(Original);
                if(s!=65535) {
                    Bin.Check(s<nf && FaceBoxes[face+s]==0,"Secondary link ID");
                    FaceBoxes[face+s]=box;
                    Freeze(Faces[face+t]);Freeze(Faces[face+s]);
                    min=V.Min(min,Faces[face+s].Low(Original));max=V.Max(max,Faces[face+s].High(Original));
                }
                V lo=V.Read(d,box),hi=V.Read(d,box+16);
                var dl=min-lo;var dh=hi-max;
                foreach(float pad in new[]{dl.X,dl.Y,dl.Z,dh.X,dh.Y,dh.Z})
                    Bin.Check(Math.Min(Math.Abs(pad-1),Math.Abs(pad-2))<0.002f,"Unknown part padding");
                for(int z=PartCell(lo.Z,low.Z,high.Z,height);z<=PartCell(hi.Z,low.Z,high.Z,height);z++)
                    for(int x=PartCell(lo.X,low.X,high.X,width);x<=PartCell(hi.X,low.X,high.X,width);x++)
                        expected[z*width+x].Add(j);
            }
            int total=0;
            for(int i=0;i<expected.Length;i++) {
                int length=Bin.I(d,table+8*i),offset=Bin.I(d,table+8*i+4);
                Bin.Check(length==expected[i].Count && offset>=0 && offset<=count-length,"Part cell count");
                var actual=new HashSet<int>();
                for(int k=0;k<length;k++)actual.Add(Bin.H(d,pool+2*(offset+k)));
                Bin.Check(actual.SetEquals(expected[i]),"Part cell links");
                total+=length;
            }
            Bin.Check(total==count,"Part cell pool size");
            grid=boxes+n*28;
        }
        int nodes=Bin.I(d,grid+48);
        // The suspended floor in Sunken Hollow 06 has up to six switched
        // parts. Its four grids have distinct, reproducible BVHC shapes.
        bool suspended=Member.Leaf.StartsWith("m02a06d-a-") && Parts>1;
        bool sand=(Member.Leaf.StartsWith("m17a05d-a-") || Member.Leaf.StartsWith("m18a05d-a-")) && Parts>1;
        int sandParts=Member.Leaf.EndsWith("g00-shell")?(Member.Leaf.StartsWith("m17")?7:9):6;
        bool hierarchy=sand?Parts==sandParts && nodes==(Parts+1)/2:suspended?
            (Parts==(Member.Leaf.EndsWith("g00-shell")?6:7) && nodes==(Member.Leaf.EndsWith("w00-shell")?4:3)):
            (nodes==1 || nodes==2);
        Bin.Check(FaceBoxes.All(x=>x!=0) && nextLink==Links && hierarchy &&
            grid+64+112*nodes==d.Length && Bin.Name(d,grid,4)=="BVHC" && Bin.I(d,grid+4)==2008120100 &&
            V.Read(d,grid+16).Equals(V.Read(d,40)) && V.Read(d,grid+32).Equals(V.Read(d,56)),"Incomplete part grids");
        // Build a separate editor lookup in ascending face order. This never
        // replaces the native per-part grids checked above.
        if(cells==null) {
            var lookup=Enumerable.Range(0,66*66).Select(i=>new List<int>()).ToArray();
            for(int f=0;f<Faces.Length;f++) {
                V lo=Faces[f].Low(Original),hi=Faces[f].High(Original);
                for(int z=Cell(lo.Z-1);z<=Cell(hi.Z+1);z++)for(int x=Cell(lo.X-1);x<=Cell(hi.X+1);x++)
                    lookup[z*66+x].Add(f);
            }
            cells=lookup.Select(l=>l.ToArray()).ToArray();
        }
    }
    // Preserve both endpoint heights on a type 0 edge. A third vertex may
    // change the adjacent floor slope. Keep the entire face for type 1 and
    // for ambiguous adjacency with any non-zero tag.
    int CheckSteppeEdges(byte[] output,bool brush=true) {
        Bin.Check(Fixed!=null,"Check the per-part grids first");
        var sides=new Dictionary<long,List<int>>();
        for(int i=0;i<Faces.Length;i++) {
            if(Normals[i].Y<0.65f)Freeze(Faces[i]);
            for(int k=0;k<3;k++) {
                int a=Faces[i][k],b=Faces[i][(k+1)%3];
                long key=((long)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);
                List<int> list;
                if(!sides.TryGetValue(key,out list))sides.Add(key,list=new List<int>());
                list.Add(3*i+k);
            }
        }
        int known=0;
        foreach(var list in sides.Values) {
            if(list.Count!=2 && list.Any(id=>Bytes[FaceAt+32*(id/3)+24+id%3]!=0)) {
                foreach(int id in list)Freeze(Faces[id/3]);
                continue;
            }
            foreach(int id in list) {
                int f=id/3,k=id%3,pos=FaceAt+32*f+24+k;
                var t=Faces[f];
                byte tag=Bytes[pos];
                if(tag==0){Fixed[t[k]]=Fixed[t[(k+1)%3]]=true;continue;}
                if(tag==1){Freeze(t);continue;}
                int peer=list[0]==id?list[1]:list[0],opp=Faces[peer/3][(peer%3+2)%3];
                Bin.Check(Edge(f,k,opp,Original)==tag,"Unconfirmed edge on "+Member.Leaf+" face "+f);
                if(output!=null && (t.Changed(Original,Points) || !Points[opp].Equals(Original[opp])))
                    output[pos]=Edge(f,k,opp,Points);
                known++;
            }
        }
        if(output!=null && brush)for(int i=0;i<Points.Length;i++)if(Fixed[i])
            Bin.Check(Points[i].Y==Original[i].Y,"Protected point "+i+" on "+Member.Leaf);
        return known;
    }
}
}
