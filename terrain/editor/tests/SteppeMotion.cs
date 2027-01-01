using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
static partial class Tests {
    static Scene Combat(Source source,AreaRules r) {
        var w=new Scene(source,source.Areas.Single(a=>a.Id==r.Id));
        Require(w.Writable && w.Site==r.Focus && w.Layers.Count==5 && w.Ground.SteppeLayout && w.Shell.SteppeLayout,"combat profile "+r.Id);
        Require(w.Ground.Encode().SequenceEqual(w.Ground.Bytes) && w.Shell.Encode().SequenceEqual(w.Shell.Bytes) &&
            w.Surface.Encode().SequenceEqual(w.Surface.Bytes),"no-op "+source.Game.Region+" "+r.Id);
        return w;
    }
    static void TestSteppeMotion(string root) {
        var src=Source.Default(Profile.All[0]);
        var history=new List<object>();
        int ok=0,stopped=0;
        foreach(var r in AreaRules.Combat) {
            var w=Combat(src,r);
            var g=w.Ground;
            int applied=0,blocked=0;
            foreach(int id in r.Sites) {
                int successes=0;
                foreach(int requested in new[]{90,-90}) {
                    V p=g.Points[id];
                    int f=Array.FindIndex(g.Faces,t=>t.A==id || t.B==id || t.C==id);
                    w.Begin(f,p);
                    try {
                        w.ApplyPending(new List<Edit>{new Edit{Vertex=id,Y=p.Y+requested}});
                        w.Synchronize();
                        float dy=g.Points[id].Y-p.Y;
                        if(dy!=0) {
                            var result=CheckResult.Run(w);
                            Require(result.Ok && Math.Sign(dy)==Math.Sign(requested) && Math.Abs(dy)<=90.001 &&
                                result.ModifiedGround==1 && result.ModifiedModel>0 && result.FixedContactDrift<4,
                                r.Id+" point "+id+" request "+requested+" "+result.Message);
                            successes++;applied++;
                        } else {
                            Require(w.ReachedLimit && w.Ground.Changes==0 && w.Surface.Changes==0 && w.Shell.Changes==0,"controlled stop");
                            blocked++;
                        }
                        history.Add(new {area=r.Id,vertex=id,request=requested,actual=dy,limit=w.LimitReason});
                    } finally {w.Cancel();}
                }
                Require(successes>0,r.Id+" blocked in both directions at "+id);
            }
            Console.WriteLine("Steppe   "+r.Id+"   "+r.Sites.Length+" sites, "+applied+" movements, "+blocked+" stops");
            ok+=applied;stopped+=blocked;
        }
        File.WriteAllText(Path.Combine(root,"steppe-motion.json"),Bin.Json(new {
            scope="JPN offline single-site assisted probes against the installed source. No game loaded.",
            applied=ok,stopped=stopped,probes=history}));
    }
    static void TestClippedContact() {
        var a=new[]{new V(0,0,0),new V(0,0,100),new V(100,0,0)};
        var b=a.ToArray();b[1].Y=90;b[2].Y=-90;
        var t=new Tri(0,1,2,0);
        var clip=new ContactPolygon();
        int count=clip.Collect(t,a,t,b,45);
        var corners=Enumerable.Range(0,count).Select(i=>clip[i]).ToArray();
        Require(count==5 && corners.Count(p=>Math.Abs(p.Gap)==45)==4,"cut both height boundaries");
        var changed=a.ToArray();changed[1].Y=14;
        Require(corners.Max(q=>t.Y(changed,q.Ground))>10,"new height-band corners catch a large interior drift");
        var sample=new Mesh { Original=a.Concat(a.Select(v=>v+new V(0,20,0))).ToArray(),Faces=new[]{t,new Tri(3,4,5,0)} };
        var order=new LayerOrder(sample,face=>face.A==0);
        var check=sample.Original.ToArray();
        check[2].Y=9;
        Require(order.Samples==3 && order.Fits(check),"separate native surfaces with positive clearance");
        check[2].Y=11;
        Require(!order.Fits(check),"conservative stacked ground clearance");
        check[2].Y=21;
        Require(!order.Fits(check),"crossing another floor refused");
        sample.Original[3].Y=-20;
        order=new LayerOrder(sample,face=>face.A==0);
        check=sample.Original.ToArray();check[2].Y=.25f;
        Require(!order.Fits(check),"an existing floor intersection stays put");
    }
    // Exercise edits on top of the nonzero heights from the actual staged
    // project. A zero displacement may be an active limit or a level slope.
    static void TestSteppeBrushes(string root) {
        var s=Source.Default(Profile.All[0]);
        var modes=new[]{Tool.Raise,Tool.Smooth,Tool.Step,Tool.Target,Tool.Soften,Tool.Ramp};
        var results=new List<object>();
        int changed=0,limited=0;
        foreach(var rule in AreaRules.Combat) {
            var path=Path.Combine(root,"Steppe-Azahar-all","projects",rule.Id+".terrain");
            var project=Project.Read(path);
            var scene=project.Open(s);
            var g=scene.Ground;
            int motions=0;
            for(int pass=0;pass<3;pass++)foreach(var mode in modes) {
                int start=pass==0?rule.Focus:rule.Sites[(pass*11+(int)mode*3)%rule.Sites.Length];
                var hit=Hit(scene,start);
                var tri=g.Faces[hit.Face];
                int end=new[]{tri.A,tri.B,tri.C}.OrderByDescending(k=>g.Points[k].DistanceXZ(hit.Point)).First();
                var tip=new GroundHit(hit.Face,g.Points[end]);
                var tool=new BrushSettings{Tool=mode,LevelLocked=true,Height=hit.Point.Y+(pass==1?-50:50),
                    Flow=pass!=2,Delta=35,Radius=pass==0?365:pass==1?625:280,Clip=true,Strength=.85f,Rate=160};
                var gesture=new Landscape();
                bool secondary=pass==1 && mode!=Tool.Target && mode!=Tool.Ramp;
                Require(gesture.Begin(scene,tool,hit,secondary),"floor gesture "+rule.Id+" "+mode);
                for(int n=0;n<4;n++)gesture.Advance(mode==Tool.Ramp?tip:hit,.035f);
                var preview=g.Points.ToArray();
                bool moved=gesture.End(false);
                Require(preview.SequenceEqual(g.Points),"assisted floor stroke matches the preview");
                if(scene.ReachedLimit)limited++;
                if(moved) {
                    motions++;changed++;
                    var result=CheckResult.Run(scene);
                    Require(result.Ok,"floor touch-up "+rule.Id+" "+mode+" "+result.Message);
                    scene.History(false);
                }
                Require(!scene.Dirty && scene.Undo.Count==0 && Project.From(scene).EditSha==project.EditSha,
                        "floor undo matches staged project");
                results.Add(new {area=rule.Id,tool=mode.ToString(),pass=pass,vertex=start,changed=moved,
                    secondary=secondary,limit=scene.LimitReason});
            }
            Require(motions>0,"no manual adjustment possible in "+rule.Id);
        }
        File.WriteAllText(Path.Combine(root,"steppe-strokes.json"),Bin.Json(new {
            scope="JPN assisted gestures on seven staged floor projects. Every test resets to its preset.",
            attempts=results.Count,changed=changed,limited=limited,probes=results}));
        Console.WriteLine("Floor strokes   {0} of {1} changed, {2} with a limit",changed,results.Count,limited);
    }
}
}
