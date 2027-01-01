using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    void BoundsWord(byte[] d,int at,float lo,float hi,float nextLo,float nextHi){
        if(lo!=nextLo)Bin.Set(d,at,nextLo-(float)Math.Round(lo-Bin.F(Bytes,at)));
        if(hi!=nextHi)Bin.Set(d,at+16,nextHi+(float)Math.Round(Bin.F(Bytes,at+16)-hi));
    }
    // Horizontal motion changes the covered cells. Rebuild the table and pool from link
    // boxes, keeping complete native links, face IDs, material tags and
    // switch grids. Fixed outer limits leave the BVHC extents valid.
    internal Collision ValleyGrid(){return RebuildGrid(false);}
    Collision RebuildGrid(bool sealPond){
        bool mount=Member.Leaf.StartsWith("m05a03d-a-") || Member.Leaf.StartsWith("m05a05d-a-");
        bool rim=sealPond && Parts==1 && Changes==53 &&
            (Member.Leaf=="m02a09d-a-g00" || Member.Leaf=="m02a09d-a-g00-shell");
        Bin.Check(SteppeLayout && FaceBoxes!=null && AreaCatalog.Layer(Member.Leaf) &&
            (rim || (mount && Parts==1) || Member.Leaf.StartsWith("m17a10d-") || Member.Leaf.StartsWith("m18a10d-")),
            "Expected a reviewed horizontal layout");
        int part=StaticPart(),rec=72+part*72,link=72+72*Parts+Bin.I(Bytes,rec+44)*10;
        int first=Bin.I(Bytes,rec+52),links=Bin.I(Bytes,rec+48);
        int start=Bin.I(Bytes,rec+60),end=start+Bin.I(Bytes,rec+64);
        V low=V.Read(Bytes,rec),high=V.Read(Bytes,rec+16);
        var d=(byte[])Bytes.Clone();
        if(mount)ExpandTerraceBounds(d,false);
        for(int i=0;i<Points.Length;i++){
            V a=Original[i],p=Points[i];
            if(p.Equals(a))continue;
            Bin.Check(i>=start && i<end && (rim?
                p.Y==a.Y && p.DistanceXZ(a)<.07f && p.X>=low.X && p.X<=high.X && p.Z>=low.Z && p.Z<=high.Z:
                mount?
                p.X==a.X && p.Z>=low.Z && p.Z<=high.Z && Math.Abs(p.Z-a.Z)<1650 &&
                p.Y>=Bin.F(d,rec+4) && p.Y<=Bin.F(d,rec+20):
                a.Y==p.Y && a.Z==p.Z && p.X>=low.X && p.X<=high.X),
                "Shelf exceeds its original part bounds");
            p.Write(d,VertAt+16*i);
        }
        for(int i=0;i<Faces.Length;i++){
            var t=Faces[i];
            if(t.Part!=part || !t.Changed(Original,Points))continue;
            V n=t.Cross(Points).Unit;
            Bin.Check(n.Dot(Normals[i])>.0001f && n.Length>.999f &&
                (Math.Abs(t.Cross(Original).Y)<=1 || n.Y*Normals[i].Y>0), "Inverted field face "+Member.Leaf+" "+i);
            n.Write(d,FaceAt+32*i);
        }
        CheckSteppeEdges(d,false);
        int grid=Grid-40;
        for(int j=0;j<part;j++){
            int size=grid+46+8*Bin.H(Bytes,grid+40)*Bin.H(Bytes,grid+42);
            grid=size+4+2*Bin.I(Bytes,size)+28*Bin.I(Bytes,120+72*j);
        }
        int width=Bin.H(Bytes,grid+40),height=Bin.H(Bytes,grid+42);
        int table=grid+46,pool=table+width*height*8+4,count=Bin.I(Bytes,pool-4);
        var index=Enumerable.Range(0,width*height).Select(j=>new List<int>()).ToArray();
        int total=0;
        for(int i=0;i<links;i++){
            int a=first+Bin.H(Bytes,link+10*i),b=Bin.H(Bytes,link+10*i+2);
            int box=FaceBoxes[a];
            Bin.Check(box==pool+count*2+i*28,"Unexpected valley link ID");
            V from=Faces[a].Low(Original),to=Faces[a].High(Original);
            V changedLow=Faces[a].Low(Points),changedHigh=Faces[a].High(Points);
            if(b!=65535){
                var t=Faces[first+b];
                from=V.Min(from,t.Low(Original));to=V.Max(to,t.High(Original));
                changedLow=V.Min(changedLow,t.Low(Points));changedHigh=V.Max(changedHigh,t.High(Points));
            }
            BoundsWord(d,box,from.X,to.X,changedLow.X,changedHigh.X);
            BoundsWord(d,box+4,from.Y,to.Y,changedLow.Y,changedHigh.Y);
            BoundsWord(d,box+8,from.Z,to.Z,changedLow.Z,changedHigh.Z);
            V lo=V.Read(d,box),hi=V.Read(d,box+16);
            for(int z=PartCell(lo.Z,low.Z,high.Z,height);z<=PartCell(hi.Z,low.Z,high.Z,height);z++)
                for(int x=PartCell(lo.X,low.X,high.X,width);x<=PartCell(hi.X,low.X,high.X,width);x++){
                    index[z*width+x].Add(i);total++;
                }
        }
        var result=new byte[checked(d.Length+(total-count)*2)];
        Buffer.BlockCopy(d,0,result,0,table);
        Buffer.BlockCopy(d,pool+count*2,result,pool+total*2,d.Length-pool-count*2);
        Bin.Set(result,pool-4,total);
        int offset=0;
        for(int x=0;x<width;x++)for(int z=0;z<height;z++){
            int id=z*width+x,at=table+id*8;
            Bin.Set(result,at,index[id].Count);Bin.Set(result,at+4,offset);
            foreach(int j in index[id])FieldStreams.U16(result,pool+2*offset++,j);
        }
        var check=InspectField(result,Member);
        Bin.Check(offset==total && check.Original.SequenceEqual(Points) && check.Faces.SequenceEqual(Faces),
            "Valley grid read-back");
        return check;
    }
}
}
