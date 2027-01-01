using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // The outer beach is coarse and uses different diagonals for the two
    // representations. Fit both interpolants. A one-way vertex projection
    // can miss the middle of an edge by more than a hunter's stride.
    sealed class TieRow {
        internal int A,B,C,I,J,K;
        internal V Left,Right;
        internal double Limit,Offset;
        internal double Gap(double[] y){
            return Offset+y[A]*Left.X+y[B]*Left.Y+y[C]*Left.Z-y[I]*Right.X-y[J]*Right.Y-y[K]*Right.Z;
        }
        internal double Effort(double[] freedom){
            return Left.X*Left.X*freedom[A]+Left.Y*Left.Y*freedom[B]+Left.Z*Left.Z*freedom[C]+
                Right.X*Right.X*freedom[I]+Right.Y*Right.Y*freedom[J]+Right.Z*Right.Z*freedom[K];
        }
        internal void Correct(double[] y,double[] freedom,double[] lo,double[] hi){
            double gap=Gap(y),amount=Math.Abs(gap)-Limit;
            if(amount<=0)return;
            double k=-Math.Sign(gap)*amount*.72/Math.Max(.15,Effort(freedom));
            Add(y,freedom,lo,hi,A,k*Left.X);Add(y,freedom,lo,hi,B,k*Left.Y);Add(y,freedom,lo,hi,C,k*Left.Z);
            Add(y,freedom,lo,hi,I,-k*Right.X);Add(y,freedom,lo,hi,J,-k*Right.Y);Add(y,freedom,lo,hi,K,-k*Right.Z);
        }
        static void Add(double[] y,double[] f,double[] lo,double[] hi,int i,double d){
            y[i]=Math.Min(hi[i],Math.Max(lo[i],y[i]+d*f[i]));
        }
    }
    // The coarse 123 sheet is authored roughly 50 units below the sand.
    // Its long edges cross the main triangulation. Project both sheets
    // together to keep coarse contacts under the playable bed.
    readonly Dictionary<V,float> sandUnderlay=new Dictionary<V,float>();
    List<TieRow> BasinLimits(double[] y,double[] move,double[] limit){
        var g=Ground;
        var under=new AreaSurface(g,i=>g.Kind(i)==123);
        var rows=new List<TieRow>();
        foreach(int i in under.Nodes)if(!Floor.Neighbors.ContainsKey(i)){
            y[i]=Floor.At(g.Original[i]).Target-50;
            move[i]=2;
            limit[i]=330;
        }
        Bin.Check(under.Faces.Length==533 && move.Count(v=>v==2)==195,"Unrecognized Dunes 02 underlay");
        foreach(var face in under.Faces){
            V a=g.Original[face.A],b=g.Original[face.B],c=g.Original[face.C];
            float width=Math.Max(a.DistanceXZ(b),Math.Max(a.DistanceXZ(c),b.DistanceXZ(c)));
            int steps=Math.Max(4,(int)Math.Ceiling(width/76));
            for(int j=0;j<=steps;j++)for(int k=0;k<=steps-j;k++){
                float l=(float)j/steps,r=(float)k/steps,z=1-l-r;
                V p=a*l+b*r+c*z,w;
                int i=Floor.Support(p,float.MaxValue,out w);
                if(i<0)continue;
                var t=Floor.Faces[i];
                rows.Add(new TieRow{A=face.A,B=face.B,C=face.C,Left=new V(l,r,z),
                    I=t.A,J=t.B,K=t.C,Right=w,Offset=80,Limit=79.99});
            }
        }
        // Bound directional derivatives on both grids without moving
        // the level centre or any of the entrance pins.
        foreach(var t in Floor.Faces.Concat(under.Faces)){
            if(move[t.A]+move[t.B]+move[t.C]==0)continue;
            V u=g.Original[t.A],v=g.Original[t.B],w=g.Original[t.C];
            V normal=t.Cross(g.Original);
            if(normal.Y<1)continue;
            for(int i=0;i<6;i++){
                float x=(float)Math.Cos(i*Math.PI/6),z=(float)Math.Sin(i*Math.PI/6);
                V d=new V(x*(v.Z-w.Z)+z*(w.X-v.X),x*(w.Z-u.Z)+z*(u.X-w.X),x*(u.Z-v.Z)+z*(v.X-u.X));
                rows.Add(new TieRow{A=t.A,B=t.B,C=t.C,Left=d.Unit,Limit=.445*normal.Y/d.Length});
            }
        }
        return rows;
    }
    // Keep both sides of each short, folded seam together. Scale their
    // relative relief as a unit to avoid turning the inside of the fold
    // outward or producing a narrow, steep front on the new sand.
    IEnumerable<int[]> SandFolds(double[] move){
        var g=Ground;
        foreach(var face in g.Faces){
            if(face.Cross(g.Original).Y>=0 || move[face.A]*move[face.B]*move[face.C]==0)continue;
            int k=Enumerable.Range(0,3).OrderBy(j=>g.Original[face[j]].DistanceXZ(g.Original[face[(j+1)%3]])).First();
            int a=face[k],b=face[(k+1)%3];
            if(g.Original[a].DistanceXZ(g.Original[b])>8)continue;
            var patch=Floor.Faces.Where(t=>(t.A==a || t.B==a || t.C==a) && (t.A==b || t.B==b || t.C==b))
                .SelectMany(t=>new[]{t.A,t.B,t.C}).Concat(new[]{face[(k+2)%3]}).Distinct().ToArray();
            Bin.Check(patch.Length==4 && patch.All(i=>move[i]==1),"Unexpected sand crease");
            yield return patch;
        }
    }
    readonly Dictionary<V,float> rimTargets=new Dictionary<V,float>();
    void FitRim(Model visual,HashSet<int> approach=null){
        var g=Ground;
        int first=g.Points.Length,size=first+visual.Points.Length;
        var y=new double[size];var move=new double[size];var limit=new double[size];
        foreach(int i in Floor.Nodes){
            y[i]=g.Points[i].Y;
            if(approach!=null?!approach.Contains(i):y[i]==Datum)continue;
            move[i]=1;
            limit[i]=approach!=null?78:415;
        }
        var ids=new Dictionary<V,int>();
        int[] index=new int[visual.Points.Length];
        var points=visual.Original;
        for(int i=0;i<index.Length;i++){
            var p=points[i];
            int a;
            if(!ids.TryGetValue(p,out a)){
                a=i+first;ids.Add(p,a);
                var r=Floor.At(p);
                y[a]=approach==null?DuneGrade(p,r,true):Grade(p,r,true);
                if(r.Outside<680 && Math.Abs(p.Y-r.Y)<485){
                    move[a]=1;
                    limit[a]=370;
                }
            }
            index[i]=a;
        }
        var rows=new List<TieRow>();
        foreach(var face in visual.Faces){
            V n=face.Cross(points);
            if(n.Y<25 || n.Y<.55f*n.Length)continue;
            string tex=visual.Groups[face.Part].TextureName??"";
            if(approach==null && tex.IndexOf("jimen",StringComparison.OrdinalIgnoreCase)<0)continue;
            int a=index[face.A],b=index[face.B],c=index[face.C];
            if(move[a]+move[b]+move[c]==0)continue;
            V u=points[face.A],v=points[face.B],w=points[face.C];
            float width=Math.Max(u.DistanceXZ(v),Math.Max(v.DistanceXZ(w),w.DistanceXZ(u)));
            int steps=Math.Max(3,Math.Min(65,(int)Math.Ceiling(width/71)));
            for(int j=0;j<=steps;j++)for(int k=0;k<=steps-j;k++){
                float l=(float)j/steps,r=(float)k/steps,z=1-l-r;
                V p=u*l+v*r+w*z,weight;
                int i=Floor.Support(p,56,out weight);
                if(i<0)continue;
                Tri t=Floor.Faces[i];
                double old=t.Y(g.Original,weight)-p.Y;
                var row=new TieRow{A=a,B=b,C=c,Left=new V(l,r,z),I=t.A,J=t.B,K=t.C,Right=weight,
                    Limit=Math.Abs(old)+6};
                if(approach!=null && move[t.A]+move[t.B]+move[t.C]==0)continue;
                if(move[t.A]+move[t.B]+move[t.C]>0 || Math.Abs(row.Gap(y))>row.Limit)rows.Add(row);
            }
        }
        var extra=approach==null?BasinLimits(y,move,limit):null;
        var folds=extra==null?new int[0][]:SandFolds(move).ToArray();
        var lo=new double[size];var hi=new double[size];
        for(int i=0;i<size;i++){lo[i]=y[i]-limit[i];hi[i]=y[i]+limit[i];}
        for(int iter=0;iter<(extra==null?36:60);iter++){
            if(extra!=null)foreach(var row in extra)row.Correct(y,move,lo,hi);
            foreach(var row in rows)row.Correct(y,move,lo,hi);
            foreach(var patch in folds){
                // Bring the 66.8 degree upward face down to about 16 degrees.
                double center=patch.Average(i=>y[i]-.12*g.Original[i].Y);
                foreach(int i in patch)y[i]=center+.12*g.Original[i].Y;
            }
        }
        foreach(int i in Floor.Nodes)g.Points[i].Y=(float)y[i];
        if(approach!=null)return;
        foreach(var t in Floor.Faces){
            V normal=t.Cross(g.Points);
            Bin.Check(normal.Y>.8661*normal.Length,"Steep fold in Dunes 02");
        }
        for(int i=0;i<first;i++)if(move[i]==2)sandUnderlay.Add(g.Original[i],(float)y[i]);
        foreach(var row in rows){
            foreach(int k in new[]{row.A,row.B,row.C})if(move[k]>0)
                rimTargets[points[k-first]]=(float)y[k];
        }
    }
}
}
