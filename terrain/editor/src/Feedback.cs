using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;

namespace Terrain {
sealed partial class Editor {
    string completedStatus="",feedback="";
    int feedbackVertex=-1;
    float feedbackDelta;
    bool feedbackWarning;

    void ClearFeedback() {
        feedback=completedStatus="";
        feedbackVertex=-1;feedbackDelta=0;feedbackWarning=false;
    }
    static string Signed(float value) {
        if(value!=0 && Math.Abs(value)<.005)return value>0?"+<0.01":"-<0.01";
        return value.ToString("+0.##;-0.##;0");
    }
    string LimitCaption() {
        string reason=World.LimitReason??"patch limit";
        if(reason.Contains("cam"))return "Camera clearance";
        if(reason=="fixed contact")return "Fixed edge";
        if(reason=="model tilt")return "Model angle";
        if(reason=="model drift" || reason=="model contact")return "Model contact";
        if(reason=="shell drift")return "Shell contact";
        return char.ToUpperInvariant(reason[0])+reason.Substring(1);
    }
    // Show the largest actual vertex movement in a gesture. The cursor may be
    // on a different triangle by the time the button is released.
    void MeasureStroke(V[] prior,bool[] mask) {
        int changed=0,peak=-1,protectedCount=0;
        float max=0;
        var g=World.Ground;
        for(int i=0;i<prior.Length;i++) {
            float dy=g.Points[i].Y-prior[i].Y;
            if(mask!=null && mask[i]!=World.Mask[i]){protectedCount++;peak=i;}
            if(dy==0)continue;
            changed++;
            if(Math.Abs(dy)>Math.Abs(max)){max=dy;peak=i;}
        }
        feedbackVertex=peak;
        feedbackDelta=max;
        if(changed>0) {
            feedback="ΔY "+Signed(max)+"   ·   "+changed+(changed==1?" point":" points");
        } else if(protectedCount>0) {
            feedback=(World.Mask[peak]?"Protected ":"Released ")+protectedCount+(protectedCount==1?" point":" points");
        } else feedback="";
    }
    void TrackStroke() {
        MeasureStroke(World.PickingPoints,World.PickingMask);
        Text("Validation",string.Format("Painting   ·   {0} model vertices   /   {1} ground   /   {2} shell changed",
            World.Surface.Changes,World.Ground.Changes,World.Shell.Changes));
    }
    void CompleteStroke(bool changed,bool cancelled) {
        ClearFeedback();
        if(cancelled)return;
        if(changed) {
            var old=World.Undo.Peek();
            MeasureStroke(old.Points,old.Protected);
            completedStatus=feedback+"   ·   "+(landscape.Hint.Length>0?landscape.Hint:"Ctrl+Z undoes this stroke.");
            return;
        }
        feedbackWarning=true;
        if(landscape.Blocked)feedback="Surface disconnected";
        else if(Brush.Clip && World.ReachedLimit)feedback=LimitCaption()+"    ·    No movement";
        else if(Brush.Tool==Tool.Ramp && !landscape.SlopeEnd.HasValue && landscape.Last.Point.DistanceXZ(landscape.Start.Point)<2)
            feedback="Drag to a second height";
        else {
            var h=landscape.Last;
            var ids=World.BrushSurface.Footprint(h.Point,h.Point,h.Face,Brush.Radius);
            if(ids.Count==0)feedback="Increase radius or press V";
            else if(ids.All(i=>World.Border[i]))feedback="Protected boundary";
            else if(Brush.Clip && ids.All(i=>World.Border[i] || !World.Rules.Allowed(i)))feedback="Use Free sculpt here";
            else if(Brush.Tool==Tool.Release || landscape.Stroke.Tool==Tool.Release)feedback="Already unmasked";
            else if(ids.All(i=>World.Border[i] || World.Mask[i]))feedback="Masked   ·   7 + right to clear";
            else if(Brush.Tool==Tool.Target)feedback="At target or beyond reach";
            else feedback="No change   ·   Try a wider brush";
        }
        completedStatus=feedback+(landscape.Hint.Length==0?"":"   ·   "+landscape.Hint);
    }
    void DrawFeedback(V point) {
        if(feedback.Length==0)return;
        V p=View.Cam.Project(feedbackVertex>=0?World.Ground.Points[feedbackVertex]:point);
        if(p.Z<=0)return;
        Point pixel=ScreenPoint(p);
        if(pixel.X<0 || pixel.Y<0 || pixel.X>viewport.ActualWidth || pixel.Y>viewport.ActualHeight)return;
        var color=feedbackWarning?"#FFD0A0":feedbackDelta>0?"#FFB071":feedbackDelta<0?"#83D6FF":"#FCBADD";
        var caption=new TextBlock{Text=feedback,FontSize=12,FontWeight=FontWeights.SemiBold,Foreground=ColorOf(color)};
        var box=new Border{Child=caption,Padding=new Thickness(9,5,9,5),CornerRadius=new CornerRadius(5),Background=ColorOf("#EA101820")};
        box.Measure(new Size(double.PositiveInfinity,double.PositiveInfinity));
        double left=Math.Max(8,Math.Min(pixel.X+18,viewport.ActualWidth-box.DesiredSize.Width-8));
        double top=pixel.Y>100?pixel.Y-44:pixel.Y+22;
        Canvas.SetLeft(box,left);Canvas.SetTop(box,top);hud.Children.Add(box);
    }
    void DrawPatchSites() {
        var mesh=World.Ground;
        var p=View.Before?mesh.Original:mesh.Points;
        foreach(int id in World.Rules.Sites) {
            V pos=View.Cam.Project(p[id]);
            if(pos.Z<=0 || pos.X<0 || pos.X>=View.Cam.W || pos.Y<0 || pos.Y>=View.Cam.H)continue;
            if(View.Depth[(int)pos.Y*View.Cam.W+(int)pos.X]>pos.Z*1.035f)continue;
            Circle(ScreenPoint(pos),3.6,World.Mask[id]?"#FF7395":"#79F2C8","#123032");
        }
    }
}
}
