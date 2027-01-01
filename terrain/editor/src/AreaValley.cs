using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Area 10 needs horizontal motion. Move the whole cliff column, with
    // one variable for coincident XZ points on both sides of each seam.
    // Preserve the outer approaches, the north switch and the south exit.
    sealed class Valley {
        struct Limit {
            internal int A,B,C;
            internal double L,M,R,Min;
            internal double Gap(double[] x){return Min-L*x[A]-M*x[B]-R*x[C];}
        }
        readonly Dictionary<V,int> ids=new Dictionary<V,int>();
        readonly List<Limit> tests=new List<Limit>();
        readonly HashSet<int> pins=new HashSet<int>();
        readonly List<float> initial=new List<float>();
        double[] x;
        static V ColumnKey(V p){return new V(p.X,0,p.Z);}
        static float Distance(V p){
            float left=Math.Max(0,Math.Min((3200+p.X)*.515f,(-260-p.X)*2.27f));
            float right=Math.Max(0,Math.Min((3000-p.X)*.625f,(p.X+260)*2.25f));
            return (right*Fade((p.Z+1120)/820)-left*Fade((p.Z+3140)/1440))*Fade((3660-p.Z)/1120);
        }
        int Register(V p){
            int key;
            p=ColumnKey(p);
            if(!ids.TryGetValue(p,out key)){
                ids.Add(p,key=initial.Count);
                float move=Distance(p);
                if(move==0)pins.Add(key);
                initial.Add(move);
            }
            return key;
        }
        void Add(int a,int b,int c,double l,double m,double r,double value){
            double norm=Math.Sqrt(l*l+m*m+r*r);
            if(norm<1e-10 || value<=0)return;
            tests.Add(new Limit{A=a,B=b,C=c,L=l/norm,M=m/norm,R=r/norm,Min=-.89*value/norm});
        }
        internal void Include(Mesh mesh,HashSet<int> floor=null){
            var g=mesh as Collision;
            var lookup=mesh.Original.Select(Register).ToArray();
            for(int i=0;i<mesh.Faces.Length;i++){
                var t=mesh.Faces[i];
                int a=lookup[t.A],b=lookup[t.B],c=lookup[t.C];
                if(g!=null && g.Role(t)!=0){
                    pins.Add(a);pins.Add(b);pins.Add(c);
                }
                if(initial[a]==0 && initial[b]==0 && initial[c]==0)continue;
                V u=mesh.Original[t.A],v=mesh.Original[t.B],w=mesh.Original[t.C];
                V n=t.Cross(mesh.Original);
                if(n.Length<.001)continue;
                if(floor!=null && n.Y>1 && floor.Contains(i)){
                    // An X move changes only the Y and Z components of the
                    // face normal. Bound all horizontal projections by the
                    // admissible rise to avoid squeezing an approach closed.
                    double slope=Math.Max(.402,Math.Sqrt(n.X*n.X+n.Z*n.Z)/n.Y+.03);
                    double lz=v.Y-w.Y,mz=w.Y-u.Y,rz=u.Y-v.Y;
                    for(int k=0;k<12;k++){
                        double angle=k*Math.PI/6,cx=Math.Cos(angle),cz=Math.Sin(angle);
                        Add(a,b,c,slope*(w.Z-v.Z)-cz*lz,slope*(u.Z-w.Z)-cz*mz,slope*(v.Z-u.Z)-cz*rz,
                            slope*n.Y-cx*n.X-cz*n.Z);
                    }
                }
                // X is the only free coordinate. The signed projected area
                // and the dot product with the old normal are linear in X.
                double l=w.Z-v.Z,m=u.Z-w.Z,r=v.Z-u.Z;
                if((g!=null && Math.Abs(n.Y)>1) || Math.Abs(n.Y)>.4*n.Length)
                    Add(a,b,c,l*n.Y,m*n.Y,r*n.Y,(double)n.Y*n.Y);
                Add(a,b,c,l*n.Y+(v.Y-w.Y)*n.Z,m*n.Y+(w.Y-u.Y)*n.Z,r*n.Y+(u.Y-v.Y)*n.Z,n.Dot(n));
            }
        }
        readonly List<TieRow> contacts=new List<TieRow>();
        internal void MatchGround(Model scene,AreaSurface floor){
            // The visual mesh has different diagonals. Compare the two
            // horizontal interpolants at the same original contacts, not
            // just the points which happen to share an XZ coordinate.
            int[] model=scene.Original.Select(Register).ToArray();
            int[] ground=floor.Original.Select(Register).ToArray();
            foreach(var face in scene.Faces){
                V n=face.Cross(scene.Original);
                if(n.Y<4 || n.Y<.54*n.Length)continue;
                V u=scene.Original[face.A],v=scene.Original[face.B],w=scene.Original[face.C];
                float width=Math.Max(u.DistanceXZ(v),Math.Max(v.DistanceXZ(w),w.DistanceXZ(u)));
                int steps=Math.Max(2,Math.Min(35,(int)Math.Ceiling(width/124)));
                int a=model[face.A],b=model[face.B],c=model[face.C];
                for(int h=0;h<=steps;h++)for(int k=0;k<=steps-h;k++){
                    float l=(float)h/steps,r=(float)k/steps,z=1-l-r;
                    V p=u*l+v*r+w*z,weight;
                    int i=floor.Support(p,48,out weight);
                    if(i<0)continue;
                    Tri t=floor.Faces[i];
                    var row=new TieRow{A=a,B=b,C=c,Left=new V(l,r,z),
                        I=ground[t.A],J=ground[t.B],K=ground[t.C],Right=weight,Limit=18};
                    if(pins.Contains(a) && pins.Contains(b) && pins.Contains(c) &&
                       pins.Contains(row.I) && pins.Contains(row.J) && pins.Contains(row.K))continue;
                    contacts.Add(row);
                }
            }
        }
        internal void Solve(){
            x=initial.Select(v=>(double)v).ToArray();
            foreach(int i in pins)x[i]=0;
            var mobility=x.Select((v,i)=>pins.Contains(i)?0.0:1).ToArray();
            var low=x.Select(v=>-1620.0).ToArray();var high=x.Select(v=>1620.0).ToArray();
            var active=new List<TieRow>();
            for(int pass=0;pass<4100;pass++){
                double peak=0;
                if(pass%20==0){
                    active.Clear();
                    foreach(var q in contacts)if(Math.Abs(q.Gap(x))>q.Limit-.25)active.Add(q);
                }
                foreach(var q in active){
                    double error=Math.Abs(q.Gap(x))-q.Limit;
                    if(error<=0)continue;
                    peak=Math.Max(peak,error);
                    q.Correct(x,mobility,low,high);
                }
                foreach(var t in tests){
                    double gap=t.Gap(x);
                    if(gap<=0)continue;
                    double a=pins.Contains(t.A)?0:t.L,b=pins.Contains(t.B)?0:t.M,c=pins.Contains(t.C)?0:t.R;
                    double norm=a*a+b*b+c*c;
                    Bin.Check(norm>0,"Blocked valley constraint");
                    x[t.A]+=gap*a/norm;x[t.B]+=gap*b/norm;x[t.C]+=gap*c/norm;
                    peak=Math.Max(peak,gap);
                }
                if(peak<.002 && pass%20==0)return;
            }
            throw new InvalidOperationException("Unresolved shelf seam");
        }
        internal void Apply(Mesh m){
            for(int i=0;i<m.Points.Length;i++){
                V p=m.Original[i];
                m.Points[i].X=p.X+(float)x[ids[ColumnKey(p)]];
            }
        }
    }
    void WidenValley(){
        var v=new Valley();
        foreach(string key in SeawayRoom.LayerNames)v.Include(World.Layers[key],key=="g00"?new HashSet<int>(Floor.SourceFaces):null);
        var other=AreaCatalog.OppositeShelf(Input,Stage);
        var day=Stage==17?Model:other;
        var night=Stage==18?Model:other;
        v.Include(day);v.Include(night);
        v.MatchGround(day,Floor);v.MatchGround(night,Floor);
        v.Solve();
        foreach(string key in SeawayRoom.LayerNames)v.Apply(World.Layers[key]);
        v.Apply(Model);
        foreach(int i in Floor.Nodes){
            V a=Ground.Original[i],b=Ground.Points[i];
            Bin.Check(b.Y==a.Y && b.Z==a.Z && Math.Abs(a.X-b.X)<1650,"Valley range");
        }
    }
    // Carry anchors by the same barycentric coordinates as their supporting
    // triangles. This remains valid at a curved lip with two heights.
    float ValleyDelta(Tri t,V w){
        float delta=0;
        for(int k=0;k<3;k++){
            int j=t[k];
            delta+=(Ground.Points[j].X-Ground.Original[j].X)*(k==0?w.X:k==1?w.Y:w.Z);
        }
        return RoundShift(delta);
    }
    float ValleyDelta(V p){
        V w;
        int i=Floor.Support(p,float.MaxValue,out w);
        return i<0?0:ValleyDelta(Floor.Faces[i],w);
    }
}
}
