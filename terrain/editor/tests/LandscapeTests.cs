using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
static partial class Tests {
    static Scene Trial(Source source) {
        return new Scene(source,source.Areas.Single(a=>a.Id=="m01a01"));
    }
    static GroundHit Hit(Scene w,int vertex) {
        var g=w.Ground;
        int idx=Array.FindIndex(g.Faces,t=>t.A==vertex || t.B==vertex || t.C==vertex);
        return new GroundHit(idx,g.Points[vertex]);
    }
    static void TestLandscape() {
        var w=Trial(Source.Default(Profile.All[0]));
        var gesture=new Landscape();
        var b=new BrushSettings();
        var c=Hit(w,410);
        var end=Hit(w,543);
        var path=w.BrushSurface.Trace(c.Point,c.Face,end.Point,end.Face);
        Require(path!=null && w.BrushSurface.FaceAt((c.Point+end.Point)*0.5f,path)>=0,"connected trace");
        Require(w.BrushSurface.Trace(c.Point,c.Face,Hit(w,0).Point,Hit(w,0).Face)==null,"reject disconnected drag");
        Require(w.BrushSurface.Footprint(c.Point,c.Point,c.Face,245).SetEquals(new[]{409,410,543,568}),"brush preview exact IDs");
        foreach(int hz in new[]{10,30,60,120}) {
            int undo=w.Undo.Count;
            Require(gesture.Begin(w,b,c,false),"start a hold");
            for(int k=0;k<hz;k++)gesture.Advance(c,1f/hz);
            Require(gesture.End(false) && w.Undo.Count==undo+1,"hold coalescing");
            Require(Math.Abs(w.Ground.Points[410].Y-w.Center.Y-32.5f)<0.002f,"timed rise "+hz);
            Require(w.Surface.Changes>0 && w.Shell.Changes>0,"continuous sync");
            w.History(false);
        }
        gesture.Begin(w,b,c,true);gesture.Advance(c,0.05f);gesture.End(false);
        Require(Math.Abs(w.Ground.Points[410].Y-w.Center.Y+4f)<0.001f,"right button lowers");
        w.History(false);
        int redo=w.Redo.Count;
        gesture.Begin(w,b,c,false);gesture.Advance(end,0.09f);
        Require(w.Ground.Changes>0,"mid-stroke movement");
        gesture.End(true);
        Require(w.Ground.Changes==0 && w.Surface.Changes==0 && w.Shell.Changes==0 && w.Redo.Count==redo,"cancel preserves redo");
        b.Flow=false;
        gesture.Begin(w,b,c,false);gesture.Advance(c,0.15f);gesture.End(false);
        Require(Math.Abs(w.Ground.Points[410].Y-w.Center.Y-30)<0.001f,"one peak per gesture");
        w.Reset();
        b.Flow=true;b.Tool=Tool.Target;
        var triangle=w.Ground.Faces[c.Face];
        V interior=(w.Ground.Points[triangle.A]+w.Ground.Points[triangle.B]+w.Ground.Points[triangle.C])*(1f/3);
        Require(!gesture.Begin(w,b,new GroundHit(c.Face,interior),true) && b.Height==interior.Y &&
            b.LevelLocked && w.Ground.Changes==0,"sample height inside face without editing");
        b.Height=c.Point.Y+6.75f;
        gesture.Begin(w,b,c,false);gesture.Advance(c,0.15f);gesture.End(false);
        Require(w.Ground.Points[410].Y==b.Height,"level reaches sampled height without overshoot");
        w.Reset();
        gesture.ClearSamples(b);
        Require(!b.LevelLocked && !gesture.SlopeEnd.HasValue,"clear samples");
        b.Tool=Tool.Smooth;
        gesture.Begin(w,b,c,false);gesture.End(false);
        float mild=Math.Abs(w.Ground.Points[410].Y-c.Point.Y);w.Reset();
        gesture.Begin(w,b,c,true);gesture.End(false);
        Require(mild>0 && Math.Abs(w.Ground.Points[410].Y-c.Point.Y)>mild*2,"strong secondary smoothing");
        w.Reset();b.Tool=Tool.Ramp;
        gesture.Begin(w,b,c,false);gesture.Advance(end,0.03f);gesture.End(false);
        var slope=w.Ground.Points.ToArray();
        Require(w.Ground.Changes>0 && slope[410].Y==c.Point.Y && slope[543].Y==end.Point.Y,"two-ended slope");
        w.Reset();
        Require(!gesture.Begin(w,b,end,true) && gesture.SlopeEnd.HasValue && w.Ground.Changes==0,"slope pin is read only");
        gesture.Begin(w,b,c,false);gesture.End(false);
        Require(w.Ground.Points.SequenceEqual(slope),"pinned slope");
        w.Reset();gesture.ClearSamples(b);
        gesture.Begin(w,b,c,false);gesture.Advance(end,0.1f);gesture.Advance(c,0.1f);gesture.End(false);
        Require(w.Ground.Changes==0,"zero-length ramp discards previous preview");
        b.Tool=Tool.Protect;
        gesture.Begin(w,b,c,false);gesture.End(false);
        Require(w.Mask.Count(m=>m)==4,"mask footprint");
        b.Tool=Tool.Raise;
        gesture.Begin(w,b,c,false);gesture.End(false);
        Require(w.Ground.Changes==0,"continuous mask protection");
        b.Tool=Tool.Protect;
        gesture.Begin(w,b,c,true);gesture.End(false);
        Require(w.Mask.All(m=>!m),"right button clears mask");
        b.Tool=Tool.Raise;b.Radius=40;
        var other=Hit(w,367);
        gesture.Begin(w,b,end,false);
        gesture.Advance(other,0.025f);
        Require(!gesture.Blocked,"fast movement across faces");gesture.End(false);
        Require(w.Ground.Points[367].Y>other.Point.Y,"fast drag reaches end");
        w.Reset();b.Radius=320;b.Clip=true;b.Flow=false;b.Delta=40;
        gesture.Begin(w,b,c,false);gesture.End(false);
        Require(gesture.Retained>0 && gesture.Retained<1 && CheckResult.Run(w).Ok,"fit an excessive stamp");
        w.History(false);
        Require(w.Ground.Changes==0,"fit is one undo");
        b.Flow=true;b.Radius=440;
        gesture.Begin(w,b,c,true);
        for(int i=0;i<10;i++)gesture.Advance(c,0.125f);
        gesture.End(false);
        Require(Enumerable.Range(0,w.Ground.Points.Length).All(i=>PatchSites.Contains(i) || w.Ground.Points[i].Y==w.Ground.Original[i].Y),
            "assist clips to qualified sites");
        Require(CheckResult.Run(w).Ok,"fit continuous stroke");
        b.Radius=245;b.Delta=30;
        foreach(bool down in new[]{false,true}) {
            float last=0;
            foreach(int ticks in new[]{22,60,100}) {
                w.Reset();
                gesture.Begin(w,b,c,down);
                for(int i=0;i<ticks;i++)gesture.Advance(c,0.1f);
                gesture.End(false);
                float delta=w.Ground.Points[410].Y-w.Center.Y;
                Require(w.ReachedLimit && CheckResult.Run(w).Ok && (down?delta<0:delta>0),"bounded long hold");
                if(last!=0)Require(Math.Abs(delta)>=Math.Abs(last)-0.001,"continued pressure cannot reverse the center");
                if(ticks==100)Require(Math.Abs(last-delta)<0.001,"center saturates after neighboring points stop");
                last=delta;
            }
        }
        w.Reset();b.Clip=false;b.Radius=245;
        gesture.Begin(w,b,c,false);gesture.Advance(c,60);gesture.End(false);
        Require(Math.Abs(w.Ground.Points[410].Y-c.Point.Y)<10,"stalled timer bounded");
        Console.WriteLine("Landscape   timed strokes, sample, slope, masks, brush limits and cancellation");
    }
}
}
