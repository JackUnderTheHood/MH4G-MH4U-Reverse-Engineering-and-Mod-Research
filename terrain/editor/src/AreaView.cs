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
sealed partial class AreaPanel {
    internal readonly Renderer View=new Renderer{HideSelection=true,BaseLight=true};
    internal readonly Renderer StockView=new Renderer{HideSelection=true,BaseLight=true};
    Grid host;
    readonly HashSet<Key> keys=new HashSet<Key>();
    readonly DispatcherTimer flight=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(28)};
    bool initialized,queued,DayReference,mark;
    double fraction=.5;
    Point last;
    MouseButton? drag;
    int? held;
    int site=-1,gate=-1,ledge=-1,bank=-1;
    V before,after,offset;
    string focus="",stop="";
    AreaFit Fit {get{return Current.Fit;}}
    void BindView(){
        host=Find<Grid>("Host");
        Click("Pair",Pair);
        Click("Frame",()=>Frame(false));Click("Top",()=>Frame(true));
        foreach(var k in new[]{"Original","Split","LightCompare","Wire","Slope","Mesh","Shell","Walls","Camera","Model"})
            Click(k,()=>Display(k));
        foreach(var k in new[]{"Pin","Gate","Item","Ledge","Low","High","Wall","Pass"})Click(k,()=>Visit(k));
        var slider=Find<Border>("Divider");
        slider.MouseLeftButtonDown+=(o,e)=>{
            if(e.ClickCount==2)Divider(.5);else slider.CaptureMouse();e.Handled=true;
        };
        slider.MouseMove+=(o,e)=>{
            if(slider.IsMouseCaptured && host.ActualWidth>0){
                Divider(e.GetPosition(host).X/host.ActualWidth);e.Handled=true;
            }
        };
        slider.MouseLeftButtonUp+=(o,e)=>{slider.ReleaseMouseCapture();e.Handled=true;};
        host.SizeChanged+=delegate{Paint();};
        host.MouseWheel+=(o,e)=>{
            if(busy || Current==null || held.HasValue)return;
            host.Focus();e.Handled=true;
            if(Keyboard.Modifiers.HasFlag(ModifierKeys.Control)){
                if(AreaChoice.CanTrim(Code))Edit("Trim",Limit(Choice.Trim+Math.Sign(e.Delta)*25));
                else Label("Status","This layout follows a fixed reference height.");
                return;
            }
            var c=View.Cam;
            c.Distance=Math.Max(70,Math.Min(58000,c.Distance*(float)Math.Exp(-e.Delta*.0013)));
            Paint();
        };
        host.MouseDown+=(o,e)=>{
            if(busy || Current==null || drag.HasValue || slider.IsMouseOver)return;
            host.Focus();last=e.GetPosition(host);e.Handled=true;
            if(e.ChangedButton==MouseButton.Left){
                if(Keyboard.Modifiers.HasFlag(ModifierKeys.Control) && AreaChoice.CanTrim(Code)){
                    held=Choice.Trim;host.CaptureMouse();return;
                }
                if(e.ClickCount==2){Pick(last);return;}
            }
            drag=e.ChangedButton;host.CaptureMouse();
        };
        host.MouseMove+=(o,e)=>{
            if(Current==null || busy)return;
            Point p=e.GetPosition(host);
            if(held.HasValue){
                held=Limit(Choice.Trim+25*(int)Math.Round((last.Y-p.Y)/23));
                Label("Status","Floor offset   "+held.Value+"   •   Release to rebuild. Esc cancels.");return;
            }
            if(!drag.HasValue)return;
            float x=(float)(p.X-last.X),y=(float)(p.Y-last.Y);last=p;
            var c=View.Cam;
            if(drag==MouseButton.Middle)offset+=(c.Up*y-c.Right*x)*(c.Distance/(float)Math.Max(1,host.ActualHeight));
            else{
                V pivot=c.Pivot;
                c.Orbit(x*.006f,y*.006f,drag==MouseButton.Right);offset+=c.Pivot-pivot;
            }
            Paint();
        };
        host.MouseUp+=(o,e)=>{
            if(held.HasValue && e.ChangedButton==MouseButton.Left){
                int v=held.Value;held=null;host.ReleaseMouseCapture();Edit("Trim",v);
            }else if(drag==e.ChangedButton){drag=null;host.ReleaseMouseCapture();Paint();}
        };
        host.LostMouseCapture+=delegate{drag=null;held=null;};
        Window.PreviewKeyDown+=KeyDown;
        Window.PreviewKeyUp+=(o,e)=>{if(keys.Remove(e.Key) && keys.Count==0){flight.Stop();Paint();}};
        flight.Tick+=delegate{
            var c=View.Cam;V v=new V();
            if(keys.Contains(Key.W))v+=c.Forward;if(keys.Contains(Key.S))v-=c.Forward;
            if(keys.Contains(Key.D))v+=c.Right;if(keys.Contains(Key.A))v-=c.Right;
            if(keys.Contains(Key.Q))v.Y--;if(keys.Contains(Key.E))v.Y++;
            offset+=v.Unit*(Keyboard.Modifiers.HasFlag(ModifierKeys.Shift)?120:35);Paint();
        };
        Window.Deactivated+=delegate{StopFlight();};Window.Closed+=delegate{StopFlight();};
    }
    int Limit(int n){return Math.Max(AreaChoice.MinTrim(Code),Math.Min(AreaChoice.MaxTrim(Code),n));}
    void StopFlight(){
        keys.Clear();flight.Stop();drag=null;held=null;
        if(host.IsMouseCaptured)host.ReleaseMouseCapture();
    }
    void KeyDown(object sender,KeyEventArgs e){
        if(busy || Current==null)return;
        if(held.HasValue){
            if(e.Key==Key.Escape){StopFlight();Label("Status","Floor adjustment cancelled.");}
            e.Handled=true;return;
        }
        if(Keyboard.Modifiers.HasFlag(ModifierKeys.Control)){
            if(e.Key==Key.Z || e.Key==Key.Y)History(e.Key==Key.Y);
            else if(e.Key==Key.S){if(!e.IsRepeat)Save();}
            else if(e.Key==Key.O){if(!e.IsRepeat)Open();}
            else if(e.Key==Key.E){if(!e.IsRepeat)Export();}
            else return;
        }else if(e.Key==Key.B || e.Key==Key.V || e.Key==Key.L || e.Key==Key.G){
            if(!e.IsRepeat){
                string k=e.Key==Key.B?"Original":e.Key==Key.G?"Slope":e.Key==Key.L?"LightCompare":"Split";
                Check(k,!On(k));Display(k);
            }
        }else if(e.Key==Key.F || e.Key==Key.T)Frame(e.Key==Key.T);
        else if(Code==503 && e.Key==Key.D4){if(!e.IsRepeat)Visit("Pass");}
        else if(Fit.Stage==5 && (e.Key==Key.D1 || e.Key==Key.D2 || e.Key==Key.D3)){
            if(!e.IsRepeat)Visit(e.Key==Key.D1?"Low":e.Key==Key.D2?"High":"Wall");
        }else if(e.Key==Key.I || e.Key==Key.R || e.Key==Key.N || e.Key==Key.P){
            if(!e.IsRepeat)Visit(e.Key==Key.I?"Item":e.Key==Key.R?"Gate":e.Key==Key.N?"Ledge":"Pin");
        }else if(e.Key==Key.W || e.Key==Key.S || e.Key==Key.A || e.Key==Key.D || e.Key==Key.Q || e.Key==Key.E){
            keys.Add(e.Key);flight.Start();
        }else return;
        e.Handled=true;
    }
    internal void Display(string key){
        if(key=="LightCompare"){
            Check("Split",On(key));DayReference=false;
            if(On(key)){Check("Original",false);Check("Slope",false);Check("Model",true);}
        }else if(key=="Original" && On(key)){
            Check("Split",false);Check("LightCompare",false);DayReference=false;
        }
        if(On("LightCompare") && (key=="Slope" && On(key) || key=="Model" && !On(key))){
            Check("LightCompare",false);Check("Split",false);
        }
        if(key=="Split"){
            Check("LightCompare",false);
            if(On(key))Check("Original",false);else DayReference=false;
        }
        if(Code==1807)Find<Button>("Pair").Content=DayReference?"Night pit":"Day 07";
        Label("Status",On("LightCompare")?"Drag to compare the same edited bed. Source colours on the left, exported shading on the right.":On("Split")?"Drag the divider. Left shows "+(DayReference?"intact day 07":"the original room")+". Right shows the edited room.":
            "L compares lighting. G shows slope. B toggles the original terrain.");
        host.Focus();Paint();
    }
    internal void Pair(){
        if(Code==1807){
            DayReference=!DayReference;
            Check("Split",true);Display("Split");
        }else if(PairCode(Code)>0)Select(PairCode(Code),true);
    }
    void ClearFocus(){site=gate=ledge=bank=-1;mark=false;stop="";focus="Field";}
    internal void Frame(bool top){
        if(Current==null)return;
        ClearFocus();offset=new V();before=Current.OldCenter;after=Current.NewCenter;
        var c=View.Cam;
        if(top){c.Pitch=1.555f;c.Yaw=0;c.Distance=Current.Extent*1.18f;}
        else FieldCamera(Current,c,out before,out after);
        focus=top?"Overhead":"Field";
        Check("Slope",top);
        if(top && On("LightCompare"))Display("Slope");
        else{host.Focus();Paint();}
    }
    static int Next(int old,int count,int by){
        return by==0?Math.Max(0,old)%count:old<0?(by>0?0:count-1):(old+by+count)%count;
    }
    internal void Visit(string key,bool refresh=false){
        if(Current==null)return;
        int step=refresh?0:Keyboard.Modifiers.HasFlag(ModifierKeys.Shift)?-1:1;
        float distance=1780,angle=.54f;
        bool mount=Fit.Stage==5 && (key=="Low" || key=="High" || key=="Wall" || key=="Pass");
        float yaw=0;
        if(Code==503 && (key=="Wall" || key=="Pass")){
            bool pass=key=="Pass";
            if(!pass)bank=Next(bank,MountLens.Vines.Length,step);
            var lens=pass?MountLens.Pass:MountLens.Vines[bank];
            before=lens.Stock;
            after=lens.Edited+new V(0,Fit.Datum-2500,0);
            focus=pass?lens.Label:lens.Label+"   "+(bank+1)+"/"+MountLens.Vines.Length;
            yaw=lens.Yaw*.0174532925f;angle=lens.Pitch*.0174532925f;distance=lens.Range;
        }else if(mount){
            bool three=Code==503;
            if(key=="Wall"){
                bank=Next(bank,2,step);
                bool west=bank==0;
                focus="Steps   "+(west?"1/2":"2/2");
                before=west?new V(-1110,300,-1110):new V(1150,20,-570);
                yaw=west?.26f:-.39f;distance=1650;angle=.43f;
            }else if(key=="Low"){
                focus="Lower floor";
                before=three?new V(1150,3800,-1250):new V(-620,-340,320);
                distance=three?3590:3400;angle=.48f;yaw=.09f;
            }else{
                focus=three?"Upper floor":"Upper bank";
                before=three?new V(850,5400,-4690):new V(-450,620,-1750);
                distance=three?3380:2920;angle=.61f;yaw=three?-.06f:.09f;
            }
            var sample=Fit.Floor.At(before);
            before.Y=sample.Y;
            after=Fit.MountProject(before,sample);
        }else if(key=="Ledge"){
            int count=Current.Ledges.Length;
            if(count==0){Label("Status","No ledge retained in this layout.");return;}
            ledge=Next(ledge,count,step);
            var p=Current.Ledges[ledge];before=p[0];after=p[1];
            focus=(Fit.Jump!=null && ledge==0?"Low ledge":"Edge")+"   "+(ledge+1)+"/"+count;
            distance=1520;angle=.42f;
        }else if(key=="Item"){
            if(Fit.Items.Length==0)return;
            site=Next(site,Fit.Items.Length,step);
            var row=Fit.Items[site];
            before=row.Original;after=row.Position;
            focus="Gather   "+row.Label+"   "+(site+1)+"/"+Fit.Items.Length;
            distance=1260;angle=.72f;
        }else if(key=="Gate"){
            gate=Next(gate,Fit.Gates.Length,step);
            var row=Fit.Gates[gate];
            before=row.Arrival?row.Position:Fit.Thresholds[row.Peer];
            after=Fit.Stage==5?Fit.MountGatePoint(row):before+Fit.Routes[row]-row.Position;
            focus=(row.Arrival?"From ":Fit.DropDelta.ContainsKey(row.Peer)?"Drop to ":"To ")+
                (row.Peer==0?"camp":row.Peer.ToString("00"))+"   "+(gate+1)+"/"+Fit.Gates.Length;
            distance=2470;angle=.59f;
        }else{
            before=Fit.Reference;after=before;
            if(Fit.Stage==5)after=Fit.MountProject(before,Fit.Floor.At(before));
            else after.Y=Fit.Final.At(before).Y;
            focus="Reference";
        }
        mark=true;stop=key;
        if(!refresh){
            offset=new V();
            if(mount){
                View.Cam.Yaw=yaw;View.Cam.Pitch=angle;View.Cam.Distance=distance;
            }else LookAt(after,distance,angle);
            host.Focus();
        }
        Paint();
    }
    void LookAt(V p,float distance,float pitch){
        var c=View.Cam;
        c.Yaw=(float)Math.Atan2(p.X-Current.NewCenter.X,Current.NewCenter.Z-p.Z);
        c.Pitch=pitch;c.Distance=distance;
        if(!On("Slope") && On("Model"))FaceTarget(Current,c,p);
    }
    void Refocus(){
        if(stop=="Ledge" && Current.Ledges.Length==0)stop="Pin";
        if(stop=="Point"){after.Y=Fit.Final.At(after).Y;return;}
        if(stop!=""){Visit(stop,true);return;}
        if(focus=="Field")FieldCamera(Current,new Camera(),out before,out after);
        else{before=Current.OldCenter;after=Current.NewCenter;}
    }
    internal void Pick(Point q){
        bool old=On("Original") || On("Split") && !On("LightCompare") && q.X<fraction*host.ActualWidth;
        Renderer v=On("Split") && old?StockView:View;
        var surface=old?Fit.Floor:Fit.Final;
        V p;int vertex;
        int id=v.Pick(surface,(float)(q.X*v.Cam.W/host.ActualWidth),(float)(q.Y*v.Cam.H/host.ActualHeight),out p,out vertex);
        if(id<0){Label("Status","No primary floor here. T opens the overhead slope view.");return;}
        before=after=p;
        if(Fit.Number==10 || Fit.Stage==5){
            V w;
            if(!surface.Faces[id].Project(surface.Original,p,out w))return;
            var f=surface.Faces[id];var original=Fit.Ground.Original;var edited=Fit.Ground.Points;
            before=original[f.A]*w.X+original[f.B]*w.Y+original[f.C]*w.Z;
            after=edited[f.A]*w.X+edited[f.B]*w.Y+edited[f.C]*w.Z;
        }else if(old)after.Y=Fit.Final.At(p).Y;
        else before.Y=Fit.Floor.At(p).Y;
        focus=(old?"Source ":"Edited ")+"face "+surface.SourceFaces[id];mark=true;stop="Point";offset=new V();
        View.Cam.Distance=Math.Min(2100,View.Cam.Distance);
        Paint();
    }
    void Paint(){
        if(queued || !host.IsLoaded)return;
        queued=true;
        Window.Dispatcher.BeginInvoke(new Action(()=>{
            queued=false;
            if(!host.IsLoaded || host.ActualWidth<5 || host.ActualHeight<5)return;
            try{Render((int)host.ActualWidth,(int)host.ActualHeight);}
            catch(Exception e){Label("Status","Preview failed   "+e.Message);}
        }),DispatcherPriority.Render);
    }
    internal void Divider(double value){
        fraction=Math.Max(.06,Math.Min(.94,value));
        Clip(host.ActualWidth,host.ActualHeight);
    }
    void Clip(double width,double height){
        bool split=On("Split");double edge=fraction*width;
        Visible("Stock",split);Visible("Divider",split);
        Find<Border>("Divider").Margin=new Thickness(Math.Max(0,edge-8),0,0,0);
        Find<Image>("Stock").Clip=split?new RectangleGeometry(new Rect(0,0,edge,height)):null;
    }
    void Draw(Renderer view,string name,int w,int h,bool original,bool day,bool control=false){
        var c=view.Cam;
        c.Pitch=View.Cam.Pitch;c.Yaw=View.Cam.Yaw;c.Distance=View.Cam.Distance;
        c.Pivot=(original && !day?before:after)+offset;
        view.Before=original;view.Grades=On("Slope");
        view.GradeMask=day?Current.DayFaces:original?Current.OldFaces:Current.NewFaces;
        view.Visual=On("Model");view.ShowGround=On("Mesh");view.Wire=On("Wire");
        view.Extra.Clear();
        if(On("Walls"))view.Extra.Add("w00");
        if(On("Camera"))view.Extra.Add("cam");
        if(On("Shell")){view.Extra.Add("g00-shell");view.Extra.Add("w00-shell");}
        bool moving=drag.HasValue || flight.IsEnabled;
        float factor=Math.Min(1,(moving?(On("Split")?570:730):1520f)/w);
        view.Render(control?Current.Control:day?Current.Day:original?Current.Before:Current.After,(int)(w*factor),(int)(h*factor));
        Find<Image>(name).Source=view.Bitmap;
    }
    internal void Render(int w,int h){
        if(Current==null || w<2 || h<2)return;
        bool split=On("Split"),old=On("Original") && !split;
        Draw(View,"Edited",w,h,old,false);
        if(split)Draw(StockView,"Stock",w,h,!On("LightCompare"),DayReference,On("LightCompare"));
        Clip(w,h);
        var pins=Find<Canvas>("Overlay");pins.Children.Clear();
        if(mark){
            var p=View.Cam.Project(old?before:after);
            if(p.Z>0){
                var dot=new Ellipse{Width=16,Height=16,Stroke=Brushes.Gold,StrokeThickness=3,Fill=Brushes.DarkSlateGray};
                Canvas.SetLeft(dot,p.X*w/View.Cam.W-8);Canvas.SetTop(dot,p.Y*h/View.Cam.H-8);
                pins.Children.Add(dot);
            }
        }
        string frame=On("LightCompare")?"Base light   |   Adapted":split?(DayReference?"Day 07   |   Night edit":"Original   |   Edited"):old?"Original":"Edited";
        Label("RoomName",AreaCatalog.Stage(Fit.Stage)+"   "+Fit.Number.ToString("00")+"     /     "+frame);
        string stats=mark?String.Format("     Y {0:F1} → {1:F1}",before.Y,after.Y):"";
        if(mark && Math.Abs(before.X-after.X)>.1)stats+=String.Format("     ΔX {0:+0;-0;0}",after.X-before.X);
        if(mark && Math.Abs(before.Z-after.Z)>.1)stats+=String.Format("     ΔZ {0:+0;-0;0}",after.Z-before.Z);
        if(On("Slope") && View.GradeArea>0)stats+=String.Format("     ≤10°   {0:F1}%",100*View.LowArea/View.GradeArea);
        Label("Readout",focus+stats);
    }
}
}
