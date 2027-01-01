using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;

namespace Terrain {
sealed partial class Editor {
    int hover=-1,near;
    V point;
    Point last;
    MouseButton? drag;
    bool orbit,pan,look,redraw;
    bool Navigating {get{return On("Navigate");}}
    void Navigate(bool enable) {
        if(painting)return;
        bool closing=!enable && Comparing;
        if(closing)HideComparison();
        Toggle("Navigate").IsChecked=enable;
        Toggle("Navigate").Content=enable?"Exit navigation":"Navigate   Space";
        Text("CameraHint",enable?"Left  Orbit     Right  Look     Middle  Pan     Wheel  Zoom     WASD + QE  Fly":
            "Alt + left  Orbit     Middle  Pan     Wheel  Zoom     WASD  Fly");
        UI<TextBlock>("CameraHint").ToolTip=enable?
            "Left drag to orbit. Right drag to look around. Wheel zooms. Move with WASD. Q descends and E ascends. Space exits.":
            "Alt + drag to orbit, Shift + right drag to look around. Space switches to camera mode.";
        viewport.Cursor=enable?Cursors.Hand:Cursors.Cross;
        if(World!=null) {
            Text("Status",enable?"Navigation only. Left drag orbits, right drag looks around. Space exits.":
                World.Writable?"Brush active. Hold Alt to orbit or press Space to navigate.":"View only. Choose an Edit or Floor area to sculpt.");
            if(ready)viewport.Focus();
            if(closing)Render();else Hud();
        }
    }
    void ShowEdited() {
        if(View.Before){Toggle("Before").IsChecked=false;LayerState();}
    }
    readonly System.Diagnostics.Stopwatch clock=new System.Diagnostics.Stopwatch();
    readonly System.Windows.Threading.DispatcherTimer paintTimer=
        new System.Windows.Threading.DispatcherTimer(System.Windows.Threading.DispatcherPriority.Input);

