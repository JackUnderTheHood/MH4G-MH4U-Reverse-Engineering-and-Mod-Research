using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Web.Script.Serialization;

namespace Terrain {
static partial class Tests {
    static object Durations(List<double> times) {
        times.Sort();
        return new { count=times.Count,median=Math.Round(times[times.Count/2],4),
            p95=Math.Round(times[times.Count*95/100],4),max=Math.Round(times.Last(),4) };
    }
    static void PaintMatrix(string root) {
        var world=Trial(Source.Default(Profile.All[0]));
        var center=Hit(world,Scene.Anchor);
        var gesture=new Landscape();
        const int seed=23165;
        var rng=new Random(seed);
        var roi=Enumerable.Range(0,world.Ground.Points.Length).Where(world.InTrial).ToArray();
        var modes=new[]{Tool.Raise,Tool.Smooth,Tool.Step,Tool.Target,Tool.Soften,Tool.Ramp};
        int adjusted=0,changed=0,noChange=0,limited=0;
        var watch=Stopwatch.StartNew();
        var ticks=new List<double>();
        var releases=new List<double>();
        var reasons=new Dictionary<string,int>();
        for(int n=0;n<240;n++) {
            var hit=Hit(world,roi[rng.Next(roi.Length)]);
            var settings=new BrushSettings{Tool=modes[n%modes.Length],Height=world.Center.Y+rng.Next(-250,250),
                LevelLocked=true,Flow=rng.Next(3)!=1,Radius=rng.Next(40,600),Delta=rng.Next(10,101),
                Strength=rng.Next(1,101)/100f,Clip=true};
            bool down=rng.Next(2)==1 && settings.Tool!=Tool.Target && settings.Tool!=Tool.Ramp;
            Require(gesture.Begin(world,settings,hit,down),"matrix begin "+n);
            for(int j=0;j<10;j++) {
                double t=watch.Elapsed.TotalMilliseconds;
                gesture.Advance(settings.Tool==Tool.Ramp?center:hit,0.04f);
                ticks.Add(watch.Elapsed.TotalMilliseconds-t);
            }
            if(world.ReachedLimit) {
                limited++;
                if(!reasons.ContainsKey(world.LimitReason))reasons[world.LimitReason]=0;
                reasons[world.LimitReason]++;
            }
            var last=world.Ground.Points.ToArray();
            double start=watch.Elapsed.TotalMilliseconds;
            if(gesture.End(false))changed++;
            else noChange++;
            releases.Add(watch.Elapsed.TotalMilliseconds-start);
            if(!last.SequenceEqual(world.Ground.Points))adjusted++;
            if(world.Ground.Changes>0) {
                var check=CheckResult.Run(world);
                Require(check.Ok,"matrix stroke "+n+"  "+check.Message);
                var p=Project.From(world);
                var copy=new JavaScriptSerializer().Deserialize<Project>(Bin.Json(p));
                Require(copy.Validate()==world.Source.Game && copy.EditSha==p.EditSha,"serializable edit "+n);
            }
            world.Reset();
        }
        Require(changed>200 && limited>50 && adjusted==0,"matrix coverage and live constraints");
        var result=new {scope="Offline m01a01 geometry. Timing excludes rendering and event dispatch.",
            seed=seed,groundIds=roi,modes=modes.Select(x=>x.ToString()).ToArray(),attempts=240,
            changed=changed,unchanged=noChange,limited=limited,limitReasons=reasons,refitOnRelease=adjusted,
            advanceMs=Durations(ticks),releaseMs=Durations(releases)};
        File.WriteAllText(Path.Combine(root,"paint-matrix.json"),Bin.Json(result));
        Console.WriteLine("Brush matrix   "+Bin.Json(result));
    }
}
}
