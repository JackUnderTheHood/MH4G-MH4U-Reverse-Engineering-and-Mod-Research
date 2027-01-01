using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed class FieldScenery {
    public readonly List<Model> Pieces=new List<Model>();
    public Collision Ground,Wall;
    static void Translate(Mesh mesh,V offset) {
        for(int j=0;j<mesh.Original.Length;j++)mesh.Original[j]+=offset;
        mesh.Reset();
    }
    public FieldScenery(FieldLayout plan,float platformDelta=0) {
        var arc=plan.World.Visual;
        if(plan.Number==7) {
            var shift=Piece(arc,"m01a07d-k00","m01a07d-k00-off",1952);
            if(platformDelta!=0){
                Bin.Check(platformDelta==-1000,"Unknown platform preview offset");
                Translate(Pieces[0],new V(0,platformDelta,0));shift.Y+=platformDelta;
            }
            Ground=Local(arc,shift,"g00");
            Wall=Local(arc,shift,"w00");
        }else if(plan.Number==9 && plan.Level!=null) {
            for(int part=0;part<3;part++){
                V place=LevelDesign.PillarOrigin(arc,part);
                var e=arc.Find(Entry.MOD,"k00m0"+part);
                var model=new Model(arc.Raw(e),e);
                model.Materials(arc);Translate(model,place);
                if(part==0){
                    var edited=plan.Level.Models[e.Id];
                    for(int i=0;i<model.Points.Length;i++)model.Points[i]=edited.Points[i]+place;
                }
                Pieces.Add(model);
            }
        }else if(plan.Number==4) {
            Piece(arc,"m01a04d-k00","k00m00",1504);
            var other=Piece(arc,"m01a04d-k01","k01m00",1472);
            if(plan.Level!=null && plan.Level.Terraced)foreach(Model m in Pieces){
                var target=plan.Level.Models[m.Member.Id];
                V place=m.Member.Leaf=="k00m00"?new V(2000,-600,-1500):other;
                Bin.Check(m.Original.Length==target.Points.Length,"Bridge topology mismatch");
                if(plan.Level.Span!=null)place=plan.Level.Span.Origins[m.Member.Leaf];
                for(int i=0;i<m.Points.Length;i++)m.Points[i]=target.Points[i]+place;
            }
        }
    }
    V Piece(Arc arc,string sdl,string key,int pos) {
        var e=arc.Find(0x4c0db839,sdl);
        var m=arc.Find(Entry.MOD,key);
        Bin.Check(e!=null && m!=null,"Missing local scene "+key);
        var offset=V.Read(arc.Raw(e),pos);
        var model=new Model(arc.Raw(m),m);
        model.Materials(arc);Translate(model,offset);
        Pieces.Add(model);return offset;
    }
    static Collision Local(Arc arc,V offset,string kind) {
        var e=arc.Find(Entry.SBC,"m01a07d-k00-a-"+kind);
        Bin.Check(e!=null,"Missing platform layer "+kind);
        var c=new Collision(arc.Raw(e),e);
        Translate(c,offset);return c;
    }
}
// Host-side section tests. The clearance cylinder is an editor gauge, not
// an inferred game actor. A climb is deliberately excluded from the walks.
sealed class FieldWalk {
    public int Samples;
    public double Steepest,FaceGrade;
    public float Rise;
    public static readonly V[][] Paths={
        new[]{new V(-1637,0,6610),new V(-1260,0,6260),new V(-570,0,5740),new V(-225,0,5110),new V(0,0,4330),
            new V(0,0,3640),new V(0,0,2060),new V(0,0,840),new V(0,0,-260)},
        new[]{new V(0,0,-260),new V(1740,0,-260),new V(2350,0,-260),new V(2989,0,-286)},
        new[]{new V(0,0,-260),new V(0,0,-1760)},
        new[]{new V(0,0,-2250),new V(0,0,-3980),new V(-329,0,-7099)}
    };
    public readonly List<V[]> Lines=new List<V[]>();
    public static float Height(Collision g,V q){return Highest(g,q,true);}
    static float Highest(Collision g,V q,bool main) {
        int unused;return Highest(g,q,main,out unused);
    }
    static float Highest(Collision g,V q,bool main,out int face) {
        float best=float.NegativeInfinity;face=-1;
        for(int j=0;j<g.Faces.Length;j++) {
            var t=g.Faces[j];V w;
            if(!t.Project(g.Points,q,out w))continue;
            int slot=FieldLayout.Slot(g,j);
            if(main && (slot==0 || slot==17))continue;
            float y=t.Y(g.Points,w);
            if(y>best){best=y;face=j;}
        }
        return best;
    }
    static int Clip(V[] src,int n,V[] dst,float y,float sign) {
        int count=0;
        for(int j=0;j<n;j++){
            var a=src[j];var b=src[(j+1)%n];
            float u=sign*(a.Y-y),v=sign*(b.Y-y);
            if(u>=0)dst[count++]=a;
            if(u*v<0)dst[count++]=a+(b-a)*(u/(u-v));
        }
        return count;
    }
    readonly V[] section=new V[6],temp=new V[6];
    void Clear(Collision w,V q) {
        const int radius=74;
        var p=w.Points;
        foreach(var t in w.Faces) {
            var hi=t.High(p);var lo=t.Low(p);
            if(q.Y+220<lo.Y || q.Y+3>hi.Y || hi.X<q.X-radius || lo.X>q.X+radius || hi.Z<q.Z-radius || lo.Z>q.Z+radius)continue;
            section[0]=p[t.A];section[1]=p[t.B];section[2]=p[t.C];
            int n=Clip(section,3,temp,q.Y+3,1);
            n=Clip(temp,n,section,q.Y+220,-1);
            float left=float.PositiveInfinity,right=float.NegativeInfinity;
            for(int k=0;k<n;k++) {
                var a=section[k]-q;var b=section[(k+1)%n]-q;
                a.Y=b.Y=0;V d=b-a;
                float lambda=Math.Max(0,Math.Min(1,-a.Dot(d)/Math.Max(1e-9f,d.Dot(d))));
                float cross=a.X*b.Z-a.Z*b.X;
                left=Math.Min(left,cross);right=Math.Max(right,cross);
                Bin.Check((a+d*lambda).Length>=radius,"Wall near the approach at "+q);
            }
            if(n>=3 && right-left>.001f) {
                var normal=t.Cross(p);
                if(Math.Abs(normal.Y)>.001f)Bin.Check(left<=0 && right>=0,"Wall above the approach at "+q);
            }
        }
    }
    public static FieldWalk Check(Collision g,Collision w,Collision shell,FieldScenery local) {
        var walk=new FieldWalk();
        foreach(var path in Paths) {
            var points=new List<V>();
            for(int k=1;k<path.Length;k++){
                var a=path[k-1];var b=path[k];
                int count=(int)Math.Ceiling((a-b).Length/30);
                for(int j=k==1?0:1;j<=count;j++) {
                    var q=a+(b-a)*((float)j/count);
                    int face;q.Y=Highest(g,q,true,out face);
                    Bin.Check(q.Y>1000 && q.Y<9000,"Missing route support at "+q);
                    double angle=FloorMetrics.Angle(Gradient.Of(g.Faces[face],g.Points));
                    walk.FaceGrade=Math.Max(walk.FaceGrade,angle);
                    Bin.Check(angle<32,"Steep cross-slope near "+q);
                    Bin.Check(Highest(local.Ground,q,false)<q.Y+1,"Platform above approach at "+q);
                    if(points.Count>0) {
                        var prev=points[points.Count-1];
                        double slope=Math.Atan2(Math.Abs(q.Y-prev.Y),q.DistanceXZ(prev))*180/Math.PI;
                        walk.Steepest=Math.Max(walk.Steepest,slope);
                        Bin.Check(slope<32,"Excessive approach grade at "+q);
                    }
                    walk.Clear(w,q);walk.Clear(shell,q);walk.Clear(local.Wall,q);
                    points.Add(q);walk.Samples++;
                }
            }
            walk.Lines.Add(points.ToArray());
        }
        walk.Rise=Highest(g,new V(0,0,-1990),true)-Highest(g,new V(0,0,-1970),true);
        Bin.Check(walk.Rise>1400 && walk.Rise<1800,"Unexpected upper climb section");
        return walk;
    }
}
}
