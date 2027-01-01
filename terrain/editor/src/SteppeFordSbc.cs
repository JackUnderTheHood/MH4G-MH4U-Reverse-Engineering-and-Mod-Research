using System;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    // Keep controller role identities and the native BVHC layout. None of
    // the surveyed stock parts is empty. The smallest uses two triangles
    // and four vertices. Use that layout for an inert, vertical marker per
    // retired role, outside the playable XZ footprint. The marker has no
    // projected floor. No former bridge triangles or grid links survive.
    internal byte[] RemoveSpans(out int staticFaceShift){
        Bin.Check(SteppeLayout && Member.Leaf.StartsWith("m01a04d-a-") && (Parts==3 || Parts==5),
            "Unknown crossing collision");
        int first=72+72*Parts;
        int[] records=Enumerable.Range(0,Parts).Select(j=>72+72*j).ToArray();
        int main=records.Single(r=>Bin.I(Bytes,r+68)==0);
        var ids=records.Select(r=>Bin.I(Bytes,r+68)).OrderBy(n=>n);
        Bin.Check(ids.SequenceEqual(Parts==3?new[]{0,1,3}:new[]{0,1,2,3,4}),"Crossing roles changed");
        int nl=Bin.I(Bytes,main+48)+2*(Parts-1),nf=Bin.I(Bytes,main+56)+2*(Parts-1),
            nv=Bin.I(Bytes,main+64)+4*(Parts-1);
        int fa=first+10*nl,va=fa+32*nf,attr=va+16*nv,attrBytes=32*Bin.H(Bytes,18);
        int[] grids=new int[Parts+1];
        grids[0]=Grid-40;
        for(int j=0;j<Parts;j++){
            int g=grids[j],end=g+46+8*Bin.H(Bytes,g+40)*Bin.H(Bytes,g+42);
            grids[j+1]=end+4+2*Bin.I(Bytes,end)+28*Bin.I(Bytes,records[j]+48);
        }
        int slot=Member.Leaf.EndsWith("-w00")?11:0;
        int fixedPart=(main-72)/72;
        const int cellBytes=46+8+4+4+56;
        int cursor=attr+attrBytes;
        int tree=cursor+grids[fixedPart+1]-grids[fixedPart]+cellBytes*(Parts-1);
        byte[] d=new byte[tree+Bytes.Length-grids[Parts]];
        Buffer.BlockCopy(Bytes,0,d,0,first);
        Buffer.BlockCopy(Bytes,Grid-40-attrBytes,d,attr,attrBytes);
        Buffer.BlockCopy(Bytes,grids[Parts],d,tree,d.Length-tree);
        Bin.Set(d,20,nl);Bin.Set(d,24,nf);Bin.Set(d,28,nv);
        V lo=new V(-4480,-1380,-5312),hi=new V(-4416,-1316,-5248);
        V[] point={lo,hi,new V(lo.X,hi.Y,lo.Z),new V(hi.X,lo.Y,hi.Z)};
        V rootMin=V.Read(Bytes,main),rootMax=V.Read(Bytes,main+16);
        Bin.Check(rootMin.Equals(V.Min(lo,rootMin)) && rootMax.Equals(V.Max(hi,rootMax)) &&
            rootMin.Equals(V.Read(Bytes,40)) && rootMax.Equals(V.Read(Bytes,56)),"Unexpected static bounds");
        int li=0,fi=0,vi=0;
        for(int j=0;j<Parts;j++){
            int r=records[j],a=first+10*li,b=fa+32*fi,c=va+16*vi;
            Bin.Set(d,r+44,li);Bin.Set(d,r+52,fi);Bin.Set(d,r+60,vi);
            if(r==main){
                int links=Bin.I(Bytes,r+48),faces=Bin.I(Bytes,r+56),vertices=Bin.I(Bytes,r+64);
                Buffer.BlockCopy(Bytes,first+10*Bin.I(Bytes,r+44),d,a,10*links);
                Buffer.BlockCopy(Bytes,FaceAt+32*Bin.I(Bytes,r+52),d,b,32*faces);
                Buffer.BlockCopy(Bytes,VertAt+16*Bin.I(Bytes,r+60),d,c,16*vertices);
                int len=grids[j+1]-grids[j];
                Buffer.BlockCopy(Bytes,grids[j],d,cursor,len);
                cursor+=len;li+=links;fi+=faces;vi+=vertices;
                continue;
            }
            lo.Write(d,r);hi.Write(d,r+16);
            Bin.Set(d,r+48,2);Bin.Set(d,r+56,2);Bin.Set(d,r+64,4);
            for(int i=0;i<4;i++)point[i].Write(d,c+16*i);
            Buffer.BlockCopy(Bytes,grids[j],d,cursor,46);
            lo.Write(d,cursor+8);hi.Write(d,cursor+24);
            FieldStreams.U16(d,cursor+40,1);FieldStreams.U16(d,cursor+42,1);
            Bin.Set(d,cursor+46,2);Bin.Set(d,cursor+50,0);Bin.Set(d,cursor+54,2);
            FieldStreams.U16(d,cursor+58,0);FieldStreams.U16(d,cursor+60,1);
            for(int i=0;i<2;i++){
                var t=i==0?new Tri(0,1,2,j):new Tri(0,3,1,j);
                int link=a+i*10,face=b+i*32,box=cursor+62+i*28;
                FieldStreams.U16(d,link,i);FieldStreams.U16(d,link+8,slot);
                for(int k=1;k<4;k++)FieldStreams.U16(d,link+2*k,65535);
                t.Cross(point).Unit.Write(d,face);
                for(int k=0;k<3;k++)FieldStreams.U16(d,face+12+2*k,t[k]);
                FieldStreams.U16(d,face+18,slot);
                (lo-new V(1,1,1)).Write(d,box);Bin.Set(d,box+12,i);
                (hi+new V(1,1,1)).Write(d,box+16);
            }
            cursor+=cellBytes;li+=2;fi+=2;vi+=4;
        }
        // The stock four-lane trees isolate the fixed part. The other
        // lanes are duplicate leaves or unions of switch parts only.
        int moving=0;
        for(int at=tree+64;at<d.Length;at+=112)for(int i=at+16;i<at+32;i+=4){
            V a=new V(Bin.F(d,i),Bin.F(d,i+16),Bin.F(d,i+32));
            V b=new V(Bin.F(d,i+48),Bin.F(d,i+64),Bin.F(d,i+80));
            if(a.Equals(rootMin) && b.Equals(rootMax))continue;
            Bin.Check(a.X> -500 && b.X<2400 && a.Z> -1800 && b.Z<600,"Unrecognized switch lane");
            Bin.Set(d,i,lo.X);Bin.Set(d,i+16,lo.Y);Bin.Set(d,i+32,lo.Z);
            Bin.Set(d,i+48,hi.X);Bin.Set(d,i+64,hi.Y);Bin.Set(d,i+80,hi.Z);moving++;
        }
        Bin.Check(cursor==tree && li==nl && fi==nf && vi==nv &&
            (Parts==3?moving==2:moving==6 || moving==7),"Incomplete switch rewrite");
        // The packed slots before the bed have fewer faces. Shift the
        // absolute preview indices without changing any static triangle.
        staticFaceShift=Bin.I(d,main+52)-Bin.I(Bytes,main+52);
        return d;
    }
}
}
