using System;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Input;

namespace Terrain {
// Preview on a separate, freshly decoded scene. Free projects, masks, source
// archives and the undo stacks remain untouched until Apply is confirmed.
sealed class PatchFit {
    readonly Scene source;
    readonly Snapshot before;
    V[] after;
    public int OriginalCount,Excluded,Reduced,Kept,ResultCount;
    public float PeakBefore,PeakAfter;
    public bool Ready {get{return after!=null;}}
    public bool AlreadyValid {get;private set;}
    public string Message {get;private set;}
    public PatchFit(Scene w) {
        Bin.Check(w!=null && w.Writable,"Open an editable area to fit a patch.");
        source=w;
        before=new Snapshot(w);
        var g=w.Ground;
        var current=CheckResult.Run(w,false);
        OriginalCount=g.Changes;
        if(current.Ok) {
            AlreadyValid=true;Message="All edits already pass the offline geometry checks. Use Check patch to verify the source and export.";
            return;
        }
        var pending=new List<Edit>();
        for(int i=0;i<g.Points.Length;i++) {
            float dy=g.Points[i].Y-g.Original[i].Y;
            if(dy==0)continue;
            PeakBefore=Math.Max(PeakBefore,Math.Abs(dy));
            if(!w.Border[i] && w.Rules.Allowed(i))pending.Add(new Edit{Vertex=i,Y=g.Points[i].Y});
            else Excluded++;
        }
        if(pending.Count==0) {
            Message="No edited points are within the checked sites. Keep this project and turn on Patch sites to find eligible points.";
            return;
        }
        var candidate=new Scene(w.Source,w.Area);
        Bin.Check(candidate.Writable,"The source archives no longer match the editing session.");
        candidate.ApplyPending(pending);
        candidate.Synchronize();
        var check=CheckResult.Run(candidate,false);
        // Some non-linear conditions, including normal and bounds encoding,
        // are evaluated only when a complete candidate is available.
        if(!check.Ok && candidate.Ground.Changes!=0) {
            float good=0,bad=1;
            for(int k=0;k<12;k++) {
                float t=(good+bad)*0.5f;
                ApplyScale(candidate,pending,t);
                if(CheckResult.Run(candidate,false).Ok)good=t;else bad=t;
            }
            ApplyScale(candidate,pending,good);
            check=CheckResult.Run(candidate,false);
        }
        if(!check.Ok) {
            Message="No checked motion remains. Keep the project or try a different point or direction.\n\n"+check.Message;
            return;
        }
        var result=candidate.Ground.Points;
        for(int i=0;i<result.Length;i++) {
            if(result[i].Y!=before.Points[i].Y && before.Protected[i]) {
                Message="Protected vertex "+i+" would move. Unmask it with 7 + right drag or keep the current project.";
                return;
            }
            float dy=result[i].Y-g.Original[i].Y;
            if(dy==0)continue;
            PeakAfter=Math.Max(PeakAfter,Math.Abs(dy));
            if(result[i].Y==before.Points[i].Y)Kept++;else Reduced++;
        }
        ResultCount=Kept+Reduced;
        int stopped=OriginalCount-Excluded-ResultCount;
        Message=string.Format("Fit this project to the checked patch sites?\n\nGround points   {0} → {1}\nKept at the requested height   {2}\nReduced   {3}\nOutside patch sites   {4}\nStopped at geometry limits   {5}\nPeak |ΔY|   {6:0.##} → {7:0.##}\n\n"+
            "Excluded and stopped points return to their original heights. Masks stay in place.\n\n"+
            "Yes applies one undoable edit and enables Patch assist. Save the result as a new project. No leaves the full edit unchanged.",
            OriginalCount,ResultCount,Kept,Reduced,Excluded,stopped,PeakBefore,PeakAfter);
        after=result;
    }
    static void ApplyScale(Scene candidate,List<Edit> pending,float t) {
        var g=candidate.Ground;
        foreach(var e in pending) {
            float y=g.Original[e.Vertex].Y;
            g.Points[e.Vertex].Y=y+(e.Y-y)*t;
        }
        candidate.Synchronize();
    }
    public void Apply() {
        Bin.Check(Ready,"No valid fitted patch.");
        Bin.Check(before.Points.SequenceEqual(source.Ground.Points) && before.Protected.SequenceEqual(source.Mask),
            "Terrain changed. Review this fit again.");
        source.Begin(source.AnchorFace,source.Center);
        try {
            Array.Copy(after,source.Ground.Points,after.Length);
            source.Synchronize();
            var check=CheckResult.Run(source,false);
            Bin.Check(check.Ok,check.Message);
            source.Finish();
        } catch {source.Cancel();throw;}
    }
}
sealed partial class Editor {
    void ReviewFit() {
        PatchFit fit;
        try {
            Mouse.OverrideCursor=Cursors.Wait;
            fit=new PatchFit(World);
        } finally {Mouse.OverrideCursor=null;}
        if(!fit.Ready) {
            Text("Status",fit.Message);
            MessageBox.Show(Window,fit.Message,"Fit to patch",MessageBoxButton.OK,MessageBoxImage.Information);
            return;
        }
        if(MessageBox.Show(Window,fit.Message,"Review fitted terrain",MessageBoxButton.YesNo,MessageBoxImage.Question,
            MessageBoxResult.No)!=MessageBoxResult.Yes)return;
        fit.Apply();
        project=null;
        ChooseMode(true);
        Refresh("Fitted "+fit.ResultCount+" of "+fit.OriginalCount+" ground edits. Ctrl+Z restores the full project. Save under a new name.");
    }
}
}
