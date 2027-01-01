using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// The southern apron has one ground vertex inside a large soil triangle
// and a grade break across its shared diagonal. Fit the original soil pass.
// Preserve all original vertices, UVs, material slots and boundary edges.
static class MeadowApron {
    const int PartId=10,A=6297,B=6296,C=6295,D=6301,E=6386,P=6387;
    const int First=4497,Second=4501;
    static V Blend(V[] p,V w){return p[A]*w.X+p[B]*w.Y+p[C]*w.Z;}
    static V Weights(Model src,V p){
        V w;
        Bin.Check(src.Faces[First].Project(src.Original,p,out w),"Apron projection outside soil");
        return w;
    }
    static V Intersection(V a,V c,V p,V d){
        var v=c-a;var r=d-p;
        double det=(double)v.X*r.Z-(double)v.Z*r.X;
        double t=(((double)p.X-a.X)*r.Z-((double)p.Z-a.Z)*r.X)/det;
        double u=(((double)p.X-a.X)*v.Z-((double)p.Z-a.Z)*v.X)/det;
        Bin.Check(t>.54 && t<.56 && u>.17 && u<.19,"Unknown apron intersection");
        var result=p+r*(float)u;
        Bin.Check(result.DistanceXZ(a+v*(float)t)<.001f,"Apron diagonal drift");
        return result;
    }
    public static byte[] Encode(Model src,byte[] field,Collision ground){
        var host=src.Groups[PartId];
        int vb=Bin.I(field,56),ib=Bin.I(field,60),table=Bin.I(field,52);
        int insert=vb+28*E,first=host.IndexStart;
        Bin.Check(src.Member.Leaf=="m01a08d" && ground.Member.Leaf=="m01a08d-a-g00" &&
            field.Length==456266 && ib==402744 && src.Groups.Length==58 && src.Original.Length==13843 &&
            src.Faces.Length==10544 && Bin.I(field,16)==26762 && host.Base==5770 && host.Count==616 &&
            first==11486 && host.IndexCount==1193 &&
            src.Faces[First].Equals(new Tri(A,B,C,PartId)) && src.Faces[Second].Equals(new Tri(A,C,D,PartId)) &&
            ground.Faces[401].Equals(new Tri(257,262,258,0)),"Unexpected meadow mesh");
        foreach(var group in src.Groups.Skip(PartId))
            Bin.Check(group.Stride==28 && group.Start==group.Base && group.Stream==vb+28*group.Base,
                "Unexpected meadow stream");
        var bed=ground.Points;
        var seam=Intersection(src.Points[A],src.Points[C],bed[262],bed[258]);
        var points=new[]{seam,bed[262]};
        Bin.Check(bed[257].Equals(src.Points[A]) && bed[258].Equals(src.Points[D]),"Detached apron edges");
        // Each insertion contains an even number of indices. Degenerate
        // connectors preserve the winding of every following strip triangle.
        int[] left={P,A,E,E,B,B},right={E,D,C,C,E,P,P,C};
        int add=left.Length+right.Length,newIB=ib+56;
        byte[] d=new byte[field.Length+56+2*add];
        Buffer.BlockCopy(field,0,d,0,insert);
        Buffer.BlockCopy(field,insert,d,insert+56,ib-insert);
        int dest=newIB;
        for(int i=0;i<(field.Length-ib)/2;i++){
            if(i==first+1033 || i==first+1041){
                foreach(int v in i==first+1033?left:right){
                    FieldStreams.U16(d,dest,v);dest+=2;
                }
            }
            int id=Bin.H(field,ib+2*i);
            FieldStreams.U16(d,dest,id>=E?id+2:id);dest+=2;
        }
        Bin.Check(dest==d.Length,"Meadow strip length");
        Bin.Set(d,12,src.Original.Length+2);Bin.Set(d,16,Bin.I(field,16)+add);
        Bin.Set(d,20,src.Faces.Length+4);Bin.Set(d,24,Bin.I(field,24)+56);Bin.Set(d,60,newIB);
        FieldStreams.U16(d,table+48*PartId+2,host.Count+2);
        Bin.Set(d,table+48*PartId+28,host.IndexCount+add);
        for(int i=PartId+1;i<src.Groups.Length;i++){
            int rec=table+48*i;
            Bin.Set(d,rec+12,src.Groups[i].Base+2);
            Bin.Set(d,rec+24,src.Groups[i].IndexStart+add);
        }
        for(int i=0;i<2;i++){
            V p=points[i],w=Weights(src,p);
            Bin.Check((i!=0 || Math.Abs(w.Y)<.00001f) && Blend(src.Points,w).DistanceXZ(p)<.001f,
                "Unmatched meadow interpolation");
            int o=insert+28*i;
            p.Write(d,o);
            var uv=Blend(src.UV,w);Bin.Set(d,o+16,uv.X);Bin.Set(d,o+20,uv.Y);
            foreach(int k in new[]{15,24,25,26,27}){
                byte b=d[src.Offset[A]+k];
                Bin.Check(d[src.Offset[B]+k]==b && d[src.Offset[C]+k]==b,"Unexpected meadow tint");
                d[o+k]=b;
            }
            FieldStreams.Include(d,host.Box,p);
        }
        var after=new Model(d,src.Member);
        var expected=new List<Tri>();
        for(int i=0;i<src.Faces.Length;i++){
            var t=src.Faces[i];
            if(i==First)expected.AddRange(new[]{new Tri(P,B,C,PartId),new Tri(B,P,A,PartId),new Tri(E,A,P,PartId)});
            else if(i==Second)expected.AddRange(new[]{new Tri(A,E,D,PartId),new Tri(C,D,E,PartId),new Tri(C,E,P,PartId)});
            else expected.Add(t.Part<=PartId?t:new Tri(t.A+2,t.B+2,t.C+2,t.Part));
        }
        Bin.Check(after.Faces.SequenceEqual(expected) && after.Points.SequenceEqual(
            src.Points.Take(E).Concat(points).Concat(src.Points.Skip(E))),"Meadow read-back");
        // Update the affected normals with the same area weighting as the
        // other generated soil. Keep the source lighting bias at old corners.
        int[] corners={A,B,C,D,E,P};
        var oldSum=new V[P+1];var sum=new V[P+1];
        foreach(var t in src.Faces.Where(t=>t.Part==PartId)){
            V cross=t.Cross(src.Points);
            for(int j=0;j<3;j++)oldSum[t[j]]+=cross;
        }
        foreach(var t in after.Faces.Where(t=>t.Part==PartId)){
            V cross=t.Cross(after.Points);
            if(t.A>=E || t.B>=E || t.C>=E)Bin.Check(cross.Unit.Y>.85f,"Unexpected meadow pitch");
            for(int j=0;j<3;j++)sum[t[j]]+=cross;
        }
        foreach(int k in corners){
            V normal=sum[k].Unit;
            if(k<E){
                V a=oldSum[k].Unit,axis=a.Cross(normal),n=after.Normals[k];
                Bin.Check(a.Dot(normal)>.9f,"Meadow corner folded");
                normal=(n+axis.Cross(n)+axis.Cross(axis.Cross(n))*(1/(1+a.Dot(normal)))).Unit;
            }
            FieldStreams.Normal(d,after.Offset[k]+12,normal);
        }
        return d;
    }
    public static Model Preview(Model original,Model staged){
        var model=new Model(staged.Bytes,staged.Member);
        var inserted=model.Points.Skip(E).Take(2).Select(p=>Blend(original.Original,Weights(original,p)));
        var basis=original.Original.Take(E).Concat(inserted).Concat(original.Original.Skip(E)).ToList();
        foreach(int id in new[]{12,13,23}){
            var g=model.Groups[id];int count=original.Groups[id].Count;
            int at=g.Start+count;
            basis.InsertRange(at,model.Points.Skip(at).Take(g.Count-count).Select(p=>{
                V w;int face=original.Support(p,1200,out w);
                Bin.Check(face>=0,"No prior meadow surface");
                return new V(p.X,original.Faces[face].Y(original.Original,w),p.Z);
            }));
        }
        Bin.Check(basis.Count==model.Points.Length,"Unrecognised meadow preview");
        model.Original=basis.ToArray();
        model.Rules=original.Rules;
        for(int i=0;i<model.Groups.Length;i++){
            model.Groups[i].Texture=original.Groups[i].Texture;
            model.Groups[i].TextureName=original.Groups[i].TextureName;
        }
        return model;
    }
}
}
