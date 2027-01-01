using System;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Shapes;

namespace Terrain {
sealed partial class SeawayPanel {
    readonly List<Tuple<int,bool,ToggleButton>> stops=new List<Tuple<int,bool,ToggleButton>>();
    static readonly string[] OverlayKey={"","g00-shell","w00-shell","cam"};
    static readonly string[] OverlayName={"Layers +","Floor shell","Wall shell","Camera"};
    int overlay;
    bool outgoing;
    internal void CycleLayer(){
        overlay=(overlay+1)%OverlayKey.Length;
        var button=Find<Button>("Layer");
        button.Content=OverlayName[overlay];
        button.Foreground=overlay==0?Brushes.White:overlay==1?Brushes.LightSteelBlue:
            overlay==2?Brushes.Khaki:Brushes.HotPink;
        Label("Status",overlay==0?"Extra collision layers hidden.":
            "Overlay   /   "+OverlayKey[overlay]+"      ·      C cycles through the two shells and camera collision.");
        host.Focus();Paint();
    }
    void Routes(){
        stops.Clear();
        var list=Find<StackPanel>("Routes");list.Children.Clear();
        foreach(var path in Room.Paths.Values.OrderBy(p=>p.Exit.Peer==Room.Anchor?0:p.Exit.Peer)){
            int peer=path.Exit.Peer;
            var row=new UniformGrid{Columns=path.Entry==null?1:2};
            foreach(bool away in new[]{false,true}){
                if(!away && path.Entry==null)continue;
                var button=new ToggleButton{
                    Padding=new Thickness(2,5,2,5),
                    Content=(away?(path.Drop?"Drop ":"To "):"From ")+peer.ToString("00"),
                    ToolTip=(!away && peer==Room.Anchor?"Floor reference. ":"")+
                        (away?(path.Drop?"Focus the drop rim.":"Focus the exit threshold."):"Look into the room from this entrance."),
                    Margin=new Thickness(0,0,away?0:4,4)
                };
                button.Click+=delegate{if(!working)Approach(peer,away);};
                stops.Add(Tuple.Create(peer,away,button));row.Children.Add(button);
            }
            list.Children.Add(row);
        }
    }
    internal void CycleRoute(int step){
        if(stops.Count==0)return;
        int i=stops.FindIndex(t=>t.Item3.IsChecked==true);
        if(i<0)i=step<0?0:-1;
        var stop=stops[(i+step+stops.Count)%stops.Count];
        Approach(stop.Item1,stop.Item2);
        stop.Item3.BringIntoView();
    }
    void Follow(){
        if(route==null || route.Exit.Peer!=(Room.Number==3?9:3))return;
        Select(route.Exit.Peer,Room.Number,outgoing);
    }
    internal void Approach(int peer,bool away){
        route=Room.Paths[peer];
        outgoing=away || route.Entry==null;
        V d=route.Direction*(outgoing?1:-1);
        float yaw=(float)Math.Atan2(d.X,-d.Z);
        if(route.Drop && outgoing){
            Focus("Drop rim   →   0"+peer,b=>route.At(!b),1890,yaw,.76f,true);
        }else if(outgoing){
            Focus("Exit   →   0"+peer,b=>route.At(!b),2060,yaw,.72f,true);
        }else{
            var gate=route.Entry;
            Focus("Entry   ←   0"+peer,b=>b?gate.Position:Room.Routes[gate],route.Drop?2150:1670,yaw,route.Drop?.84f:.49f,true);
        }
    }
    void UpdateRoute(){
        if(Room==null)return;
        foreach(var item in stops)item.Item3.IsChecked=route!=null && item.Item1==route.Exit.Peer && item.Item2==outgoing;
        var follow=Find<Button>("Follow");
        follow.Visibility=Visibility.Collapsed;
        if(route==null){
            Label("RouteInfo",Room.Number==3?"Two lower exits. Area 02 has no return gate here.":"Use the arrows or R to cycle routes.");
            return;
        }
        if(route.Exit.Peer==(Room.Number==3?9:3)){
            follow.Content="Other side    /    0"+route.Exit.Peer+"     X";
            follow.Visibility=Visibility.Visible;
        }
        Func<Landing,string> values=g=>g.Position.Y.ToString("0.0")+" → "+Room.Routes[g].Y.ToString("0.0");
        V edge=route.At(true);V hub=Room.Routes[route.Exit];
        string label=route.Entry==null?"":"Arrival Y\n"+values(route.Entry)+"\n\n";
        label+=(route.Drop?"Drop rim Y":"Threshold Y")+"\n"+route.At(false).Y.ToString("0.0")+" → "+edge.Y.ToString("0.0");
        label+="\n\nExit Y   /   centre\n"+values(route.Exit);
        label+="\n\n"+(route.Drop?"Fall to upper edge\n"+(edge.Y-hub.Y-route.Exit.HalfHeight).ToString("0.0"):
            "Vertical margin at lip\n"+(route.Exit.HalfHeight-Math.Abs(hub.Y-edge.Y)).ToString("0.0"));
        Label("RouteInfo",label);
    }

