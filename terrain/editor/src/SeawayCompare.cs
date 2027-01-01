using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;

namespace Terrain {
sealed partial class SeawayPanel {
    Renderer second;
    Thumb divider;
    double fraction=.5;
    bool inspection;
    Tri inspected;
    internal Renderer Comparison {get{return second;}}
    void BindComparison(){
        divider=Find<Thumb>("Divider");
        divider.DragDelta+=(o,e)=>{
            if(host.ActualWidth>1)SetDivider(fraction+e.HorizontalChange/host.ActualWidth);
        };
        divider.MouseDoubleClick+=(o,e)=>{SetDivider(.5);e.Handled=true;};
    }
    internal void SetDivider(double value){
        fraction=Math.Min(.94,Math.Max(.06,value));
        Clip(host.ActualWidth,host.ActualHeight);
    }
    void Clip(double width,double height){
        bool active=On("Split");
        double edge=fraction*width;
        var left=Find<Image>("Before");
        divider.Visibility=left.Visibility=Find<Canvas>("LeftPins").Visibility=active?Visibility.Visible:Visibility.Collapsed;
        divider.Margin=new Thickness(Math.Max(0,edge-12),0,0,0);
        left.Clip=Find<Canvas>("LeftPins").Clip=active?new RectangleGeometry(new Rect(0,0,edge,height)):null;
        Find<Canvas>("Pins").Clip=active?new RectangleGeometry(new Rect(edge,0,width-edge,height)):null;
    }
    void Display(string key){
        if(key=="Original" && On(key))Check("Split",false);
        if(key=="Split" && On(key))Check("Original",false);
        if(key=="LightBase" && On(key)){Check("Slope",false);Check("Original",false);}
        if(key=="Slope" && On(key))Check("LightBase",false);
        if(On("Split"))Label("Status",On("LightBase")?
            "Drag to compare original colours on the left with fitted lighting on the right. Geometry stays fixed.":
            "Drag to compare the stock surface on the left with the edited surface on the right. L compares just the shading.");
        else Label("Status","Double-click the ground to check model and collision heights. Ctrl + wheel adjusts the grade.");
        host.Focus();Paint();
    }
    void DrawFrame(Renderer view,string imageName,string canvasName,int width,int height,bool original,bool baseLight){
        var c=view.Cam;
        c.Pitch=View.Cam.Pitch;c.Yaw=View.Cam.Yaw;c.Distance=View.Cam.Distance;
        V p=target(original);c.Pivot=p+offset;
        view.GradeMask=View.GradeMask;
        view.Before=original;view.BaseLight=baseLight;view.Grades=On("Slope");
        view.ShowGround=On("Mesh");view.Wire=On("Wire");view.Extra.Clear();
        if(On("Walls"))view.Extra.Add("w00");
        if(overlay!=0)view.Extra.Add(OverlayKey[overlay]);
        float budget=drag!=null || held!=null || flight.IsEnabled?(On("Split")?600:740):1540;
        float scale=Math.Min(1f,budget/width);
        view.Render(Room.World,(int)(width*scale),(int)(height*scale));
        Find<Image>(imageName).Source=view.Bitmap;
        var pins=Find<Canvas>(canvasName);pins.Children.Clear();
        var screen=c.Project(p);
        if(route!=null)Guide(view,pins,width,height,original);
        else if(marker && screen.Z>0){
            var dot=new System.Windows.Shapes.Ellipse{Width=16,Height=16,Stroke=Brushes.Gold,StrokeThickness=3,Fill=Brushes.DarkSlateGray};
            Canvas.SetLeft(dot,screen.X*width/c.W-8);Canvas.SetTop(dot,screen.Y*height/c.H-8);
            pins.Children.Add(dot);
        }
    }
    void Inspect(){
        var note=Find<TextBlock>("Contact");
        note.Visibility=inspection?Visibility.Visible:Visibility.Collapsed;
        if(!inspection)return;
        // Resolve the nearest upward skin at the selected floor point on
        // each side of the split. This measures geometry, not rendered pixels.
        Func<bool,string> gap=before=>{
            V p=target(before);
            var m=Room.Model;var xyz=before?m.Original:m.Points;
            float nearest=float.MaxValue;
            foreach(var t in m.Faces){
                if(!SeawayRoom.Receiver(Room.Number,t.Part))continue;
                V weight;
                if(!t.Project(xyz,p,out weight))continue;
                float d=t.Y(xyz,weight)-p.Y;
                if(Math.Abs(d)<Math.Abs(nearest))nearest=d;
            }
            return Math.Abs(nearest)>250?"n/a":nearest.ToString("+0.0;-0.0;0");
        };
        V here=target(false);
        var shell=Room.World.Shell;
        V blend;
        int face=shell.Support(target(true),25000,out blend);
        Func<bool,string> clearance=before=>face<0?"n/a":
            (shell.Faces[face].Y(before?shell.Original:shell.Points,blend)-target(before).Y).ToString("+0.0;-0.0;0");
        Func<V[],double> slope=xyz=>{
            V n=inspected.Cross(xyz);
            return Math.Atan2(Math.Sqrt(n.X*n.X+n.Z*n.Z),n.Y)*180/Math.PI;
        };
        Label("Contact",String.Format("X {0:0}    Z {1:0}     ·     Slope    {2:0.0}°  →  {3:0.0}°\n"+
            "Skin minus floor    {4}  →  {5}     ·     Shell minus floor    {6}  →  {7}",
            here.X,here.Z,slope(Room.Floor.Original),slope(Room.Floor.Points),
            gap(true),gap(false),clearance(true),clearance(false)));
    }
}
}
