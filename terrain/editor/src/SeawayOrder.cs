using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class SeawayRoom {
    sealed class StackLimit {
        public readonly int[] Indices;
        public readonly double[] Weights;
        readonly double[] movement;
        public readonly double Gap;
        public StackLimit(Tri top,Tri bottom,ContactPolygon.Point p,bool[] movable){
            Indices=new[]{top.A,top.B,top.C,bottom.A,bottom.B,bottom.C};
            Weights=new[]{1-p.B-p.C,p.B,p.C,p.V+p.W-1,-p.V,-p.W};
            Gap=p.Gap;
            movement=new double[6];
            double norm=0;
            for(int i=0;i<6;i++)if(movable[Indices[i]] && Array.IndexOf(Indices,Indices[i])==i){
                for(int j=i;j<6;j++)if(Indices[i]==Indices[j])movement[i]+=Weights[j];
                norm+=movement[i]*movement[i];
            }
            if(norm>1e-10)for(int j=0;j<6;j++)movement[j]/=norm;
        }
        public double Clearance(V[] p){
            double diff=0;
            for(int j=0;j<6;j++)diff+=Weights[j]*p[Indices[j]].Y;
            return diff;
        }
        public void Separate(V[] p){
            double delta=Clearance(p);
            if(delta>=-.0004)return;
            double needed=Math.Max(0,Math.Min(.25,Gap*.35))-delta;
            for(int i=0;i<6;i++)p[Indices[i]].Y+=(float)(needed*movement[i]);
        }
    }
    // Project every corner of the overlap, including intersections that
    // are not vertices of either source triangle. Faces 51..63 of 09
    // belong to the lower approach and retain its overlying ramp.
    void OrderStrips(bool[] anchors){
        var p=Ground.Original;var q=Ground.Points;
        bool[] movable=new bool[p.Length];
        var strips=new List<Tri>();var covers=new List<Tri>();
        for(int i=0;i<Ground.Faces.Length;i++){
            int code=Attribute(Ground,i);var t=Ground.Faces[i];
            if(code==123 || code==254)strips.Add(t);
            if(code!=4 || (Number==9 && i>=51 && i<=63))continue;
            covers.Add(t);
            for(int j=0;j<3;j++)movable[t[j]]=!anchors[t[j]];
        }
        if(Number==9)foreach(var tri in strips)for(int i=0;i<3;i++)movable[tri[i]]=false;
        var checks=new List<StackLimit>();
        var clip=new ContactPolygon();
        foreach(var top in covers){
            var a=top.Low(p);var b=top.High(p);
            foreach(var bottom in strips){
                var c=bottom.Low(p);var d=bottom.High(p);
                if(b.X<c.X || b.Z<c.Z || a.X>d.X || a.Z>d.Z)continue;
                int count=clip.Collect(top,p,bottom,p,5000);
                if(count<3 || clip.ProjectedArea(count,top,p)<.05)continue;
                for(int i=0;i<count;i++)checks.Add(new StackLimit(top,bottom,clip[i],movable));
            }
        }
        Bin.Check(checks.Count>300,"Missing ledge overlaps");
        for(int i=0;i<12;i++)foreach(var pair in checks)pair.Separate(q);
        foreach(var item in checks)Bin.Check(item.Clearance(q)>=Math.Min(0,item.Gap)-.002,
            "A lower transition surface would intercept a ledge");
    }
}
}
