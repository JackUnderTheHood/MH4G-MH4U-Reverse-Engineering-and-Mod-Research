using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
static class EarthworkModel {
    // Extend the existing soil batch. No new material, texture, placement or
    // draw group is required. Extra strip indices use degenerate connectors.
    public static byte[] Append(Model m,Causeway bank) {return Append(m,bank.Points,bank.Faces,false);}
    public static byte[] Append(Model m,LevelFloor floor) {return Append(m,floor.Points,floor.Faces,true);}
    internal static byte[] Append(Model m,V[] points,Tri[] faces,bool single) {
        byte[] d=m.Bytes;
        int id=Causeway.Host;
        var group=m.Groups[id];
        int ib=Bin.I(d,60);
        int tail=group.IndexStart+group.IndexCount;
        int start=group.Base+group.Count,nv=points.Length;
        Bin.Check(m.Member.Leaf=="m01a07d" && m.Groups.Length==16 && group.Material==3 &&
            group.Count==271 && start==518 && group.IndexCount==681 && m.Groups[id+1].IndexStart==tail+3 &&
            (d.Length-ib)/2+1==Bin.I(d,16) && m.Faces.Length==Bin.I(d,20),"Unknown earthwork batch");

        for(int i=id;i<m.Groups.Length;i++){
            var g=m.Groups[i];
            Bin.Check(g.Stride==28 && g.Stream-group.Stream==28*(g.Base-group.Base),"Unexpected vertex stream");
        }
        var vb=new byte[nv*28];
        var normals=new V[nv];
        foreach(var t in faces) {
            V cross=t.Cross(points);
            for(int k=0;k<3;k++)normals[t[k]]+=cross;
        }
        for(int i=0;i<nv;i++) {
            int o=28*i;
            var p=points[i];
            p.Write(vb,o);
            FieldStreams.Normal(vb,o+12,normals[i].Unit);vb[o+15]=127;
            // Let the bedding veer gently across the slope. Keep UVs continuous
            // at the earthwork's internal seams and intrinsic to the soil batch.
            double x=p.X/1000.0,z=p.Z/1000.0;
            Bin.Set(vb,o+16,(float)(1.18-.942*x+.352*z+.23*Math.Sin(1.4*z+.84*x)+.19*Math.Sin(1.14*x-.83*z)));
            Bin.Set(vb,o+20,(float)(10.10-1.02*z-.32*x+.19*Math.Sin(1.45*x+.9*z)+.14*Math.Cos(1.67*z-1.1*x)));
            int light=(int)(53+13*Math.Cos(.0013*p.X)*Math.Sin(.00165*p.Z));
            if(single){
                // Vary the bedding across the long floor without seams or separate materials.
                double edge=Math.Min(1,Math.Abs(x*.44+.16*Math.Sin(z*.75)));
                double tone=6*Math.Sin(.74*z+.89*x)+5*Math.Cos(1.26*z-.4*x)+3*Math.Cos(2.63*z+1.42*x);
                light=(int)(63-17*edge*edge+tone);
            }
            vb[o+24]=(byte)(light+2);vb[o+25]=(byte)light;vb[o+26]=(byte)(light-1);vb[o+27]=255;
        }
        return Insert(m,id,points,faces,vb);
    }

    // Append an indexed patch inside a known draw group. Following groups
    // in this stream use larger base indices. A different stream keeps
    // its local numbering and moves only its byte origin.
    internal static byte[] Insert(Model m,int id,V[] points,Tri[] faces,byte[] vb) {
        byte[] d=m.Bytes;
        var group=m.Groups[id];var next=m.Groups[id+1];
        int table=Bin.I(d,52),rec=table+48*id,ib=Bin.I(d,60);
        int at=group.Stream+group.Count*group.Stride;
        int tail=group.IndexStart+group.IndexCount;
        int start=group.Base+group.Count,nv=points.Length;
        int stream=Bin.I(d,rec+16);
        bool odd=(group.IndexCount&1)!=0;
        Bin.Check(vb.Length==nv*group.Stride && next.IndexStart-tail==(odd?3:2) &&
            (d.Length-ib)/2+1==Bin.I(d,16),"Unexpected MOD strip layout");
        int unshifted=(d.Length-ib)/2;
        for(int j=id+1;j<m.Groups.Length;j++)if(Bin.I(d,table+48*j+16)!=stream){
            unshifted=m.Groups[j].IndexStart-1;
            break;
        }
        var index=new List<int>();
        int last=Bin.H(d,ib+2*(tail-1));
        foreach(var t in faces){
            int a=start+(odd?t.A:t.C),c=start+(odd?t.C:t.A);
            index.Add(last);index.Add(last);index.Add(a);index.Add(a);
            index.Add(start+t.B);index.Add(c);last=c;
        }
        int growth=index.Count,newIb=ib+vb.Length;
        var result=new byte[d.Length+vb.Length+2*growth];
        Buffer.BlockCopy(d,0,result,0,at);
        Buffer.BlockCopy(vb,0,result,at,vb.Length);
        Buffer.BlockCopy(d,at,result,at+vb.Length,ib+2*tail-at);
        for(int i=0;i<growth;i++)FieldStreams.U16(result,newIb+2*(tail+i),index[i]);
        for(int i=tail;i<(d.Length-ib)/2;i++) {
            int value=i<next.IndexStart-1?last:Bin.H(d,ib+2*i)+(i<unshifted?nv:0);
            FieldStreams.U16(result,newIb+2*(i+growth),value);
        }
        Bin.Set(result,12,m.Original.Length+nv);
        Bin.Set(result,16,Bin.I(d,16)+growth);
        Bin.Set(result,20,Bin.I(d,20)+faces.Length);
        Bin.Set(result,24,Bin.I(d,24)+vb.Length);
        Bin.Set(result,60,newIb);
        FieldStreams.U16(result,rec+2,group.Count+nv);
        Bin.Set(result,rec+28,group.IndexCount+growth);
        for(int j=id+1;j<m.Groups.Length;j++) {
            int o=table+48*j;
            int origin=Bin.I(d,o+16);
            if(origin==stream)Bin.Set(result,o+12,m.Groups[j].Base+nv);
            else Bin.Set(result,o+16,origin+vb.Length);
            Bin.Set(result,o+24,m.Groups[j].IndexStart+growth);
        }
        foreach(var p in points)FieldStreams.Include(result,group.Box,p);
        var test=new Model(result,m.Member);
        int first=group.Start+group.Count;
        Bin.Check(test.Original.SequenceEqual(m.Original.Take(first).Concat(points).Concat(m.Original.Skip(first))),
            "Inserted MOD vertices");
        var expected=new List<Tri>();
        foreach(var t in m.Faces.Where(t=>t.Part<=id))expected.Add(t);
        foreach(var t in faces)expected.Add(new Tri(first+t.A,first+t.B,first+t.C,id));
        foreach(var t in m.Faces.Where(t=>t.Part>id))expected.Add(new Tri(nv+t.A,nv+t.B,nv+t.C,t.Part));
        Bin.Check(test.Faces.SequenceEqual(expected),"Inserted MOD topology");
        return result;
    }
}
}
