using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace Terrain {
sealed partial class Editor {
    Renderer stock;
    bool movingDivider,resumeNavigation;
    double divider=.5;
    bool Comparing {get{return stock!=null;}}
    bool AtDivider(Point p){return Comparing && Math.Abs(p.X-viewport.ActualWidth*divider)<=20;}
    void HideComparison() {
        Toggle("Compare").IsChecked=false;
        UI<Grid>("CompareLayer").Visibility=Visibility.Collapsed;
        UI<Image>("StockFrame").Source=null;
        movingDivider=false;
        View.HideSelection=false;
        stock=null;
    }
    void SetComparison(bool enable) {
        if(enable && (World==null || !World.Writable || World.Ground.Changes==0 || painting)) {
            Toggle("Compare").IsChecked=false;
            Text("Status","Edit the terrain first, then press X to compare.");
            return;
        }
        if(enable) {
            ShowEdited();
            resumeNavigation=Navigating;
            stock=new Renderer{Before=true,HideSelection=true};
            Toggle("Compare").IsChecked=true;
            UI<Grid>("CompareLayer").Visibility=Visibility.Visible;
            Navigate(true);
            Text("CameraHint","Drag the divider     Orbit or pan both views     X  Exit");
            Text("Status","Original on the left. Drag the line or orbit the camera. G toggles slopes, H toggles height colors.");
        } else {
            HideComparison();Navigate(resumeNavigation);
        }
        Render();
    }
    V[] lastChanges;
    FloorMetrics.Spot locatedChange;
    int changeIndex;
    void FindChange() {
        if(World.Rules.Reference || World.Ground.Changes==0){Locate();return;}
        var g=World.Ground;
        if(lastChanges==null || !lastChanges.SequenceEqual(g.Points)) {
            lastChanges=g.Points.ToArray();changeIndex=0;
        }
        var spots=FloorMetrics.Spots(World);
        if(spots.Length==0){Locate();return;}
        changeIndex%=spots.Length;
        var spot=spots[changeIndex++];
        locatedChange=spot;
        View.Selected=spot.Face;View.Vertex=spot.Vertex;hover=-1;
        var camera=View.Cam;
        float pitch=camera.Pitch>=1.569f?(float)(Math.PI/2):1.03f,yaw=camera.Yaw,distance=2580;
        bool visible=ChangeCamera.Fit(World,spot,ref pitch,ref yaw,ref distance);
        if(!visible) {
            Toggle("GradeMap").IsChecked=true;Toggle("Cutaway").IsChecked=true;
            LayerState();
        }
        camera.Pivot=spot.Center;camera.Pitch=pitch;camera.Yaw=yaw;camera.Distance=distance;
        Render();
        Text("Status",string.Format("Change {0} / {1}    ·    Face {2}    ·    Slope {3:0.0}° → {4:0.0}°    ·    {5}    ·    N next",
            changeIndex,spots.Length,spot.Face,spot.Before,spot.After,
            visible?"X compares":"Tight clearance, slope cutaway on"));
    }
    void RenderComparison() {
        stock.Cam=View.Cam;
        stock.Before=true;
        stock.Visual=View.Visual;stock.Textured=View.Textured;
        stock.Contours=View.Contours;stock.Grades=View.Grades;stock.Cutaway=View.Cutaway;
        stock.Wire=View.Wire;stock.ShowGround=View.ShowGround;stock.Normals=View.Normals;
        stock.Selected=View.Selected;stock.Vertex=View.Vertex;
        stock.Extra.Clear();stock.Extra.UnionWith(View.Extra);
        stock.Render(World,View.Cam.W,View.Cam.H);
        UI<Image>("StockFrame").Source=stock.Bitmap;
        MoveDivider(viewport.ActualWidth*divider);
    }
    // Dragging changes a WPF clip only. Both views retain their camera
    // and rendered pixels until an actual view setting changes.
    void MoveDivider(double x) {
        double w=viewport.ActualWidth,h=viewport.ActualHeight;
        if(w<2 || h<2)return;
        double margin=Math.Min(84,w*.4);
        x=Math.Max(margin,Math.Min(w-margin,x));
        divider=x/w;
        UI<Image>("StockFrame").Clip=new RectangleGeometry(new Rect(0,0,x,h));
        var line=UI<Border>("WipeLine");
        line.Height=h;Canvas.SetLeft(line,x-1);
        var handle=UI<Border>("WipeHandle");
        Canvas.SetLeft(handle,x-19);Canvas.SetTop(handle,h*.5-16);
        var left=UI<Border>("WipeLeft");var right=UI<Border>("WipeRight");
        Canvas.SetLeft(left,x-75);Canvas.SetLeft(right,x+8);
        Canvas.SetTop(left,Math.Max(25,h*.5-53));Canvas.SetTop(right,Math.Max(25,h*.5-53));
    }
}
}
