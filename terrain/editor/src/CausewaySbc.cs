using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    // Insert local indices at the end of the first part. Later parts keep
    // their original local streams, grids, attribute slots and BVHC bounds.
    internal byte[] AddCauseway(Causeway bank) {
        var d=Bytes;
        bool floor=Member.Leaf=="m01a07d-a-g00";
        Bin.Check(floor || Member.Leaf=="m01a07d-a-g00-shell" || Member.Leaf=="m01a07d-a-cam",
            "Additional geometry is restricted to Area 07");
        int nf=bank.Faces.Length,nv=bank.Points.Length;
        int links=Bin.I(d,120),faces=Bin.I(d,128),vertices=Bin.I(d,136);
        Bin.Check(Bin.I(d,116)==0 && Bin.I(d,124)==0 && Bin.I(d,132)==0 && Bin.I(d,140)==0
            && faces+nf<65535 && links+nf<65535 && vertices+nv<65535,"Unsupported first part");
        int linkAt=72+72*Parts,grid=Grid-40,table=grid+46;
        int nx=Bin.H(d,grid+40),nz=Bin.H(d,grid+42);
        int pool=table+8*nx*nz+4,boxes=pool+Bin.I(d,pool-4)*2;
        V low=V.Read(d,72),high=V.Read(d,88);
        var parts=d.Take(linkAt).ToArray();
        Bin.Set(parts,20,Links+nf);Bin.Set(parts,24,Faces.Length+nf);Bin.Set(parts,28,Points.Length+nv);
        for(int p=0;p<Parts;p++){
            int rec=72+72*p+(p==0?48:44);
            Bin.Set(parts,rec,Bin.I(d,rec)+nf);
            Bin.Set(parts,rec+8,Bin.I(d,rec+8)+nf);
            Bin.Set(parts,rec+16,Bin.I(d,rec+16)+nv);
        }
        var extraLinks=new byte[nf*10];
        var extraFaces=new byte[nf*32];var extraPoints=new byte[nv*16];
        var extraBoxes=new byte[nf*28];
        var cells=new List<ushort>[nx*nz];
        for(int i=0;i<cells.Length;i++) {
            cells[i]=new List<ushort>();
            int len=Bin.I(d,table+8*i),at=Bin.I(d,table+8*i+4);
            for(int k=0;k<len;k++)cells[i].Add((ushort)Bin.H(d,pool+2*(at+k)));
        }
        for(int i=0;i<nv;i++) {
            V p=bank.Points[i];
            Bin.Check(p.Equals(V.Min(p,high)) && p.Equals(V.Max(p,low)),"Earthwork outside "+Member.Leaf);
            p.Write(extraPoints,16*i);
        }
        var edges=new Dictionary<int,int>();
        for(int i=0;i<nf;i++){
            Tri t=bank.Faces[i];
            V a=t.Low(bank.Points),b=t.High(bank.Points);
            int slot=floor?(a.Z>=4490?10:11):0;
            FieldStreams.U16(extraLinks,10*i,faces+i);
            for(int k=2;k<=6;k+=2)FieldStreams.U16(extraLinks,10*i+k,65535);
            FieldStreams.U16(extraLinks,10*i+8,slot);
            t.Cross(bank.Points).Unit.Write(extraFaces,32*i);
            FieldStreams.U16(extraFaces,32*i+18,slot);
            for(int k=0;k<3;k++) {
                FieldStreams.U16(extraFaces,32*i+12+2*k,vertices+t[k]);
                int x=t[k],y=t[(k+1)%3];
                edges.Add(x*nv+y,t[(k+2)%3]);
            }
            var pad=new V(1,1,1);a-=pad;b+=pad;
            a.Write(extraBoxes,28*i);b.Write(extraBoxes,28*i+16);
            Bin.Set(extraBoxes,28*i+12,links+i);
            for(int x=PartCell(a.X,low.X,high.X,nx);x<=PartCell(b.X,low.X,high.X,nx);x++)
                for(int z=PartCell(a.Z,low.Z,high.Z,nz);z<=PartCell(b.Z,low.Z,high.Z,nz);z++)
                    cells[x+z*nx].Add((ushort)(links+i));
        }
        for(int i=0;i<nf;i++) {
            var t=bank.Faces[i];var n=t.Cross(bank.Points).Unit;
            for(int k=0;k<3;k++) {
                int opp;
                if(!edges.TryGetValue(t[(k+1)%3]*nv+t[k],out opp))continue;
                float delta=n.Dot(bank.Points[opp]-bank.Points[t[k]]);
                extraFaces[i*32+24+k]=(byte)(delta>5?4:2);
            }
        }
        var nextTable=new byte[cells.Length*8+4];var sequence=new List<ushort>();
        for(int x=0;x<nx;x++)for(int z=0;z<nz;z++) {
            int i=x+z*nx;
            Bin.Set(nextTable,8*i,cells[i].Count);
            Bin.Set(nextTable,8*i+4,sequence.Count);
            sequence.AddRange(cells[i]);
        }
        Bin.Set(nextTable,nextTable.Length-4,sequence.Count);
        Bin.Check((sequence.Count-Bin.I(d,pool-4))%2==0,"Changing the native box alignment");
        using(var s=new MemoryStream()){
            s.Write(parts,0,parts.Length);
            int at=linkAt+10*links;
            s.Write(d,linkAt,at-linkAt);s.Write(extraLinks,0,extraLinks.Length);
            int f=FaceAt+32*faces;
            s.Write(d,at,f-at);s.Write(extraFaces,0,extraFaces.Length);
            int v=VertAt+16*vertices;
            s.Write(d,f,v-f);s.Write(extraPoints,0,extraPoints.Length);
            s.Write(d,v,table-v);s.Write(nextTable,0,nextTable.Length);
            foreach(ushort k in sequence){s.WriteByte((byte)k);s.WriteByte((byte)(k>>8));}
            s.Write(d,boxes,28*links);s.Write(extraBoxes,0,extraBoxes.Length);
            int end=boxes+28*links;s.Write(d,end,d.Length-end);
            var result=s.ToArray();
            var verify=InspectField(result,Member);
            Bin.Check(verify.Original.SequenceEqual(Original.Take(vertices).Concat(bank.Points).Concat(Original.Skip(vertices))),
                "Inserted SBC vertices");
            for(int j=0;j<nf;j++){
                var t=verify.Faces[j+faces];
                for(int k=0;k<3;k++)Bin.Check(t[k]==bank.Faces[j][k]+vertices,"Inserted SBC topology");
            }
            return result;
        }
    }
}
}
