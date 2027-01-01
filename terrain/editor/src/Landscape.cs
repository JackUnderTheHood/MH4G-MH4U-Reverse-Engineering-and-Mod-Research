using System;

namespace Terrain {
struct GroundHit {
    public int Face;
    public V Point;
    public GroundHit(int face,V point) { Face=face;Point=point; }
}

// One captured drag owns one undo snapshot, regardless of timer frequency.
// Picks during a drag use the pre-stroke surface to prevent cursor creep.
sealed class Landscape {
    public GroundHit? SlopeEnd;
    public GroundHit Start,Last;
    public bool Active {get{return scene!=null;}}
    public bool Flow {get;private set;}
    public bool Secondary {get;private set;}
    public bool Blocked {get;private set;}
    public float Retained {get;private set;}
    public string Hint {get;private set;}
    public BrushSettings Stroke {get;private set;}
    Scene scene;

    public void ClearSamples(BrushSettings settings) {
        SlopeEnd=null;
        settings.LevelLocked=false;
    }
    public bool Begin(Scene w,BrushSettings settings,GroundHit hit,bool secondary) {
        Bin.Check(!Active,"Finish the current brush stroke first");
        Hint="";
        Blocked=false;
        Retained=1;
        if(w==null || !w.Writable || settings.Tool==Tool.Select)return false;
        if(!w.BrushSurface.Walkable(hit.Face)) {
            Hint="Pick a less steep ground face.";
            return false;
        }
        if(settings.Tool==Tool.Target && (secondary || !settings.LevelLocked)) {
            settings.Height=hit.Point.Y;
            settings.LevelLocked=true;
            Hint="Level sampled at Y "+hit.Point.Y.ToString("0.00")+". Paint with the left button.";
            if(secondary)return false;
        }
        if(settings.Tool==Tool.Ramp && secondary) {
            SlopeEnd=hit;
            Hint="Slope end set at Y "+hit.Point.Y.ToString("0.00")+". Left-click a start point. Esc clears the end.";
            return false;
        }
        Stroke=settings.Copy();
        Secondary=secondary;
        if(secondary)switch(settings.Tool) {
            case Tool.Raise:Stroke.Tool=Tool.Lower;break;
            case Tool.Lower:Stroke.Tool=Tool.Raise;break;
            case Tool.Protect:Stroke.Tool=Tool.Release;break;
            case Tool.Step:Stroke.Delta=-Stroke.Delta;break;
        }
        Flow=settings.Flow && (Stroke.Tool==Tool.Raise || Stroke.Tool==Tool.Lower ||
            Stroke.Tool==Tool.Smooth || Stroke.Tool==Tool.Target || Stroke.Tool==Tool.Soften);
        if(!Flow && !secondary && (Stroke.Tool==Tool.Smooth || Stroke.Tool==Tool.Soften))Stroke.Strength*=0.35f;
        Start=Last=hit;
        w.Begin(hit.Face,hit.Point);
        scene=w;
        // Give even a fast click a small, visible response. Continuous updates
        // use elapsed time rather than the number of Windows mouse messages.
        Advance(hit,1f/12f);
        return true;
    }

    public bool Advance(GroundHit hit,float seconds) {
        if(!Active)return false;
        bool ramp=Stroke.Tool==Tool.Ramp;
        if(ramp && SlopeEnd.HasValue){Start=hit;hit=SlopeEnd.Value;}
        var from=ramp?Start:Last;
        var surface=scene.BrushSurface;
        int[] path=surface.Trace(from.Point,from.Face,hit.Point,hit.Face);
        Blocked=path==null;
        if(Blocked) {
            Hint="The brush stopped at a gap or another surface. Release and start a new stroke.";
            if(ramp) {
                scene.PreviewSlope(Stroke,Start,Start);
                Last=Start;
                return true;
            }
            return false;
        }
        Hint="";
        if(ramp) {
            scene.PreviewSlope(Stroke,Start,hit);
        } else {
            float distance=hit.Point.DistanceXZ(Last.Point);
            float elapsed=Math.Max(0,Math.Min(0.15f,seconds));
            if(Flow)elapsed=Math.Max(elapsed,0.05f*distance/Stroke.Radius);
            if(Flow && elapsed<=0)return false;
            int steps=Math.Max(1,(int)Math.Ceiling(Math.Max(distance/(Stroke.Radius*0.22f),elapsed*30)));
            for(int k=1;k<=steps;k++) {
                V p=k==steps?hit.Point:Last.Point+(hit.Point-Last.Point)*((float)k/steps);
                int face=k==steps?hit.Face:surface.FaceAt(p,path);
                if(face>=0)scene.Paint(Stroke,p,face,Flow?elapsed/steps:0,Secondary);
            }
            scene.Synchronize();
        }
        Last=hit;
        return true;
    }
    public bool End(bool cancel) {
        if(!Active)return false;
        var w=scene;
        var count=w.Undo.Count;
        if(cancel)w.Cancel();
        else {
            if(Stroke.Clip && Stroke.Tool!=Tool.Protect && Stroke.Tool!=Tool.Release)
                FitTrial();
            w.Finish();
        }
        scene=null;
        return w.Undo.Count!=count;
    }
    void Interpolate(V[] wanted,float t) {
        var before=scene.PickingPoints;
        for(int i=0;i<wanted.Length;i++)
            scene.Ground.Points[i].Y=before[i].Y+(wanted[i].Y-before[i].Y)*t;
        scene.Synchronize();
    }
    // Optional patch assist scales only the current gesture. Keep an actual
    // passing sample even if the constraints are not monotone along the edit.
    void FitTrial() {
        var g=scene.Ground;
        Retained=scene.MotionRatio;
        if(scene.ReachedLimit)Hint="Patch assist   ·   "+scene.LimitReason+"   ·   "+Retained.ToString("0%")+" of requested motion applied.";
        if(g.Changes==0)return;
        var full=CheckResult.Run(scene,false);
        if(full.Ok)return;
        var wanted=(V[])g.Points.Clone();
        Interpolate(wanted,0);
        if(g.Changes>0 && !CheckResult.Run(scene,false).Ok) {
            g.Points=wanted;scene.Synchronize();
            Hint="The previous terrain is outside patch limits. Choose Fit to patch or undo prior edits.";
            return;
        }
        float good=0,bad=1;
        for(int i=0;i<7;i++) {
            float test=(good+bad)*0.5f;
            Interpolate(wanted,test);
            if(CheckResult.Run(scene,false).Ok)good=test;
            else bad=test;
        }
        Interpolate(wanted,good);
        Retained*=good;
        Hint=(good==0?"Stroke reverted. ":"Patch assist retained "+Retained.ToString("0%")+" of this stroke. ")+full.Message;
    }
}
}