    void BindInput() {
        viewport.PreviewMouseDown+=(o,e)=>{
            if(World==null || drag!=null)return;
            viewport.Focus();
            if(!viewport.CaptureMouse())return;
            try {PointerDown(e.GetPosition(viewport),e.ChangedButton,Keyboard.Modifiers);}
            catch {EndDrag(true);throw;}
            e.Handled=true;
        };
        viewport.MouseMove+=(o,e)=>{
            if(World!=null)PointerMove(e.GetPosition(viewport));
        };
        viewport.PreviewMouseUp+=(o,e)=>{
            if(drag!=e.ChangedButton)return;
            Point p=e.GetPosition(viewport);
            if((painting || movingDivider) && p!=last)PointerMove(p);
            else if(painting && landscape.Flow && hover>=0)TickBrush(Elapsed());
            EndDrag(false);e.Handled=true;
        };
        viewport.LostMouseCapture+=delegate{InterruptDrag();};
        Window.Deactivated+=delegate{InterruptDrag();};
        viewport.MouseLeave+=delegate{hover=-1;if(painting)clock.Restart();Hud();};
        viewport.MouseWheel+=(o,e)=>{
            if(World==null || painting)return;
            last=e.GetPosition(viewport);Pick(last);
            Wheel(e.Delta,Keyboard.Modifiers);e.Handled=true;
        };
        Window.PreviewKeyDown+=(o,e)=>{
            if(busy)return;
            if(SteppePanelOpen) {
                if(e.Key==Key.Escape){HideSteppe();e.Handled=true;}
                return;
            }
            if(ExportPanelOpen) {
                if(e.Key==Key.Escape){HideExport();e.Handled=true;}
                return;
            }
            if(SourcePanelOpen) {
                if(e.Key==Key.Escape){HideSources();e.Handled=true;}
                return;
            }
            if(drag!=null) {
                if(e.Key==Key.Escape)EndDrag(true);
                e.Handled=true;return;
            }
            if(Keyboard.FocusedElement is TextBox && !(Keyboard.Modifiers.HasFlag(ModifierKeys.Control) &&
                    (e.Key==Key.S || e.Key==Key.O)))return;
            if(e.IsRepeat && e.Key!=Key.OemOpenBrackets && e.Key!=Key.OemCloseBrackets)return;
            if(Keyboard.Modifiers.HasFlag(ModifierKeys.Control)) {
                if(e.Key==Key.S)Run(()=>Save(false));
                else if(e.Key==Key.O)Run(()=>OpenProject(null));
                else if(e.Key==Key.Z)History(Keyboard.Modifiers.HasFlag(ModifierKeys.Shift));
                else if(e.Key==Key.Y)History(true);
                else return;
            } else if(e.Key==Key.Space && World!=null)Navigate(!Navigating);
            else if(e.Key==Key.X && World!=null)SetComparison(!Comparing);
            else if(e.Key==Key.N && World!=null && World.Writable)FindChange();
            else if(e.Key==Key.H && World!=null){Toggle("GradeMap").IsChecked=false;Toggle("Changes").IsChecked=!View.Changes;LayerState();Render();}
            else if(e.Key==Key.G && World!=null && World.Ground!=null){Toggle("GradeMap").IsChecked=!View.Grades;LayerState();Render();}
            else if(e.Key==Key.I && World!=null && World.Writable && !World.Rules.Reference) {
                Toggle("Cutaway").IsChecked=!(View.Grades && View.Cutaway);Toggle("GradeMap").IsChecked=true;
                LayerState();Render();
            }
            else if(e.Key==Key.B && World!=null){Toggle("Before").IsChecked=!View.Before;LayerState();Render();}
            else if(e.Key==Key.C){Toggle("Contours").IsChecked=!View.Contours;LayerState();Render();}
            else if(e.Key==Key.V){Toggle("Snap").IsChecked=!On("Snap");SnapChanged();}
            else if(e.Key==Key.Home)Overview();
            else if(e.Key==Key.F){if(Keyboard.Modifiers.HasFlag(ModifierKeys.Shift))FrameEdits();else Focus();}
            else if(e.Key==Key.T)Top();
            else if(e.Key==Key.Escape){if(Navigating)Navigate(false);else if(View.Before){ShowEdited();Render();}else ClearSample();}
            else if(e.Key==Key.OemOpenBrackets || e.Key==Key.OemCloseBrackets)
                Wheel(e.Key==Key.OemOpenBrackets?-120:120,ModifierKeys.Control);
            else if(e.Key>=Key.D1 && e.Key<=Key.D8 && World!=null && World.Writable) {
                var modes=new[]{Tool.Raise,Tool.Target,Tool.Smooth,Tool.Ramp,Tool.Step,Tool.Soften,Tool.Protect,Tool.Select};
                SetTool((int)modes[e.Key-Key.D1]);viewport.Focus();
            } else return;
            e.Handled=true;
        };
        paintTimer.Interval=TimeSpan.FromMilliseconds(16);
        paintTimer.Tick+=delegate{
            if(!painting)return;
            if(landscape.Flow && hover>=0)TickBrush(Elapsed());
            if(redraw){redraw=false;Render();}
        };
        fly.Interval=TimeSpan.FromMilliseconds(22);
        fly.Tick+=delegate{
            if(!Window.IsActive || !viewport.IsKeyboardFocused || Keyboard.Modifiers.HasFlag(ModifierKeys.Control) || painting || busy || SourcePanelOpen || ExportPanelOpen || SteppePanelOpen)return;
            var cam=View.Cam;
            var d=cam.Forward*(KeyValue(Key.W)-KeyValue(Key.S))+cam.Right*(KeyValue(Key.D)-KeyValue(Key.A))+
                new V(0,KeyValue(Key.E)-KeyValue(Key.Q),0);
            if(d.Dot(d)>0) {
                cam.Pivot+=d.Unit*(Math.Max(4,cam.Distance*0.009f)*(Keyboard.Modifiers.HasFlag(ModifierKeys.Shift)?4:1));
                hover=-1;Render();
            }
        };
        fly.Start();
    }
    // Lost capture can precede MouseUp when switching windows. Keep work that
    // has already been displayed. Explicit Esc remains a true cancellation.
    internal void InterruptDrag() {
        if(drag==null)return;
        bool active=painting;
        EndDrag(false);
        if(active && !feedbackWarning)Text("Status","Pointer released. Kept the stroke so far. Ctrl+Z undoes it.");
    }
    float Elapsed() {
        float elapsed=(float)clock.Elapsed.TotalSeconds;
        clock.Restart();
        return elapsed;
    }
    internal void Wheel(int delta,ModifierKeys modifiers) {
        float steps=delta/120f;
        if(modifiers.HasFlag(ModifierKeys.Control))
            ChangeSetting(0,(float)Math.Round(Brush.Radius*Math.Pow(1.12,steps)));
        else if(modifiers.HasFlag(ModifierKeys.Shift))
            ChangeSetting(1,(float)Math.Round(Brush.Strength*100+5*steps));
        else {
            var cam=View.Cam;
            float old=cam.Distance;
            cam.Distance=Math.Max(90,Math.Min(120000,old*(float)Math.Pow(0.84,steps)));
            if(hover>=0)cam.Pivot=point+(cam.Pivot-point)*(cam.Distance/old);
            Render();
        }
    }
    internal void PointerDown(Point p,MouseButton button,ModifierKeys modifiers) {
        if(World==null || drag!=null || busy || SourcePanelOpen || ExportPanelOpen || SteppePanelOpen)return;
        last=p;drag=button;
        if(button==MouseButton.Left && AtDivider(p)) {
            movingDivider=true;viewport.Cursor=Cursors.SizeWE;return;
        }
        bool right=button==MouseButton.Right;
        pan=button==MouseButton.Middle;
        look=right && (Navigating || modifiers.HasFlag(ModifierKeys.Shift));
        orbit=!pan && (look || Navigating || modifiers.HasFlag(ModifierKeys.Alt) ||
            (right && (!World.Writable || View.Before || Brush.Tool==Tool.Select)));
        if(pan || orbit) {
            viewport.Cursor=pan?Cursors.ScrollAll:Cursors.Hand;hover=-1;Hud();return;
        }
        if(button!=MouseButton.Left && !right)return;
        ClearFeedback();
        Pick(p);
        if(hover<0){Text("Status","No ground under the pointer. Press T for a top view or Home for the whole area.");Hud();return;}
        View.Selected=hover;View.Vertex=near;
        if(World.Writable && !View.Before && Brush.Tool!=Tool.Select) {
            bool active=landscape.Begin(World,Brush,new GroundHit(hover,point),right);
            if(landscape.Hint.Length>0)Text("Status",landscape.Hint);
            if(active) {
                clock.Restart();paintTimer.Start();
                Text("Status","Painting   ·   Release to apply the stroke   /   Esc to cancel");
                TrackStroke();
            }
            if(Brush.Tool==Tool.Target || Brush.Tool==Tool.Ramp)UpdateTools();
        } else if(View.Before)Text("Status","Original is read-only. Press B to return to the edited terrain.");
        else if(!World.Writable)Text("Status","View only. Choose an Edit or Floor area to sculpt.");
        Render();
    }
    internal void PointerMove(Point cur) {
        Vector d=cur-last;last=cur;
        if(movingDivider){MoveDivider(cur.X);return;}
        if(Comparing && drag==null)viewport.Cursor=AtDivider(cur)?Cursors.SizeWE:Cursors.Hand;
        var cam=View.Cam;
        if(orbit) {
            cam.Orbit((float)d.X*0.006f,-(float)d.Y*0.006f,look);hover=-1;Render();
        } else if(pan) {
            cam.Pivot+=(cam.Up*(float)d.Y-cam.Right*(float)d.X)*(cam.Distance*cam.H/(cam.Focal*(float)viewport.ActualHeight));hover=-1;Render();
        } else {
            bool wasOver=hover>=0;
            Pick(cur);
            if(painting) {
                float elapsed=Elapsed();
                if(hover>=0)TickBrush(wasOver?elapsed:0);
                else Hud();
            } else Hud();
        }
    }
    internal void TickBrush(float elapsed) {
        if(!painting || hover<0)return;
        if(landscape.Advance(new GroundHit(hover,point),elapsed))redraw=true;
        if(landscape.Blocked)Text("Status",landscape.Hint);
        else if(Brush.Clip && World.ReachedLimit)Text("Status","Patch assist   ·   "+World.LimitReason+
            "   ·   "+World.MotionRatio.ToString("0%")+" of requested motion applied. Esc cancels this stroke.");
    }
    internal void EndDrag(bool cancel) {
        drag=null;pan=orbit=look=redraw=movingDivider=false;paintTimer.Stop();clock.Reset();
        viewport.Cursor=Navigating?Cursors.Hand:Cursors.Cross;
        if(viewport.IsMouseCaptured)viewport.ReleaseMouseCapture();
        if(!painting)return;
        bool changed=landscape.End(cancel);
        CompleteStroke(changed,cancel);
        Pick(last);
        string status=cancel?"Stroke cancelled.":completedStatus;
        Refresh(status);
    }
    static float KeyValue(Key k){return Keyboard.IsKeyDown(k)?1:0;}
    void SnapChanged() {
        if(World==null || World.Ground==null)return;
        if(hover>=0)Pick(last);
        Text("Status",On("Snap")?"Vertex snapping on. The brush center and samples follow the nearest vertex of the picked face.":
            "Vertex snapping off. Use any point on the ground surface.");
        Hud();
    }
    void Pick(Point p) {
        if(World.Ground==null || viewport.ActualWidth<1 || viewport.ActualHeight<1 || p.X<0 || p.Y<0 ||
            p.X>=viewport.ActualWidth || p.Y>=viewport.ActualHeight){hover=-1;return;}
        hover=View.Pick(World.Ground,(float)(p.X*View.Cam.W/viewport.ActualWidth),(float)(p.Y*View.Cam.H/viewport.ActualHeight),
            out point,out near,painting?World.PickingPoints:null);
        if(hover>=0 && On("Snap"))point=View.Before?World.Ground.Original[near]:World.PickingPoints[near];
    }
    void LayerState() {
        View.Before=On("Before");View.Visual=On("Visual");View.Textured=On("Textured");
        if(View.Before && Comparing){HideComparison();Navigate(resumeNavigation);}
        View.Wire=On("Wire");View.Normals=On("Normals");View.ShowGround=On("Ground");
        View.Contours=On("Contours");View.Changes=On("Changes");
        View.Grades=On("GradeMap");
        View.Cutaway=On("Cutaway");
        View.Extra.Clear();
        for(int j=1;j<layers.Length;j++)if(On(layers[j]))View.Extra.Add(keys[j]);
    }
    V framedCenter;
    float framedDistance=-1;
    void Top() {
        if(World==null)return;
        bool fitted=World.Writable && !World.Rules.Reference && World.Ground.Changes>0 &&
            framedCenter.Equals(View.Cam.Pivot) && framedDistance==View.Cam.Distance;
        if(fitted){FrameEdits(true);return;}
        View.Cam.Pitch=(float)(Math.PI*0.5);View.Cam.Yaw=0;hover=-1;Render();
    }
    void Overview() {
        if(World==null || World.Ground==null && World.Surface==null)return;
        Mesh m=World.Ground!=null?(Mesh)World.Ground:World.Surface;
        FramePoints(View.Before?m.Original:m.Points,1.48f,0,400);
    }
    // Frame the supplied points using both viewport dimensions and their
    // depth along the final view ray. Tall edits can otherwise be cropped.
    void FramePoints(V[] points,float pitch,float yaw,float minimum,V? center=null) {
        var cam=View.Cam;
        V lo=points[0],hi=lo;
        foreach(V v in points){lo=V.Min(lo,v);hi=V.Max(hi,v);}
        cam.Pivot=center??(lo+hi)*0.5f;cam.Pitch=pitch;cam.Yaw=yaw;
        cam.Set(Math.Max(1,cam.W),Math.Max(1,cam.H));
        float aspect=viewport.ActualWidth>1?(float)(viewport.ActualHeight/viewport.ActualWidth):1;
        float distance=minimum;
        foreach(V v in points) {
            V relative=v-cam.Pivot;
            float extent=Math.Max(Math.Abs(relative.Dot(cam.Right))*aspect,Math.Abs(relative.Dot(cam.Up)));
            distance=Math.Max(distance,2.45f*extent+30-relative.Dot(cam.Forward));
        }
        cam.Distance=distance;hover=-1;Render();
    }
    void FrameEdits(bool top=false) {
        if(World==null || !World.Writable)return;
        var g=World.Ground;
        var ids=Enumerable.Range(0,g.Points.Length).Where(i=>g.Points[i].Y!=g.Original[i].Y)
            .OrderByDescending(i=>Math.Abs(g.Points[i].Y-g.Original[i].Y)).ToArray();
        if(ids.Length==0){Locate();return;}
        View.Vertex=ids[0];
        View.Selected=Array.FindIndex(g.Faces,t=>t.A==ids[0] || t.B==ids[0] || t.C==ids[0]);
        if(!World.Rules.Reference && ids.Length>1) {
            ids=g.Faces.Where(t=>t.Changed(g.Original,g.Points)).SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct().ToArray();
            top|=View.Cam.Pitch>=1.569f;
        }
        FramePoints(ids.Select(i=>View.Before?g.Original[i]:g.Points[i]).ToArray(),top?(float)(Math.PI*0.5):0.86f,top?0:3.63f,1050);
        framedCenter=View.Cam.Pivot;framedDistance=View.Cam.Distance;
    }
    void Locate() {
        if(World==null || !World.Writable)return;
        View.Selected=World.AnchorFace;View.Vertex=World.Site;
        View.Cam.Pitch=0.72f;View.Cam.Yaw=3.63f;
        View.Cam.Pivot=View.Before?World.Center:World.Ground.Points[World.Site];View.Cam.Distance=1230;hover=-1;Render();
    }
    void Focus() {
        if(World==null || World.Ground==null || View.Vertex<0){Overview();return;}
        View.Cam.Pivot=(View.Before?World.Ground.Original:World.Ground.Points)[View.Vertex];View.Cam.Distance=Math.Max(500,Brush.Radius*4);hover=-1;Render();
    }
    public void Render() {
        double w=viewport.ActualWidth,h=viewport.ActualHeight;
        if(w<2 || h<2)return;
        double scale=Math.Min(1,Math.Min(1700/w,1100/h));
        View.HideSelection=Comparing;
        View.Render(World,(int)(w*scale),(int)(h*scale));
        UI<Image>("Frame").Source=View.Bitmap;
        if(Comparing)RenderComparison();
        // Undo, depth and layer switches can move the hit even when the
        // pointer has stayed still. Keep the brush and the readout together.
        if(!painting && !Navigating && hover>=0 && World!=null)Pick(last);
        string viewName=View.Cam.Pitch>=1.569f?"Top":"Perspective";
        string mode=View.Visual && World!=null && World.Surface!=null?(View.Textured?"Textured":"Solid"):"Collision";
        if(painting)TrackStroke();
        UI<Border>("ChangeLegend").Visibility=View.Changes && !View.Grades && !View.Before && World!=null &&
            World.Writable && World.Ground.Changes>0?Visibility.Visible:Visibility.Collapsed;
        UI<Border>("GradeLegend").Visibility=View.Grades?Visibility.Visible:Visibility.Collapsed;
        if(View.Grades) {
            mode=View.FrontFloors?"Slope cutaway    /    I for depth":"Ground slope";
            Text("GradeShare",View.GradeArea<=0?"Ground slope   ·   G to exit":Comparing?
                string.Format("≤10°   {0:P1} → {1:P1}",stock.LowArea/stock.GradeArea,View.LowArea/View.GradeArea):
                string.Format("≤10°   {0:P1} of checked ground",View.LowArea/View.GradeArea));
        }
        if(View.BaseLight && View.Visual && View.Textured && !View.Grades)mode+="    /    Base lighting";
        Text("ViewMode",(View.Before?"ORIGINAL    /    B to edit":viewName+"    /    "+mode)+
            (View.Contours?"    /    "+View.ContourSpacing+" Y":""));
        if(World!=null && World.Ground!=null && View.Vertex>=0) {
            V a=World.Ground.Original[View.Vertex],b=World.Ground.Points[View.Vertex];
            string description=string.Format("Face {0}   /   Vertex {1}\nY  {2:0.00}  →  {3:0.00}   Δ {4:+0.00;-0.00;0}",View.Selected,View.Vertex,a.Y,b.Y,b.Y-a.Y);
            if(View.Selected>=0) {
                var t=World.Ground.Faces[View.Selected];
                var first=Gradient.Of(t,World.Ground.Original);var next=Gradient.Of(t,World.Ground.Points);
                if(first.Area>0)description+=string.Format("\nSlope  {0:0.0}° → {1:0.0}°",FloorMetrics.Angle(first),FloorMetrics.Angle(next));
            }
            Text("Selected",description);
        } else Text("Selected","Click a ground face");
        Hud();
    }
    void DrawRing(V center,float radius,bool limit) {
        Ring(center,radius,limit?"#8DFBE2":"#FFFFFF",limit,false);
    }
    void AnchorLabel() {
        V site=View.Before?World.Center:World.Ground.Points[World.Site];
        V p=View.Cam.Project(site);
        if(p.Z<=0)return;
        double x=p.X*viewport.ActualWidth/View.Cam.W,y=p.Y*viewport.ActualHeight/View.Cam.H;
        if(x<0 || x>viewport.ActualWidth || y<0 || y>viewport.ActualHeight)return;
        var ink=ColorOf("#141F27");var mint=ColorOf("#93FFDC");
        var text=new TextBlock{Text=World.Site+"    ΔY  "+(site.Y-World.Center.Y).ToString("+0.0;-0.0;0.0"),Foreground=mint,FontSize=12,FontWeight=FontWeights.SemiBold};
        var label=new Border{Background=ink,CornerRadius=new CornerRadius(4),Padding=new Thickness(9,4,9,4),Child=text};
        hud.Children.Add(new Line{X1=x,Y1=y,X2=x+27,Y2=y-34,Stroke=ink,StrokeThickness=3});
        hud.Children.Add(new Line{X1=x,Y1=y,X2=x+27,Y2=y-34,Stroke=mint,StrokeThickness=1.2});
        var dot=new Ellipse{Width=11,Height=11,Fill=mint,Stroke=ink,StrokeThickness=2};
        Canvas.SetLeft(dot,x-5.5);Canvas.SetTop(dot,y-5.5);hud.Children.Add(dot);
        Canvas.SetLeft(label,x+24);Canvas.SetTop(label,y-55);hud.Children.Add(label);
    }
    void Hud() {
        if(hud==null || World==null || View.Bitmap==null)return;
        hud.Children.Clear();
        if(Navigating) {
            var cam=View.Cam;
            double yaw=(360+cam.Yaw*180/Math.PI%360)%360;
            if(!Comparing)BrushBadge("Navigation",World.Writable?"Space to exit":"View only","#A2E6FF");
            Text("Coordinates",string.Format("Yaw {0:0}°   Pitch {1:0}°   Range {2:0}",yaw,cam.Pitch*180/Math.PI,cam.Distance));
            return;
        }
        if(World.Writable && On("Ring")) {
            if(World.Rules.Reference)DrawRing(World.Center,Scene.Limit,true);
            DrawPatchSites();
            if(!painting && (hover<0 || point.DistanceXZ(World.Center)>Brush.Radius))AnchorLabel();
        }
        if(World.Writable && hover<0 && !View.Before && Brush.Tool==Tool.Ramp && landscape.SlopeEnd.HasValue)
            Pin(landscape.SlopeEnd.Value.Point,"End");
        if(hover>=0) {
            V live=point;
            if(painting) {
                V weights;
                Tri face=World.Ground.Faces[hover];
                if(face.Project(World.PickingPoints,point,out weights))live.Y=face.Y(World.Ground.Points,weights);
            }
            Text("Coordinates",string.Format("X {0:0.0}    Y {1:0.0}    Z {2:0.0}   /   {3}",live.X,live.Y,live.Z,On("Snap")?"v"+near:"f"+hover));
            if(World.Writable && !View.Before && Brush.Tool!=Tool.Select){DrawBrush(live);DrawFeedback(live);}
        } else if(locatedChange!=null && View.Selected==locatedChange.Face && View.Cam.Pivot.Equals(locatedChange.Center) &&
                  locatedChange.Face<World.Ground.Faces.Length &&
                  World.Ground.Faces[locatedChange.Face].Changed(World.Ground.Original,World.Ground.Points)) {
            var g=World.Ground;
            var t=g.Faces[locatedChange.Face];
            var points=View.Before?g.Original:g.Points;
            var v=(points[t.A]+points[t.B]+points[t.C])*(1f/3);
            Text("Coordinates",string.Format("Face {0}    /    X {1:0.0}   Y {2:0.0}   Z {3:0.0}",locatedChange.Face,v.X,v.Y,v.Z));
        } else Text("Coordinates",World.Writable?
            string.Format("Site {0}    /    X {1:0.0}   Y {2:0.0}   Z {3:0.0}",World.Site,World.Center.X,
                View.Before?World.Center.Y:World.Ground.Points[World.Site].Y,World.Center.Z):
            "Y up    /    game units");
    }
}
}
