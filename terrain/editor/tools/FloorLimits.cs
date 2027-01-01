using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;

namespace Terrain {
// The planner uses linear contact bounds plus circular limits on slopes.
// Relax the circles to supporting half-spaces, propagate point intervals,
// then let each triangle choose its own most favorable three heights.
// A feasible joint design can do worse than this optimistic estimate.
sealed partial class MotionLimits {
    static double Tangent(double a){return Math.Tan(a*Math.PI/180);}
    public double[][] Estimate() {
        foreach(var t in ground.Faces) {
            if(!Moves(t.A,null) && !Moves(t.B,null) && !Moves(t.C,null))continue;
            var grad=Gradient.Of(t,ground.Original);
            if(grad.Area==0)continue;
            double old=Math.Sqrt(grad.SlopeX*grad.SlopeX+grad.SlopeZ*grad.SlopeZ);
            // Relax to the highest permitted band, including its endpoint.
            double cap=old;
            foreach(double band in FloorPlanner.Bands)if(old<=Tangent(band)) {
                cap=Math.Min(old+.095,Tangent(band));break;
            }
            for(int n=0;n<24;n++) {
                double theta=n*Math.PI/24;
                float a=(float)Math.Cos(theta),b=(float)Math.Sin(theta);
                double center=a*grad.SlopeX+b*grad.SlopeZ;
                Project(t,grad.X*a+grad.Z*b,null,1);
                Store((float)(-cap-center-.00001),(float)(cap-center+.00001),"relaxed floor grade");
            }
        }
        var box=RelaxedRanges(indices);
        foreach(int i in indices) {
            double y=ground.Points[i].Y-ground.Original[i].Y;
            Bin.Check(box[0][i]<=0 && box[1][i]>=0 && box[0][i]<=y && box[1][i]>=y,"Preset escaped the relaxed interval at "+i);
        }
        return box;
    }
}
static class FloorLimits {
    sealed class Row {
        public double Degrees,Original,Staged,Optimistic;
        public int PossibleExtraFaces;
    }
    static object Survey(Scene w) {
        var g=w.Ground;
        var bounds=new TrialLimits(w).Constraints;
        bounds.AddGrades(g,null,false);
        bounds.AddGrades(w.Surface,w.VisualLinks,false);
        bounds.AddGrades(w.Shell,w.ShellLinks,true);
        foreach(var e in w.Folds)bounds.AddFold(e);
        var box=bounds.Estimate();
        var rows=FloorPlanner.Bands.Select(k=>new Row{Degrees=k}).ToArray();
        var possible=new List<object>();
        double total=0;
        for(int j=0;j<g.Faces.Length;j++) {
            var t=g.Faces[j];
            if(!w.Rules.Allowed(t.A) && !w.Rules.Allowed(t.B) && !w.Rules.Allowed(t.C))continue;
            var grad=Gradient.Of(t,g.Original);
            if(grad.Area<=0)continue;
            double old=FloorMetrics.Angle(grad),actual=FloorMetrics.Angle(Gradient.Of(t,g.Points));
            double best=MotionLimits.Minimum(t,grad,box);
            Bin.Check(best<=Math.Min(old,actual)+.0001,"Optimistic slope exceeds an observed slope");
            total+=grad.Area;
            foreach(var row in rows) {
                if(old<=row.Degrees)row.Original+=grad.Area;
                if(actual<=row.Degrees)row.Staged+=grad.Area;
                if(best<=row.Degrees)row.Optimistic+=grad.Area;
                if(best<=row.Degrees && actual>row.Degrees)row.PossibleExtraFaces++;
            }
            if(best<=10 && actual>10)possible.Add(new{face=j,area=grad.Area,old=old,staged=actual,relaxed=best});
        }
        var m=FloorMetrics.Measure(w);
        Bin.Check(Math.Abs(total-m.SurveyArea)<.001 && Math.Abs(rows[2].Staged-m.After.Under10)<.001,"Footprint mismatch");
        Console.WriteLine("{0}  at 10 deg   {1:0.00}% -> {2:0.00}%   optimistic {3:0.00}%   {4} possible extras",
            w.Area.Id,100*rows[2].Original/total,100*rows[2].Staged/total,100*rows[2].Optimistic/total,possible.Count);
        return new {area=w.Area.Id,checkedXZ=total,bands=rows,possible10=possible};
    }
    [STAThread] static int Main(string[] args) {
        Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
        try {
            var s=Source.Default(Profile.All.Single(p=>p.Region=="JPN"));
            Bin.Check(s.Verified,"Missing verified JPN profile");
            var results=new List<object>();
            foreach(var area in AreaRules.Combat) {
                var w=Project.Read(Path.Combine(args[0],area.Id+".terrain")).Open(s);
                Bin.Check(CheckResult.Run(w).Ok,"Failed offline export checks");
                results.Add(Survey(w));
            }
            Output.Guard(s,args[1]);
            using(var writer=new StreamWriter(new FileStream(args[1],FileMode.CreateNew)))
                writer.Write(Bin.Json(new {scope="Independent face relaxation of the current offline floor tool. Optimistic estimates may be unreachable.",results=results}));
            return 0;
        } catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
