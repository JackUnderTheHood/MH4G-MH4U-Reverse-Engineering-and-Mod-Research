using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// The floor tool also limits the gradient of each affected triangle.
// X and Z never change. Both components of the gradient are affine functions
// of the requested g00 heights, including the two transferred meshes.
struct Gradient {
    public V X,Z;
    public double Area;
    public double SlopeX,SlopeZ;
    public static Gradient Of(Tri t,V[] p) {
        V a=p[t.A],b=p[t.B],c=p[t.C];
        double bx=(double)b.X-a.X,bz=(double)b.Z-a.Z,cx=(double)c.X-a.X,cz=(double)c.Z-a.Z;
        double det=bx*cz-cx*bz;
        if(det>=-1e-6)return new Gradient();
        return new Gradient{
            X=new V((float)((bz-cz)/det),(float)(cz/det),(float)(-bz/det)),
            Z=new V((float)((cx-bx)/det),(float)(-cx/det),(float)(bx/det)),
            Area=Math.Abs(det)*0.5,
            SlopeX=(((double)b.Y-a.Y)*cz-((double)c.Y-a.Y)*bz)/det,
            SlopeZ=(((double)c.Y-a.Y)*bx-((double)b.Y-a.Y)*cx)/det
        };
    }
}
sealed partial class MotionLimits {
    internal IEnumerable<int[]> Components(int[] ids) {
        var remaining=new HashSet<int>(ids);
        var adjacent=ids.ToDictionary(i=>i,i=>new HashSet<int>());
        foreach(var face in ground.Faces)for(int j=0;j<3;j++) {
            int a=face[j],b=face[(j+1)%3];
            if(!remaining.Contains(a) || !remaining.Contains(b))continue;
            adjacent[a].Add(b);adjacent[b].Add(a);
        }
        foreach(int i in ids) {
            if(!remaining.Remove(i))continue;
            var group=new List<int>{i};
            for(int j=0;j<group.Count;j++) {
                int id=group[j];
                foreach(int neighbor in adjacent[id])if(remaining.Remove(neighbor))group.Add(neighbor);
                foreach(var bound in byVertex[id])foreach(int other in bound.Ids)
                    if(remaining.Remove(other))group.Add(other);
            }
            yield return group.ToArray();
        }
    }
    bool Moves(int id,Binding[] binding) {
        if(binding==null)return local[id];
        var link=binding[id];
        if(link.Face<0)return false;
        var t=ground.Faces[link.Face];
        return local[t.A] || local[t.B] || local[t.C];
    }
    internal void AddGrades(Mesh m,Binding[] binding,bool shell) {
        foreach(var t in m.Faces) {
            if(!Moves(t.A,binding) && !Moves(t.B,binding) && !Moves(t.C,binding))continue;
            var grad=Gradient.Of(t,m.Original);
            if(grad.Area==0)continue;
            double old=Math.Sqrt(grad.SlopeX*grad.SlopeX+grad.SlopeZ*grad.SlopeZ);
            // Bound the change in each gradient direction. Existing steep
            // faces can become less steep. Keep new transition slopes shallow.
            double cap=old+0.3;
            double change=binding==null?0.38:shell?0.26:0.32;
            const int axes=12;
            for(int j=0;j<axes;j++) {
                double angle=Math.PI*j/axes;
                float x=(float)Math.Cos(angle),z=(float)Math.Sin(angle);
                double before=grad.SlopeX*x+grad.SlopeZ*z;
                double bound=binding==null?double.PositiveInfinity:Math.Max(Math.Abs(before),cap*Math.Cos(Math.PI/(2*axes)));
                Project(t,grad.X*x+grad.Z*z,binding,1);
                Store((float)Math.Max(-change,-bound-before),(float)Math.Min(change,bound-before),"gradient");
            }
        }
    }
    // Intersect all inequalities involving one point, with every other
    // height fixed. A coordinate update stays in this feasible interval.
    internal void Interval(int index,float[] shifts,out double lo,out double hi) {
        lo=-limit;hi=limit;
        foreach(var b in byVertex[index]) {
            double rest=0,coefficient=0;
            for(int j=0;j<b.Ids.Length;j++) {
                int other=b.Ids[j];
                if(other==index)coefficient=b.Weights[j];
                else rest+=b.Weights[j]*shifts[other];
            }
            if(coefficient==0)continue;
            double a=(b.Lower-rest)/coefficient,z=(b.Upper-rest)/coefficient;
            lo=Math.Max(lo,Math.Min(a,z));hi=Math.Min(hi,Math.Max(a,z));
        }
        lo=Math.Min(lo,shifts[index]);hi=Math.Max(hi,shifts[index]);
    }
    internal void JointInterval(int[] ids,float[] direction,float[] shifts,out double lo,out double hi) {
        lo=-limit*2;hi=limit*2;stamp++;
        foreach(int id in ids)foreach(var b in byVertex[id]) {
            if(b.Stamp==stamp)continue;
            b.Stamp=stamp;
            double current=0,coefficient=0;
            for(int j=0;j<b.Ids.Length;j++) {
                int k=b.Ids[j];
                double weight=b.Weights[j];
                current+=weight*shifts[k];coefficient+=weight*direction[k];
            }
            if(Math.Abs(coefficient)<1e-10)continue;
            double a=(b.Lower-current)/coefficient,z=(b.Upper-current)/coefficient;
            lo=Math.Max(lo,Math.Min(a,z));hi=Math.Min(hi,Math.Max(a,z));
        }
        lo=Math.Min(lo,0);hi=Math.Max(hi,0);
    }
}
}
