using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Changing a horizontal coordinate on a triangulated bank can invert a
// triangle even when the continuous input mapping is monotone. Constrain
// one coordinate at a time. The dot product of a face with a fixed normal
// is affine in the three unknowns, including on vertical faces.
static class MountProjection {
    struct Limit {
        internal int A,B,C;
        internal double X,Y,Z,Min;
    }
    static void Add(List<Limit> limits,Tri t,V[] points,int[] ids,V axis,V reference,bool depth,double fraction){
        V a=points[t.A],b=points[t.B],c=points[t.C];
        double x=axis.Cross(b-c).Dot(reference),y=axis.Cross(c-a).Dot(reference),z=axis.Cross(a-b).Dot(reference);
        double len=Math.Sqrt(x*x+y*y+z*z);
        if(len<1e-9)return;
        if(depth)a.Z=b.Z=c.Z=0;else a.Y=b.Y=c.Y=0;
        V constant=(b-a).Cross(c-a);
        double need=(fraction*reference.Dot(reference)-constant.Dot(reference))/len;
        limits.Add(new Limit{A=ids[t.A],B=ids[t.B],C=ids[t.C],X=x/len,Y=y/len,Z=z/len,Min=need+.0015});
    }
    internal static void Fit(Mesh mesh,bool depth,bool collision,HashSet<V> pins=null,HashSet<V> contact=null){
        var ids=new int[mesh.Original.Length];
        var unique=new Dictionary<V,int>();
        var coords=new double[ids.Length];
        var priority=new double[ids.Length];
        for(int i=0;i<ids.Length;i++){
            V p=mesh.Original[i],q=mesh.Points[i];
            int j;
            if(!unique.TryGetValue(p,out j)){
                unique.Add(p,j=unique.Count);
                coords[j]=depth?q.Z:q.Y;
                priority[j]=pins!=null && pins.Contains(p)?0:contact!=null && contact.Contains(p)?.015:1;
            }
            ids[i]=j;
        }
        var limits=new List<Limit>();
        // A nearly vertical sliver has little leverage along Z. Solve Z
        // against the original heights, then solve Y with that Z fixed.
        V[] sample=mesh.Points;
        if(depth && !collision){
            sample=(V[])mesh.Points.Clone();
            for(int i=0;i<sample.Length;i++)sample[i].Y=mesh.Original[i].Y;
        }
        V axis=depth?new V(0,0,1):new V(0,1,0);
        foreach(var t in mesh.Faces){
            V n=t.Cross(mesh.Original);
            if(n.Length<.001f)continue;
            if(depth && Math.Abs(n.Y)>1 && (collision || Math.Abs(n.Y)>.72*n.Length))
                Add(limits,t,sample,ids,axis,new V(0,n.Y,0),true,collision?.08:.025);
            Add(limits,t,sample,ids,axis,n,depth,collision?.002:.0007);
        }
        for(int pass=0;pass<750;pass++){
            double peak=0;
            foreach(var r in limits){
                double residual=r.Min-(r.X*coords[r.A]+r.Y*coords[r.B]+r.Z*coords[r.C]);
                if(residual<=0)continue;
                // A seam shared by a tread and its skirt gets a much
                // smaller correction on the tread than on the free rock.
                double x=priority[r.A]*r.X,y=priority[r.B]*r.Y,z=priority[r.C]*r.Z;
                double length=x*r.X+y*r.Y+z*r.Z;
                if(length<1e-8)continue;
                double step=residual/length;
                coords[r.A]+=step*x;coords[r.B]+=step*y;coords[r.C]+=step*z;
                peak=Math.Max(peak,residual);
            }
            if(peak<.0001)break;
        }
        for(int i=0;i<ids.Length;i++){
            float value=(float)coords[ids[i]];
            if(depth)mesh.Points[i].Z=value;else mesh.Points[i].Y=value;
        }
    }
}
}
