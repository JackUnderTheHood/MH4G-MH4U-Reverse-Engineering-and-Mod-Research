using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;

namespace Terrain {
sealed partial class SeawayPanel {
    internal readonly Renderer View=new Renderer{ShowGround=false,HideSelection=true};
    readonly HashSet<Key> keys=new HashSet<Key>();
    readonly DispatcherTimer flight=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(22)};
    Grid host;
    Point last;
    MouseButton? drag;
    string focus;
    Func<bool,V> target;
    V offset;
    SeawayPassage route;
    int stepIndex,siteIndex;
    bool marker,queued;
    SeawayPlan held;
    double originY;
    internal void StartLevelDrag(double y){
        StopFlight();
        held=Plan;originY=y;sliding=null;
        Label("Status","Drag up to level, down to restore. Release to apply one edit or press Esc to cancel.");
    }
    internal void DragLevel(double y){
        if(held==null)return;
        int grade=held.Amount(Room.Number)+(int)Math.Round((originY-y)*.5);
        Grade(Math.Max(0,Math.Min(100,grade)));
        Label("Status","Area 0"+Room.Number+"   /   "+Room.Percent+"% level      ·      Release to apply or press Esc to cancel");
    }
    internal void EndLevelDrag(bool cancel){
        if(held==null)return;
        var previous=held;held=null;
        if(cancel){
            Plan=previous;Sync();Controls();
        }else if(previous.Digest()!=Plan.Digest()){
            undo.Push(Tuple.Create(previous,Room.Number));redo.Clear();Summary();
        }
        if(host.IsMouseCaptured)host.ReleaseMouseCapture();
        Label("Status",cancel?"Levelling cancelled.":previous.Digest()==Plan.Digest()?"No change to the grade.":Room.Percent==0?"Restored. This area will be omitted from the next export.":
            "Area 0"+Room.Number+" levelled to "+Room.Percent+"%. Use Ctrl + Z to undo.");
        Paint();
    }
    void BindView(){
        host=Find<Grid>("Host");
        BindComparison();
        Click("Layer",CycleLayer);Click("Follow",Follow);
        Click("Previous",()=>CycleRoute(-1));Click("Next",()=>CycleRoute(1));
        Click("Frame",()=>ResetCamera(false));Click("Top",()=>ResetCamera(true));
        foreach(string name in new[]{"Original","Split","Mesh","Walls","Wire","Slope","LightBase"})Click(name,()=>Display(name));
        Click("Item",Item);Click("Ledge",Ledge);
        host.SizeChanged+=delegate{Paint();};
        host.MouseWheel+=(o,e)=>{
            if(working || Room==null)return;
            if(held!=null){e.Handled=true;return;}
            if(Keyboard.Modifiers.HasFlag(ModifierKeys.Control)){
                Grade(Math.Max(0,Math.Min(100,Room.Percent+5*Math.Sign(e.Delta))));
                e.Handled=true;return;
            }
            host.Focus();View.Cam.Distance=Math.Min(29000,Math.Max(75,View.Cam.Distance*(float)Math.Exp(-e.Delta*.0013)));
            Paint();e.Handled=true;
        };
        host.MouseDown+=(o,e)=>{
            if(working || Room==null)return;
            if(held!=null || drag.HasValue || (divider.IsMouseOver && On("Split")))return;
            host.Focus();last=e.GetPosition(host);
            if(e.ChangedButton==MouseButton.Left && Keyboard.Modifiers.HasFlag(ModifierKeys.Control)){
                if(host.CaptureMouse())StartLevelDrag(last.Y);
                e.Handled=true;return;
            }
            if(e.ChangedButton==MouseButton.Left && e.ClickCount==2){Pick(last);return;}
            drag=e.ChangedButton;host.CaptureMouse();
        };
        host.MouseUp+=(o,e)=>{
            if(held!=null){
                if(e.ChangedButton==MouseButton.Left){DragLevel(e.GetPosition(host).Y);EndLevelDrag(false);}
                return;
            }
            if(drag==e.ChangedButton){drag=null;host.ReleaseMouseCapture();Paint();}
        };
        host.LostMouseCapture+=delegate{drag=null;EndLevelDrag(true);};
        host.MouseMove+=(o,e)=>{
            if(held!=null){DragLevel(e.GetPosition(host).Y);return;}
            if(!drag.HasValue || Room==null || working)return;
            Point p=e.GetPosition(host);
            float x=(float)(p.X-last.X),y=(float)(p.Y-last.Y);
            last=p;
            var c=View.Cam;
            if(drag==MouseButton.Middle)offset+=(c.Up*y-c.Right*x)*(c.Distance/(float)Math.Max(1,host.ActualHeight));
            else{
                V current=c.Pivot;
                c.Orbit(x*.006f,y*.006f,drag==MouseButton.Right);offset+=c.Pivot-current;
            }
            Paint();
        };
        Window.PreviewKeyDown+=(o,e)=>{
            if(working || Room==null)return;
            if(held!=null){
                if(e.Key==Key.Escape)EndLevelDrag(true);
                e.Handled=true;return;
            }
            bool ctrl=(Keyboard.Modifiers&ModifierKeys.Control)!=0;
            if(ctrl){
                if(e.Key==Key.Z || e.Key==Key.Y)History(e.Key==Key.Y);
                else if(e.Key==Key.S)Save();
                else if(e.Key==Key.O)Open();
                else return;
            }else if(e.Key==Key.B || e.Key==Key.G || e.Key==Key.L || e.Key==Key.V){
                if(!e.IsRepeat){
                    string k=e.Key==Key.B?"Original":e.Key==Key.G?"Slope":e.Key==Key.V?"Split":"LightBase";
                    Check(k,!On(k));Display(k);
                }
            }else if(e.Key==Key.F || e.Key==Key.T)ResetCamera(e.Key==Key.T);
            else if(e.Key==Key.R || e.Key==Key.X || e.Key==Key.N || e.Key==Key.I || e.Key==Key.C){
                if(!e.IsRepeat){
                    if(e.Key==Key.R)CycleRoute(Keyboard.Modifiers.HasFlag(ModifierKeys.Shift)?-1:1);
                    else if(e.Key==Key.X)Follow();
                    else if(e.Key==Key.C)CycleLayer();
                    else if(e.Key==Key.N)Ledge();
                    else Item();
                }
            }
            else if(e.Key==Key.W || e.Key==Key.A || e.Key==Key.S || e.Key==Key.D || e.Key==Key.Q || e.Key==Key.E){
                keys.Add(e.Key);flight.Start();
            }else return;
            e.Handled=true;
        };
        Window.PreviewKeyUp+=(o,e)=>{if(keys.Remove(e.Key) && keys.Count==0){flight.Stop();Paint();}};
        flight.Tick+=delegate{
            var c=View.Cam;var v=new V();
            if(keys.Contains(Key.W))v+=c.Forward;if(keys.Contains(Key.S))v-=c.Forward;
            if(keys.Contains(Key.D))v+=c.Right;if(keys.Contains(Key.A))v-=c.Right;
            if(keys.Contains(Key.Q))v.Y--;if(keys.Contains(Key.E))v.Y++;
            offset+=v.Unit*(Keyboard.IsKeyDown(Key.LeftShift)?88:30);Paint();
        };
        Window.Deactivated+=delegate{StopFlight();EndLevelDrag(true);};
        Window.Closed+=delegate{StopFlight();};
    }
    void StopFlight(){keys.Clear();flight.Stop();drag=null;}
    internal void Pick(Point q){
        V hit;int vertex;
        var source=On("Split") && q.X<host.ActualWidth*fraction && second!=null?second:View;
        int face=source.Pick(Room.Floor,(float)(q.X*source.Cam.W/host.ActualWidth),(float)(q.Y*source.Cam.H/host.ActualHeight),out hit,out vertex);
        if(face<0){Label("Status","No supported floor under this point. Try Top or Slope.");return;}
        var t=Room.Floor.Faces[face];V w;
        if(!t.Project(Room.Floor.Original,hit,out w))return;
        route=null;
        Focus("Ground   /   Face "+Room.SupportFaces[face],before=>new V(hit.X,
            t.Y(before?Room.Floor.Original:Room.Floor.Points,w),hit.Z),Math.Min(View.Cam.Distance,2400),View.Cam.Yaw,View.Cam.Pitch,true);
        inspection=true;inspected=t;
    }
    V PointOnBed(V p,bool before){return new V(p.X,Room.Bed(p,!before),p.Z);}
    internal void ResetCamera(bool top){
        if(Room==null)return;
        bool three=Room.Number==3;
        stepIndex=siteIndex=0;route=null;
        V p=new V(three?210:915,Room.Datum,three?1650:905);
        Check("Original",false);
        Focus(top?"Overhead":"Field view",b=>PointOnBed(p,b),top?(three?15800:11300):(three?5560:5010),
            top?0:(three?.09f:-.38f),top?1.555f:(three?.81f:.79f),false);
    }
    void Focus(string title,Func<bool,V> point,float distance,float yaw,float pitch,bool show){
        inspection=false;focus=title;target=point;marker=show;offset=new V();
        View.Cam.Distance=distance;View.Cam.Yaw=yaw;View.Cam.Pitch=pitch;
        host.Focus();UpdateRoute();Paint();
    }
    internal void Ledge(){
        int[] stops=Room.Number==3?new[]{374,376,372,369}:new[]{177,187,75,90,113};
        int j=stepIndex++%stops.Length;
        var ids=Room.Pairs.Single(i=>i[1]==stops[j]);int v=ids[1];
        V p=Room.Ground.Original[v];float rise=p.Y-Room.Ground.Original[ids[0]].Y;
        route=null;
        Focus((Room.Number==3?"Ledge ":"Bend ")+(j+1)+" / "+stops.Length+"    ·    Rise "+rise.ToString("0.0"),
            b=>b?p:Room.Ground.Points[v],1790,Room.Number==3?-.24f:j<2?1.37f:j==2?2.28f:2.97f,.43f,true);
    }
    internal void Item(){
        var g=Room.Items[siteIndex++%Room.Items.Length];route=null;
        float yaw=(float)Math.Atan2(g.Original.X-500,1500-g.Original.Z);
        Focus("Gathering site   /   "+g.Label,b=>b?g.Original:g.Position,1220,yaw,.77f,true);
    }
    void Paint(){
        if(queued || target==null || !host.IsLoaded)return;
        queued=true;
        Window.Dispatcher.BeginInvoke(new Action(()=>{
            queued=false;
            if(host.IsLoaded && host.ActualWidth>4 && host.ActualHeight>4)Render((int)host.ActualWidth,(int)host.ActualHeight);
        }),DispatcherPriority.Render);
    }
    internal void Render(int width,int height){
        if(Room==null || width<2 || height<2)return;
        bool split=On("Split"),original=On("Original") && !split;
        bool shade=On("LightBase") && !On("Slope");
        DrawFrame(View,"Image","Pins",width,height,original,shade && !split);
        if(split){
            if(second==null)second=new Renderer{HideSelection=true};
            DrawFrame(second,"Before","LeftPins",width,height,!shade,shade);
        }
        Clip(width,height);
        string current=Room.Percent+"% LEVEL";
        Label("SceneLabel","AREA 0"+Room.Number+"     /     "+(split?(shade?"BASE RGB    |    ADJUSTED":"ORIGINAL    |    "+current):
            original?"ORIGINAL":current+(shade?"     ·     BASE RGB":""))+(View.Grades?"     ·     SLOPE":""));
        Label("FocusLabel",focus);
        Label("Measure",View.Grades?String.Format("≤10°    {0:0.0}%     ·     0–3°   green      3–10°   teal / blue      10°+   amber / red",100*View.LowArea/Math.Max(1,View.GradeArea)):
            String.Format("Y    {0:0.0}  →  {1:0.0}      ·      Δ  {2:+0.0;-0.0;0}",target(true).Y,target(false).Y,target(false).Y-target(true).Y));
        Inspect();
    }
}
}
