using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;
using System.Windows.Threading;

namespace Terrain {
sealed partial class FieldPanel {
    public readonly Renderer Edited=new Renderer(),OriginalView=new Renderer{Before=true};
    readonly HashSet<Key> keys=new HashSet<Key>();
    readonly DispatcherTimer fly=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(21)};
    Grid fieldHost;
    Point last;
    bool rotating,panning,splitting,queued;
    double fraction=.5;
    int index;
    readonly Camera camera=new Camera();
    static SolidColorBrush ColorOf(int rgb) {
        var b=new SolidColorBrush(Color.FromRgb((byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb));b.Freeze();return b;
    }
    void BindView(){
        Edited.Cam=OriginalView.Cam=camera;
        fieldHost=Get<Grid>("CanvasHost");
        fieldHost.SizeChanged+=delegate{QueuePaint();};
        fieldHost.MouseWheel+=(s,e)=>{
            if(Busy || Layout==null)return;
            camera.Distance=Math.Max(70,Math.Min(40000,camera.Distance*(float)Math.Pow(.845,e.Delta/120.0)));
            QueuePaint();e.Handled=true;
        };
        fieldHost.MouseDown+=Down;
        fieldHost.MouseMove+=Move;
        fieldHost.MouseUp+=(s,e)=>{rotating=panning=splitting=false;fieldHost.ReleaseMouseCapture();};
        fieldHost.LostMouseCapture+=delegate{rotating=panning=splitting=false;};
        fieldHost.LostKeyboardFocus+=delegate{keys.Clear();fly.Stop();};
        Window.PreviewKeyDown+=KeyDown;
        Window.PreviewKeyUp+=(s,e)=>{keys.Remove(e.Key);if(keys.Count==0)fly.Stop();};
        fly.Tick+=delegate{
            if(Busy || Layout==null || keys.Count==0){fly.Stop();return;}
            V v=new V(0,1,0)*(KeyAxis(Key.E,Key.Q))+camera.Right*KeyAxis(Key.D,Key.A)+camera.Forward*KeyAxis(Key.W,Key.S);
            camera.Pivot+=v.Unit*(Math.Max(2,camera.Distance*.009f)*(Keyboard.Modifiers==ModifierKeys.Shift?3:1));
            QueuePaint();
        };
        Bind("Reset",()=>Frame(false));Bind("Top",()=>Frame(true));
        Bind("Original",()=>{Tick("Split",false);Paint();});
        Bind("Split",()=>{Tick("Original",false);Paint();});
        foreach(string name in new[]{"Wire","Slope","Floor","Cutaway","Local","Pins","Trace","Camera","Walls","Shell","Tint","RampLayer"})Bind(name,Paint);
        foreach(string name in new[]{"WestUp","EastUp"})Bind(name,()=>{
            if(Busy || Layout==null || !Choice.RaisedBridge)return;
            Tick("Original",false);Tick("Local",true);
            fixedFace=face=-1;Selection(false);Paint();
        });
        Bind("Hotspot",()=>{
            if(Layout==null)return;
            if(Layout.Level!=null){LookAtDesign();return;}
            if(Stats.Focus<0)return;
            ResetSite();originalY=0;fixedFace=-1;
            var mesh=Layout.World.Ground;
            if(index==0)face=Stats.Focus;
            else{
                var list=Enumerable.Range(0,mesh.Faces.Length).Select(i=>new {n=i,t=mesh.Faces[i]})
                    .Where(t=>t.t.Changed(mesh.Original,mesh.Points) &&
                        mesh.Bytes[FieldLayout.Attribute(mesh,t.n)+9]!=32 &&
                        Gradient.Of(t.t,mesh.Points).Area>4000)
                    .OrderByDescending(t=>FloorMetrics.Angle(Gradient.Of(t.t,mesh.Original))-FloorMetrics.Angle(Gradient.Of(t.t,mesh.Points)))
                    .Take(45).ToList();
                face=list.Count>0?list[(index-1)%list.Count].n:Stats.Focus;
            }
            index++;Selection(true);Look(FieldPreview.FacePoint(mesh,face),2800,.70f);
        });
    }
    int KeyAxis(Key a,Key b){return (keys.Contains(a)?1:0)-(keys.Contains(b)?1:0);}
    void KeyDown(object sender,KeyEventArgs e) {
        if(Busy){e.Handled=true;return;}
        if(Keyboard.FocusedElement is TextBox || Keyboard.FocusedElement is ComboBox ||
            Keyboard.FocusedElement is ComboBoxItem)return;
        if(Keyboard.Modifiers==ModifierKeys.Control){
            if(e.Key==Key.Z)History(false);else if(e.Key==Key.Y)History(true);else if(e.Key==Key.S)Save();else return;
            e.Handled=true;return;
        }
        if(Layout==null)return;
        if(new[]{Key.A,Key.S,Key.D,Key.W,Key.Q,Key.E}.Contains(e.Key)){
            fieldHost.Focus();keys.Add(e.Key);fly.Start();e.Handled=true;return;
        }
        if(e.IsRepeat)return;
        switch(e.Key) {
          case Key.B:Tick("Original",!On("Original"));Tick("Split",false);break;
          case Key.X:Tick("Split",!On("Split"));Tick("Original",false);break;
          case Key.G:Tick("Slope",!On("Slope"));break;
          case Key.H:Tick("Tint",!On("Tint"));Tick("Slope",false);break;
          case Key.R:
              if(Choice.Trail && Layout.Number!=9)Tick("RampLayer",!On("RampLayer"));
              break;
          case Key.T:Frame(true);break;
          case Key.Home:Frame(false);break;
          case Key.F:FocusSelection();break;
          case Key.Escape:ResetSite();face=fixedFace=-1;Selection(false);break;
          default:return;
        }
        Paint();e.Handled=true;
    }
    void Down(object sender,MouseButtonEventArgs e){
        if(Busy || Layout==null)return;
        last=e.GetPosition(fieldHost);fieldHost.Focus();e.Handled=true;
        if(e.ChangedButton==MouseButton.Left && On("Split") && Math.Abs(last.X-fieldHost.ActualWidth*fraction)<16)splitting=true;
        else if(e.ChangedButton==MouseButton.Right && Keyboard.Modifiers!=ModifierKeys.Shift)rotating=true;
        else if(e.ChangedButton==MouseButton.Middle || e.ChangedButton==MouseButton.Right)panning=true;
        else if(e.ChangedButton==MouseButton.Left){
            bool before=On("Original") || (On("Split") && last.X<fieldHost.ActualWidth*fraction);
            float x=(float)(last.X*camera.W/fieldHost.ActualWidth),y=(float)(last.Y*camera.H/fieldHost.ActualHeight);
            if(Keyboard.Modifiers==ModifierKeys.Shift && ProbeSite(x,y,before))return;
            if(PickActor(last,before) || PickSite(last,before))return;
            Inspect(x,y,before,e.ClickCount>1);
            return;
        }
        fieldHost.CaptureMouse();
    }
    void Move(object sender,MouseEventArgs e){
        var pos=e.GetPosition(fieldHost);
        if(Busy || Layout==null)return;
        bool divider=On("Split") && Math.Abs(pos.X-fieldHost.ActualWidth*fraction)<16;
        fieldHost.Cursor=splitting || divider?Cursors.SizeWE:panning?Cursors.SizeAll:rotating?Cursors.Hand:Cursors.Cross;
        if(splitting) {
            fraction=Math.Max(.05,Math.Min(.95,pos.X/fieldHost.ActualWidth));if(actor>=0)QueuePaint();else Overlay();return;
        }
        float dx=(float)(pos.X-last.X),dy=(float)(pos.Y-last.Y);last=pos;
        if(rotating)camera.Orbit(dx*.0055f,dy*.0055f,false);
        else if(panning)camera.Pivot+=(camera.Up*dy-camera.Right*dx)*(camera.Distance/(float)Math.Max(2,fieldHost.ActualHeight));
        else return;
        QueuePaint();
    }
    // A visible earthwork or placed platform must not silently select a
    // different floor underneath it. Local targets address native faces only.
    int fixedFace=-1;
    bool platform,fromOriginal,lowerPick;
    Mesh InsertedGround(){
        return Choice.Terraced && Preview.NewFloor?Preview.CollisionLayer("g00",false):Preview.Earthwork();
    }
    Mesh Inspected(){
        if(fixedFace<0 || Preview==null)return null;
        if(platform){
            if(!On("Local") || (Preview.Flat && !On("Original") && !On("Split")))return null;
            return Preview.ReferencePiece(fromOriginal).Ground;
        }
        if(!(Choice.WithRoute || Preview.NewFloor) || On("Original"))return null;
        var mesh=InsertedGround();
        return Preview.HiddenPanel(mesh,fixedFace) || (!On("RampLayer") && Preview.IsRamp(mesh,fixedFace))?null:mesh;
    }
    void FocusSelection(){
        var m=Inspected();
        if(m!=null){
            V focus=FieldPreview.FacePoint(m,fixedFace);
            if(fromOriginal)focus.Y-=originalY;
            Look(focus,2200,.65f);
        }
        else if(face>=0){
            V p=FieldPreview.FacePoint(Layout.World.Ground,face,On("Original") || Preview.Flat);
            if(Preview.Flat){
                float y=LevelFloor.Y;
                if(Choice.Terraced){
                    var g=Layout.Level.Physical["g00"];
                    V b;V q=p;q.Y=p.Z< -4940?LevelDesign.Crest:y;
                    int j=g.Support(q,900,out b);
                    if(j>=0)y=g.Faces[j].Y(g.Original,b);
                }
                originalY=p.Y-y;p.Y=y;
            }
            else if(On("Original"))p.Y-=originalY;
            Look(p,2200,.65f);
        }
    }
    V FloorHit(float x,float y,bool before,out int native,out int added,out bool local){
        var view=before?OriginalView:Edited;
        V hit=new V();int vertex;local=false;
        native=!before && Preview.NewFloor?-1:view.Pick(Layout.World.Ground,x,y,out hit,out vertex);added=-1;
        for(int i=0;i<2;i++){
            Mesh piece=i==0?(On("Local") && (before || !Preview.Flat)?Preview.ReferencePiece(before).Ground:null):
                (!before && (Choice.WithRoute || Preview.NewFloor)?InsertedGround():null);
            if(piece==null)continue;
            V p;int k=view.Pick(piece,x,y,out p,out vertex);
            if(k<0 || ((native>=0 || added>=0) && (p-view.Cam.Eye).Length>=(hit-view.Cam.Eye).Length))continue;
            added=k;local=i==0;native=-1;hit=p;
        }
        return hit;
    }
    internal void Inspect(float x,float y,bool before,bool zoom){
        if(Layout==null || Busy)return;
        fromOriginal=before;lowerPick=before && Preview.ShowLower;
        ResetSite();
        V hit=FloorHit(x,y,before,out face,out fixedFace,out platform);
        Selection(true);
        if(before)hit.Y-=originalY;
        if((face>=0 || fixedFace>=0) && zoom)Look(hit,Math.Min(camera.Distance,2100),Math.Max(.45f,camera.Pitch));
        else Paint();
    }
    void FixedOutline(Canvas host) {
        var m=Inspected();
        if(m==null)return;
        var t=m.Faces[fixedFace];
        var outline=new Polygon{Fill=new SolidColorBrush(Color.FromArgb(50,255,212,118)),
            Stroke=ColorOf(0xFFDE8C),StrokeThickness=2};
        for(int k=0;k<3;k++){
            var p=ToScreen(m.Points[t[k]],fromOriginal);
            if(!p.HasValue)return;
            outline.Points.Add(p.Value);
        }
        host.Children.Add(outline);
    }
    void Selection(bool height){
        var fixedMesh=Inspected();
        if(fixedMesh!=null){
            var p=FieldPreview.FacePoint(fixedMesh,fixedFace);
            double angle=FloorMetrics.Angle(Gradient.Of(fixedMesh.Faces[fixedFace],fixedMesh.Points));
            Text("Selection",String.Format("{0}    ·    Face {1}\nY {2:0.0}    ·    {3:0.0}°    ·    Fixed",platform?"Local platform":Preview.IsRamp(fixedMesh,fixedFace)?"Ledge ramp   0x7B":Choice.Terraced?(Layout.Number==8?"Meadow ground":Layout.Number==4?"Crossing":"Shelf ground"):Preview.Flat?"Single floor":"Approach",fixedFace,p.Y,angle));
        }else if(Layout==null || face<0)Text("Selection","Click the floor to inspect it.");
        else{
            var mesh=Layout.World.Ground;
            var a=FieldPreview.FacePoint(mesh,face,true);var b=FieldPreview.FacePoint(mesh,face);
            Text("Selection",Preview.NewFloor?String.Format("Reference face {0}    ·    Y {1:0.0}",face,a.Y):
                String.Format("Native face {0}    ·    Y {1:0.0} → {2:0.0}",face,a.Y,b.Y));
            if(height)Get<TextBox>("HeightBox").Text=Math.Round(b.Y).ToString();
        }
        Buttons();
    }
    public void Frame(bool top){
        if(Layout==null)return;
        index=0;ResetSite();originalY=0;
        bool seven=Layout.Number==7,four=Layout.Number==4;
        camera.Pivot=seven?new V(180,4220,1390):four?new V(-1060,-340,1170):Layout.World.Center;
        camera.Distance=seven?9440:four?4720:7120;
        camera.Pitch=seven?.72f:four?.77f:.90f;camera.Yaw=seven?.085f:four?1.57f:-.18f;
        if(Layout.Level!=null){
            originalY=seven?-3560:-1070;
            camera.Pivot=seven?new V(130,8000,-530):new V(-1360,-170,-1320);
            camera.Distance=seven?8350:4900;
            camera.Pitch=seven?.70f:.74f;
            camera.Yaw=seven?-.12f:.74f;
        }
        if(Choice.Terraced){
            if(Layout.Number==6){camera.Pivot=new V(1560,45,1070);camera.Distance=7280;camera.Pitch=.94f;camera.Yaw=-.48f;originalY=165;}
            if(Layout.Number==9){
                var v=FieldDetail.For(9)[0];
                camera.Pivot=v.Target;camera.Distance=v.Distance;camera.Pitch=v.Pitch;camera.Yaw=v.Yaw;originalY=v.ReferenceY;
                Tick("Cutaway",top);
            }
            if(Layout.Number==8){camera.Pivot=new V(170,1220,420);camera.Distance=6320;camera.Pitch=.86f;camera.Yaw=.11f;originalY=248;}
            if(seven){camera.Pivot=new V(120,8230,-1900);camera.Distance=7950;camera.Pitch=.72f;camera.Yaw=.10f;originalY=-3010;}
            if(four){camera.Pivot=new V(720,-175,-1220);camera.Distance=5550;camera.Pitch=.87f;camera.Yaw=-.42f;originalY=-890;}
        }
        if(top){
            camera.Pitch=1.56f;camera.Yaw=0;
            camera.Pivot=new V(0,seven?4500:four?-530:Layout.World.Center.Y,seven?-1640:0);
            camera.Distance=seven?26500:18100;
            if(Layout.Level!=null) {
                camera.Pivot=seven?new V(0,8000,-620):new V(800,-200,-810);
                camera.Distance=seven?20700:15900;
                originalY=seven?-3400:-940;
                if(Layout.Number==6){camera.Pivot=new V(1600,0,880);camera.Distance=13400;originalY=130;}
                if(Layout.Number==9){camera.Pivot=new V(420,260,-960);camera.Distance=12300;originalY=0;}
                if(Layout.Number==8){camera.Pivot=new V(-230,1170,140);camera.Distance=13500;originalY=290;}
            }
        }
        QueuePaint();
    }
    void Look(V point,float distance,float pitch) {
        camera.Pivot=point;camera.Distance=distance;camera.Pitch=pitch;
        fieldHost.Focus();Paint();
    }
    internal static Camera PortalCamera(FieldLayout l,Landing a,bool old){
        var z=l.Gates.Single(p=>p.Peer==a.Peer && !p.Arrival);
        V ray=z.Position-a.Position;ray.Y=0;ray=ray.Unit;
        var cam=new Camera();
        cam.Yaw=(float)Math.Atan2(ray.X,-ray.Z);
        bool small=l.Number==6 && a.Peer==10;
        cam.Distance=small?510:1120;cam.Pitch=small?.08f:.075f;
        cam.Pivot=a.Position+ray*(small?200:770);
        var g=old || l.Level==null?l.World.Ground:l.Level.Physical["g00"];
        V bary;int face=g.Support(l.LandingPosition(a,old),20000,out bary);
        float y=face<0?a.Position.Y:g.Faces[face].Y(old?g.Original:g.Points,bary);
        cam.Pivot.Y=y+(small?100:217);
        if(l.Number==9 && a.Peer==5 && l.Level!=null){
            // Keep the camera in the chamber, below the aerial arrival.
            cam.Pivot=new V(a.Position.X,y+177,a.Position.Z);
            cam.Yaw=a.Tag==0?1.27f:1.92f;cam.Pitch=.15f;cam.Distance=935;
        }
        return cam;
    }
    void Gates(){
        var host=Get<WrapPanel>("Gates");host.Children.Clear();
        foreach(var gate in Layout.Gates.Where(g=>g.Arrival)) {
            var a=gate;
            var b=new Button{Content=(On("Outward")?"To ":"From ")+gate.Peer.ToString("00")+(Layout.Number==9 && gate.Peer==5?(gate.Tag==0?" A":" B"):""),Padding=new Thickness(8,4,8,4),
                ToolTip="SIS landing   "+gate.Position+"   →   "+Layout.LandingPosition(gate,false),Margin=new Thickness(0,0,6,5)};
            b.Click+=delegate{
                if(Busy || Layout==null)return;
                face=fixedFace=-1;Selection(false);
                if(On("Outward")){
                    ResetSite();
                    Tick("Cutaway",false);Tick("Slope",false);Tick("Tint",false);
                    var eye=PortalCamera(Layout,a,false);
                    camera.Yaw=eye.Yaw;originalY=PortalCamera(Layout,a,true).Pivot.Y-eye.Pivot.Y;
                    Look(eye.Pivot,eye.Distance,eye.Pitch);return;
                }
                var v=Layout.Number==7?new V(0,4350,0):new V(0,Layout.World.Center.Y,0);
                camera.Yaw=(float)Math.Atan2(v.X-a.Position.X,a.Position.Z-v.Z);
                ResetSite();
                if(Layout.Number==9 && Layout.Level!=null && a.Peer==5){
                    var eye=PortalCamera(Layout,a,false);
                    originalY=PortalCamera(Layout,a,true).Pivot.Y-eye.Pivot.Y;
                    camera.Yaw=a.Tag==0?-1.21f:-1.62f;
                    Tick("Cutaway",false);
                    V heading=new V((float)Math.Sin(camera.Yaw),0,-(float)Math.Cos(camera.Yaw));
                    Look(eye.Pivot+heading*1240,1080,.175f);return;
                }
                V p=Layout.LandingPosition(a,false);
                originalY=a.Position.Y-p.Y;
                Look(p,Layout.Level!=null?1480:2150,Layout.Level!=null?.53f:.84f);
            };
            host.Children.Add(b);
        }
    }
    void QueuePaint(){
        if(queued)return;
        queued=true;Window.Dispatcher.BeginInvoke(DispatcherPriority.Render,new Action(()=>{queued=false;if(!Busy)Paint();}));
    }
    void Draw(Renderer view,string target,int width,int height){
        view.Field=Preview;view.Selected=Preview.NewFloor && !view.Before?-1:face;view.ShowGround=On("Floor") || (!view.Before && Choice.Trail && Layout.Number!=9 && On("RampLayer"));
        view.Wire=On("Wire");view.Grades=On("Slope");view.Changes=On("Tint");
        view.Extra.Clear();
        if(On("Camera"))view.Extra.Add("cam");
        if(On("Walls"))view.Extra.Add("w00");
        if(On("Shell")){view.Extra.Add("g00-shell");view.Extra.Add("w00-shell");}
        view.Render(Layout.World,width,height);
        Get<Image>(target).Source=view.Bitmap;
    }
    public void Paint(){
        if(Preview==null || Layout==null || fieldHost.ActualWidth<3 || fieldHost.ActualHeight<3)return;
        double scale=Math.Min(1,Math.Min(1480/fieldHost.ActualWidth,1050/fieldHost.ActualHeight));
        int x=(int)(fieldHost.ActualWidth*scale),y=(int)(fieldHost.ActualHeight*scale);
        SyncReference();camera.Set(x,y);
        Preview.WestUp=On("WestUp");Preview.EastUp=On("EastUp");
        if(fixedFace>=0 && Inspected()==null){fixedFace=-1;Selection(false);}
        Preview.ShowLower=(site>=0 && Layout.Gathering!=null && Layout.Gathering.Sites[site].Basis=="K00 lowered hypothesis") ||
            (fixedFace>=0 && platform && lowerPick);
        Preview.RampLayer=Choice.Trail && Layout.Number!=9 && On("RampLayer");
        Preview.ShowLocal=On("Local");Preview.TerrainOnly=On("Cutaway");
        if(!On("Original"))Draw(Edited,"After",x,y);
        if(On("Original") || On("Split"))Draw(OriginalView,"Before",x,y);
        Get<Image>("Before").Visibility=On("Original") || On("Split")?Visibility.Visible:Visibility.Collapsed;
        Get<Border>("Scale").Visibility=On("Slope")?Visibility.Visible:Visibility.Collapsed;
        Text("Caption","Area "+Choice.Area.Substring(4)+"    /    "+(On("Split")?"Original    |    Edited":On("Original")?"Original":Choice.Terraced?Layout.Level.Name:Preview.Flat?"One flat floor":Layout.Level!=null?"Raised basin":Choice.WithRoute?"Continuous approach":"Graded terrain"));
        Text("Readout",On("Slope")?"Ground slope in degrees":On("Tint")?(Choice.WithRoute || Preview.Flat?"Orange up   ·   Blue down   ·   Teal new":"Orange rises    ·    Blue falls"):((On("Split") && originalY!=0)?"Height matched":"Editor preview")+"    ·    "+(On("Cutaway")?"Cutaway":"Scene meshes"));
        if(Preview.RampLayer && !On("Original") && !On("Tint") && !On("Slope"))
            Text("Readout","Ledge ramps    ·    Orange 0x7B    ·    R to hide");
        if(Edited.BaseLight && !On("Original") && !On("Slope") && !On("Tint"))Text("Readout","Base lighting preview    ·    Export uses Auto");
        if(Preview.ShowLower && (On("Original") || On("Split")))Text("Readout","Reference K00 lowered    ·    Hypothesis");
        if(Choice.RaisedBridge && !On("Original") && (!Preview.WestUp || !Preview.EastUp))
            Text("Readout","Bridge preview    ·    "+(Preview.WestUp?"East down":Preview.EastUp?"West down":"Both down")+"    ·    Export unchanged");
        Text("Hint",actor>=0?"Placement focus    ·    Esc   Clear    ·    B   Original    ·    X   Split    ·    Drag the divider":
            site>=0?"Shift + click floor   Test range     ·     Esc   Clear     ·     B   Original     ·     X   Split":
            On("ItemPins") && Layout.Gathering!=null?"Dot or label    ·    Mint   Moved    ·    Amber   Review    ·    Grey   Held    ·    White   Selected":On("Split")?"Drag the divider    ·    B  Original    ·    X  Split    ·    Home  Frame":
            "Click   Inspect surface     •     Double click   Focus     •     B   Original     •     X   Split");
        Overlay();
    }
    Point? ToScreen(V p,bool before=false){
        var s=(before?OriginalView.Cam:camera).Project(p);
        if(s.Z<=0)return null;
        return new Point(s.X*fieldHost.ActualWidth/camera.W,s.Y*fieldHost.ActualHeight/camera.H);
    }
    static Border MarkerLabel(string text,int color) {
        var badge=new Border{Background=ColorOf(0x162431),BorderBrush=ColorOf(color),BorderThickness=new Thickness(1),
            CornerRadius=new CornerRadius(7),Padding=new Thickness(6,3,6,3),Child=new TextBlock{
                FontSize=11,FontWeight=FontWeights.SemiBold,Text=text,Foreground=ColorOf(color)}};
        badge.Measure(new Size(220,50));return badge;
    }
    static void Badge(Canvas host,Point center,string text,int color){
        var badge=MarkerLabel(text,color);
        Canvas.SetLeft(badge,center.X-badge.DesiredSize.Width/2);
        Canvas.SetTop(badge,center.Y-badge.DesiredSize.Height/2);host.Children.Add(badge);
    }
    void Overlay(){
        if(Layout==null || fieldHost==null || camera.W<=0)return;
        var host=Get<Canvas>("Overlay");host.Children.Clear();
        double width=fieldHost.ActualWidth,height=fieldHost.ActualHeight,split=fraction*width;
        var clip=On("Split")?new RectangleGeometry(new Rect(0,0,split,height)):null;
        Get<Image>("Before").Clip=clip;
        var content=new Canvas();host.Children.Add(content);
        if(On("Split"))content.Clip=new RectangleGeometry(new Rect(split,0,width-split,height));
        if(!On("Original") && Choice.WithRoute && On("Trace")){
            foreach(var line in FieldWalk.Paths){
                var path=new Polyline{Stroke=ColorOf(0x89F9DA),Opacity=.92,StrokeThickness=2.8,StrokeLineJoin=PenLineJoin.Round};
                for(int j=1;j<line.Length;j++){
                    var a=line[j-1];var b=line[j];
                    int count=(int)Math.Ceiling((b-a).Length/185);
                    for(int k=j==1?0:1;k<=count;k++){
                        var p=a+(b-a)*(k/(float)count);
                        p.Y=FieldWalk.Height(Layout.World.Ground,p);
                        foreach(var t in Layout.Bank.Faces){
                            V w;
                            if(t.Project(Layout.Bank.Points,p,out w))p.Y=Math.Max(p.Y,t.Y(Layout.Bank.Points,w));
                        }
                        var xy=ToScreen(p);
                        if(xy.HasValue)path.Points.Add(xy.Value);
                    }
                }
                content.Children.Add(path);
            }
            var at=ToScreen(new V(0,6090,-1980));
            if(at.HasValue && at.Value.X>43 && at.Value.X<width-43 &&
                (!On("Split") || at.Value.X>split+44))Badge(content,at.Value,"Main climb",0xFFD48B);
        }
        if(Choice.Seltas && !On("ActorPins") && !On("Original") && On("Pins")){
            for(int j=0;j<Output.RestStarts.Length;j++){
                var pt=ToScreen(Output.RestStarts[j]+Output.RestShift);
                if(pt.HasValue && pt.Value.X>35 && pt.Value.X<width-35 && pt.Value.Y>15 && pt.Value.Y<height-15)
                    Badge(content,pt.Value,"Seltas "+(8+j),0xF4B575);
            }
        }
        if(!On("Original") && !Choice.LevelRoom) {
            foreach(var m in Choice.Marks) {
                var p=ToScreen(FieldPreview.FacePoint(Layout.World.Ground,m.Face));
                if(p.HasValue)Badge(content,p.Value,m.Kind=="Level"?m.Height.ToString():"Lock",m.Kind=="Level"?0x83E4FF:0xFF9DAE);
            }
        }
        if(fixedFace>=0 && platform && fromOriginal && On("Split")){
            var left=new Canvas{Clip=clip};host.Children.Add(left);
            FixedOutline(left);
        }else FixedOutline(platform?host:content);
        if(face>=0 && !Choice.LevelRoom){
            var ring=new Polyline{Stroke=ColorOf(0xFFE196),StrokeThickness=1.4,Opacity=.9};
            var center=FieldPreview.FacePoint(Layout.World.Ground,face,On("Original"));
            for(int j=0;j<=72;j++){
                double angle=j*Math.PI/36;
                var pos=ToScreen(center+new V((float)Math.Sin(angle),0,(float)Math.Cos(angle))*(float)Get<Slider>("Radius").Value);
                if(pos.HasValue)ring.Points.Add(pos.Value);
            }
            host.Children.Add(ring);
        }
        itemLabels.Clear();Markers(host,content,true);Markers(host,content,false);
        if(On("Split")) {
            host.Children.Add(new Line{X1=split,X2=split,Y1=0,Y2=height,Stroke=Brushes.White,StrokeThickness=2});
            Badge(host,new Point(split,height*.5),"◀  ▶",0xC1F7EA);
        }
    }
}
}
