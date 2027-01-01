using System;
using System.Collections.Generic;

namespace Terrain {
sealed partial class LayoutSolver {
    // Wider transitions in Area 04 need a little more freedom than the
    // rolling terrain elsewhere. These are authoring limits in degrees.
    internal static double FoldLimit(int number){return number==4?7.5:5;}

    // Relative rotation about a shared edge is the difference between
    // the two cross-slope angles, measured in a frame along that edge.
    V AngularRate(Gradient g,FloorFold edge,out double angle) {
        double n=g.SlopeX*edge.X+g.SlopeZ*edge.Z;
        double e=g.SlopeZ*edge.X-g.SlopeX*edge.Z;
        double q=Math.Sqrt(1+e*e),den=q*q+n*n;
        angle=Math.Atan2(n,q);
        double across=q/den,along=-n*e/(den*q);
        return g.X*(float)(across*edge.X-along*edge.Z)+g.Z*(float)(across*edge.Z+along*edge.X);
    }
    void ProtectFolds() {
        var g=plan.Ground;
        foreach(var fold in FloorFold.Build(plan.World,true)){
            if(!Active(g,fold.Left) && !Active(g,fold.Right))continue;
            double a,b;
            var va=AngularRate(fold.A,fold,out a);
            var vb=AngularRate(fold.B,fold,out b);
            double deg=Math.Abs(a-b)*180/Math.PI;
            double range=deg+(plan.Number==4?(deg>22?7.5:6.75):4.6);
            if(deg<=22)range=Math.Min(range,Math.Max(20.6,deg));
            range*=Math.PI/180;
            Add(g,fold.Left,va.X,va.Y,va.Z);
            Add(g,fold.Right,-vb.X,-vb.Y,-vb.Z);
            Store(-range-a+b,range-a+b,"fold");
        }
    }

    // A preliminary solution reveals shallow strips between the larger
    // platforms. Encourage a gentle cross-slope in eight directions without
    // flattening an entire vertical stack or cutting through a protected lip.
    readonly List<Row> lowGrade=new List<Row>();
    void PrepareFloor() {
        var g=plan.Ground;
        var raw=g.Original;var edited=g.Mesh.Points;
        var section=plan.Number==4?FieldStats.SouthFaces(plan):null;
        double limit=plan.Number==4?.158:.143;
        for(int j=0;j<g.Faces.Length;j++){
            // Give the south court priority and soften shallow links on the
            // opposite bank. Leave the bridge and its approaches independent.
            bool court=section!=null && section.Contains(j);
            if(!court && ((section!=null && g.Faces[j].High(raw).Z> -450) || Excluded(g,j)))continue;
            var t=g.Faces[j];
            var a=Gradient.Of(t,raw);
            if(a.Area<50 || !Active(g,t))continue;
            double angle=FloorMetrics.Angle(Gradient.Of(t,edited));
            double threshold=section==null?13.5:(court?15.3:12.3);
            if(angle>threshold)continue;
            for(int i=0;i<8;i++){
                double dx=Math.Cos(Math.PI*i/8),dz=Math.Sin(Math.PI*i/8);
                double slope=a.SlopeX*dx+a.SlopeZ*dz;
                var u=a.X*(float)dx+a.Z*(float)dz;
                Add(g,t,u.X,u.Y,u.Z);
                int size=rows.Count;
                Store(-limit,limit,"low grade");
                if(rows.Count==size)continue;
                var row=rows[size];rows.RemoveAt(size);
                row.Low-=slope*row.Scale;row.High-=slope*row.Scale;
                lowGrade.Add(row);
            }
        }
    }

    // Re-evaluate the true dihedral angle on the rounded geometry. Add a
    // tangent constraint to correct remaining bends after the linear pass.

    int GuardCorners(double extra) {
        var g=plan.Ground;
        var pts=g.Mesh.Points;
        int cuts=0;
        foreach(var f in FloorFold.Build(plan.World,true)) {
            if(!Active(g,f.Left) && !Active(g,f.Right))continue;
            double stop=f.Angle+extra;
            if(f.Angle<22)stop=Math.Min(stop,22);
            double err=f.Measure(pts)-stop;
            if(err<-.005)continue;
            var a=Gradient.Of(f.Left,pts);var b=Gradient.Of(f.Right,pts);
            double angleA,angleB;
            var va=AngularRate(a,f,out angleA);var vb=AngularRate(b,f,out angleB);
            double s=angleA>angleB?1:-1;
            Add(g,f.Left,s*va.X,s*va.Y,s*va.Z);
            Add(g,f.Right,-s*vb.X,-s*vb.Y,-s*vb.Z);
            double q=0;
            for(int j=0;j<n;j++)q+=co[j]*x[idx[j]];
            Store(-1e7,Math.Max(0,q-(err+.13)*Math.PI/180),"crease");
            cuts++;
        }
        return cuts;
    }

    public static void CheckFolds(FieldLayout layout,IEnumerable<FloorFold> folds) {
        var mesh=layout.World.Ground;
        double extra=FoldLimit(layout.Number);
        foreach(var f in folds) {
            double cap=f.Angle+extra;
            if(f.Angle<=FloorFold.Sharp)cap=Math.Min(cap,FloorFold.Sharp);
            Bin.Check(f.Measure(mesh.Points)<=cap+.0001,"A ground bend exceeds the limit on "+
                layout.World.Area.Id+". Reduce the strength or adjust a local target.");
        }
    }

    public void Solve(int count) {
        SolveCore(count,false);
        for(int pass=0;pass<(plan.Number==4?2:1);pass++){
            lowGrade.Clear();PrepareFloor();
            if(lowGrade.Count>0)SolveCore(count,true);
        }
        for(int i=0;i<8;i++){
            if(i==3)lowGrade.Clear();
            if(GuardCorners(FoldLimit(plan.Number))==0)break;
            SolveCore(count,true);
        }
    }
}
}
