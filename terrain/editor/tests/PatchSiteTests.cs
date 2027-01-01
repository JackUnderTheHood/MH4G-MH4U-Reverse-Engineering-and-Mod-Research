using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class Tests {
    // Recreate the local screen on the pinned geometry. The independent
    // Python survey then clips the actual incident faces against both walls
    // and cam before comparing its result with the application's site list.
    static string Exclusion(Scene w,int i) {
        var g=w.Ground;
        var q=g.Original[i];
        V weights;
        if(w.Border[i])return "border";
        if(w.Markers.Any(m=>m.DistanceXZ(q)<=800))return "SIS";
        foreach(var key in new[]{"w00","w00-shell"}) {
            var layer=w.Layers[key];
            foreach(var t in layer.Faces)for(int j=0;j<3;j++)
                if(BrushSurface.Distance(q,layer.Points[t[j]],layer.Points[t[(j+1)%3]])<=160)return "wall";
        }
        if(w.Surface.Closest(q,12,out weights)<0)return "visual_gap";
        if(w.Layers["cam"].Closest(q,150,out weights)<0)return "cam_gap";
        try {
            g.Points[i].Y+=5;
            w.Synchronize();
            if(w.Surface.Changes==0)return "no_model";
            if(w.Surface.Groups.Any(p=>!new[]{0,11,12,13}.Contains(p.Material) &&
                Enumerable.Range(p.Start,p.Count).Any(k=>w.Surface.Points[k].Y!=w.Surface.Original[k].Y)))return "material";
            if(w.Surface.Faces.Any(t=>t.Changed(w.Surface.Points,w.Surface.Original) && t.Cross(w.Surface.Original).Y<=0))return "model_orientation";
            foreach(var layer in new[]{w.Ground,w.Shell})for(int k=0;k<layer.Faces.Length;k++) {
                if(!layer.Faces[k].Changed(layer.Points,layer.Original))continue;
                for(int j=0;j<3;j++)if(layer.Bytes[layer.FaceAt+k*32+24+j]==0)return "protected_edge";
            }
            return "candidate";
        } finally {g.Points[i]=q;w.Synchronize();}
    }
    static void TestSites(string root) {
        var w=Trial(Source.Default(Profile.All[0]));
        var g=w.Ground;
        var range=Enumerable.Range(0,g.Points.Length).ToArray();
        var sites=PatchSites.Vertices;
        Require(sites.Distinct().SequenceEqual(sites) && sites.Length==99 && sites.All(range.Contains),"site list");
        Require(range.Count(i=>!w.Border[i])==388,"free sculpt coverage");
        Require(range.Where(w.InTrial).All(PatchSites.Contains),"reference sites included");
        var survey=new List<string>{"vertex,x,y,z,screen,reference,enabled"};
        foreach(int i in range) {
            string status=Exclusion(w,i);
            var q=g.Original[i];
            survey.Add(string.Format("{0},{1:R},{2:R},{3:R},{4},{5},{6}",i,q.X,q.Y,q.Z,status,w.InTrial(i)?1:0,PatchSites.Contains(i)?1:0));
            if(PatchSites.Contains(i))Require(status=="candidate","site screen "+i+" "+status);
        }
        File.WriteAllLines(Path.Combine(root,"site-screen.csv"),survey);
        var all=new List<string>{"vertex,delta,pass,model_points,shell_points,reason"};
        int passes=0;
        foreach(int id in sites) {
            bool useful=false;
            foreach(int delta in new[]{1,-1,5,-5,15,-15}) {
                g.Points[id].Y+=delta;w.Synchronize();
                var check=CheckResult.Run(w);
                if(check.Ok){passes++;useful=true;}
                all.Add(string.Format("{0},{1},{2},{3},{4},\"{5}\"",id,delta,check.Ok?1:0,w.Surface.Changes,w.Shell.Changes,
                    check.Ok?"":check.Message.Replace("\"","\"\"")));
                g.Reset();w.Synchronize();
            }
            Require(useful,"at least one nonzero checked motion at "+id);
        }
        File.WriteAllLines(Path.Combine(root,"patch-sites.csv"),all);
        var moves=new List<string>();
        var gesture=new Landscape();
        Func<Mesh,object> heights=mesh=>Enumerable.Range(0,mesh.Points.Length).Where(i=>mesh.Points[i].Y!=mesh.Original[i].Y)
            .Select(i=>new {vertex=i,y=mesh.Points[i].Y}).ToArray();
        foreach(int id in sites) {
            int moved=0;
            foreach(bool lower in new[]{false,true}) {
                var b=new BrushSettings{Clip=true,Flow=false,Radius=35,Delta=55};
                Require(gesture.Begin(w,b,Hit(w,id),lower),"site gesture "+id);
                if(gesture.End(false)) {
                    Require(CheckResult.Run(w).Ok,"assisted site "+id);
                    if(g.Points[id].Y!=g.Original[id].Y)moved++;
                    moves.Add(Bin.Json(new {site=id,lower=lower,g=heights(g),shell=heights(w.Shell),model=heights(w.Surface)}));
                    w.History(false);
                }
            }
            Require(moved>0,"assisted movement at "+id);
        }
        File.WriteAllLines(Path.Combine(root,"site-motion.jsonl"),moves);
        Console.WriteLine("Patch sites   "+sites.Length+" eligible / 388 movable, "+passes+" of "+(sites.Length*6)+" direct height probes passed");
    }
}
}