    // Mark the local landing and physical threshold. Do not draw a false
    // walkable lane to a cylinder centre off the map or across a chasm.
    void Guide(Renderer renderer,Canvas pins,int width,int height,bool original){
        var ice=Brushes.Aquamarine;var gold=Brushes.Gold;
        V lip=route.At(!original);
        Func<V,Point> project=p=>{
            var v=renderer.Cam.Project(p);
            if(v.Z<=0)return new Point(double.NaN,double.NaN);
            return new Point(v.X*width/renderer.Cam.W,v.Y*height/renderer.Cam.H);
        };
        Action<V,string,Brush,bool> pin=(p,name,tint,selected)=>{
            Point pt=project(p);
            if(double.IsNaN(pt.X) || pt.X<0 || pt.X>width || pt.Y<0 || pt.Y>height)return;
            double size=selected?16:11;
            var dot=new Ellipse{Width=size,Height=size,Stroke=tint,StrokeThickness=selected?3:2,Fill=Brushes.DarkSlateGray};
            Canvas.SetLeft(dot,pt.X-size/2);Canvas.SetTop(dot,pt.Y-size/2);
            pins.Children.Add(dot);
            var tag=new Border{Background=new SolidColorBrush(Color.FromArgb(224,13,23,33)),CornerRadius=new CornerRadius(4),
                Padding=new Thickness(6,3,6,3),Child=new TextBlock{Text=name,FontSize=11,Foreground=tint,FontWeight=FontWeights.SemiBold}};
            Canvas.SetLeft(tag,Math.Max(0,Math.Min(pt.X+12,width-85)));Canvas.SetTop(tag,pt.Y-11);pins.Children.Add(tag);
        };
        if(!route.Drop){
            var section=new Polyline{Stroke=gold,StrokeThickness=2,StrokeDashArray=new DoubleCollection{4,3}};
            for(int x=-100;x<=100;x+=10){
                float r=route.Exit.Radius;
                V p=route.Walk(r-(float)Math.Sqrt(r*r-x*x),x,!original);
                Point px=project(p);if(!double.IsNaN(px.X))section.Points.Add(px);
            }
            pins.Children.Add(section);
        }
        if(route.Entry!=null){
            V p=original?route.Entry.Position:Room.Routes[route.Entry];
            Point a=project(p),b=project(lip);
            if(!double.IsNaN(a.X+b.X)){
                var line=new Line{X1=a.X,Y1=a.Y,X2=b.X,Y2=b.Y,Stroke=ice,StrokeThickness=1.6,StrokeDashArray=new DoubleCollection{4,3}};
                pins.Children.Add(line);
            }
            pin(p,"IN  0"+route.Exit.Peer,ice,!outgoing);
        }
        pin(lip,(route.Drop?"RIM  ":"OUT  ")+"0"+route.Exit.Peer,gold,outgoing);
    }
}
}
