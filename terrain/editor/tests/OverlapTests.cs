using System;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class Tests {
    static void TestCamOverlap(Scene w,string root) {
        w.Reset();
        // Each of these passed the earlier vertex-only and drift checks.
        foreach(var t in new[]{
            new {Id=604,Layer="g00 face 914"},new {Id=191,Layer="g00-shell face 225"},
            new {Id=367,Layer="Model face 4986"}}) {
            w.Ground.Points[t.Id].Y+=10;
            w.Synchronize();
            var result=CheckResult.Run(w);
            Require(!result.Ok && result.Message.Contains(t.Layer) && result.Message.Contains("cam face 11"),
                "detect "+t.Layer);
            if(w.Source.Game==Profile.All[0]) {
                string destination=Path.Combine(root,"rejected-"+t.Id);
                Fails(()=>Output.Patch(w,destination,false),"prevent single export "+t.Id);
                Require(!Directory.Exists(destination),"no partial export "+t.Id);
            }
            w.Reset();
            var gesture=new Landscape();
            var settings=new BrushSettings{Clip=true,Flow=false,Radius=40,Delta=10};
            var hit=Hit(w,t.Id);
            Require(gesture.Begin(w,settings,hit,false),"corner brush begins");
            var last=w.Ground.Points.ToArray();
            Require(gesture.End(false) && w.ReachedLimit && w.LimitReason.Contains("corner"),"live corner limit");
            Require(last.SequenceEqual(w.Ground.Points) && CheckResult.Run(w).Ok,"live corner fit");
            w.History(false);
            Require(w.Ground.Changes==0 && w.Shell.Changes==0 && w.Surface.Changes==0,"undo limited brush");
        }
    }
}
}
