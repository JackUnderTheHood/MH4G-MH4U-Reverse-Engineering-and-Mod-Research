using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;

namespace Terrain {
sealed partial class Editor {
    Point ScreenPoint(V v) {
        return new Point(v.X*viewport.ActualWidth/View.Cam.W,v.Y*viewport.ActualHeight/View.Cam.H);
    }
    void Ring(V center,float radius,string color,bool limit,bool inner,V? end=null) {
        var mesh=World.Ground;
        var positions=View.Before?mesh.Original:mesh.Points;
        var line=new Polyline{Stroke=ColorOf(color),StrokeThickness=inner?1.25:2.0,StrokeLineJoin=PenLineJoin.Round};
        if(limit || inner)line.StrokeDashArray=limit?new DoubleCollection{4,4}:new DoubleCollection{3,3};
        V tip=end??center;
        bool corridor=center.DistanceXZ(tip)>2;
        double yaw=corridor?Math.Atan2(tip.Z-center.Z,tip.X-center.X)-Math.PI/2:0;
        for(int j=0;j<=(corridor?112:80);j++) {
            int k=corridor?Math.Min(j,40)+Math.Max(0,Math.Min(j-56,40)):j;
            double angle=yaw+k*(Math.PI/40);
            float along=j<56?Math.Min(1,(56-j)/16f):Math.Max(0,(j-96)/16f);
            V q=(corridor?center+(tip-center)*along:center)+new V((float)Math.Cos(angle)*radius,0,(float)Math.Sin(angle)*radius);
            V weights;
            int face=mesh.Closest(q,Math.Max(120,radius),out weights);
            if(face>=0)q.Y=mesh.Faces[face].Y(positions,weights);
            V pix=View.Cam.Project(q);
            if(pix.Z<=0)return;
            line.Points.Add(ScreenPoint(pix));
        }
        var shadow=new Polyline{Points=line.Points,Stroke=ColorOf(inner?"#70101D24":"#B2101E24"),
            StrokeThickness=inner?2.5:5.0,StrokeLineJoin=PenLineJoin.Round};
        if(!limit) {
            var fill=ColorOf(color);
            fill.Opacity=inner?0.09:0.075;
            line.Fill=fill;
        }
        hud.Children.Add(shadow);hud.Children.Add(line);
    }
    void Circle(Point p,double r,string fill,string border) {
        var circle=new Ellipse{Width=r*2,Height=r*2,Fill=ColorOf(fill),Stroke=ColorOf(border),StrokeThickness=1.6};
        Canvas.SetLeft(circle,p.X-r);Canvas.SetTop(circle,p.Y-r);hud.Children.Add(circle);
    }
    void Pin(V v,string name) {
        V pixel=View.Cam.Project(v);
        if(pixel.Z<=0)return;
        Point p=ScreenPoint(pixel);
        Circle(p,7,"#B7B4FF","#12102A");
        var text=new TextBlock{Text=name+"   "+v.Y.ToString("0.0"),Foreground=ColorOf("#E8EAFF"),FontSize=12,FontWeight=FontWeights.SemiBold};
        var label=new Border{Background=ColorOf("#EB201D3A"),CornerRadius=new CornerRadius(4),Padding=new Thickness(7,3,7,3),Child=text};
        Canvas.SetLeft(label,p.X+12);Canvas.SetTop(label,p.Y-28);hud.Children.Add(label);
    }
    void SlopeLine(V a,V b) {
        V p=View.Cam.Project(a),q=View.Cam.Project(b);
        if(p.Z<=0 || q.Z<=0)return;
        Point start=ScreenPoint(p),end=ScreenPoint(q);
        foreach(int size in new[]{5,2})
            hud.Children.Add(new Line{X1=start.X,Y1=start.Y,X2=end.X,Y2=end.Y,
                Stroke=ColorOf(size==5?"#99241C3B":"#E3DFFF"),StrokeThickness=size});
    }
    void BrushBadge(string label,string detail,string color) {
        var panel=new StackPanel();
        panel.Children.Add(new TextBlock{Text=label,FontWeight=FontWeights.SemiBold,Foreground=ColorOf(color)});
        panel.Children.Add(new TextBlock{Text=detail,Foreground=ColorOf("#DAE2EF"),FontSize=12,Margin=new Thickness(0,2,0,0)});
        var box=new Border{Child=panel,CornerRadius=new CornerRadius(6),Background=ColorOf("#EE0F1921"),Padding=new Thickness(12,7,12,8)};
        Canvas.SetRight(box,14);Canvas.SetTop(box,View.Grades?77:14);hud.Children.Add(box);
    }
    void DrawBrush(V live) {
        var b=painting?landscape.Stroke:Brush;
        string title="Raise / lower",color="#84FFE0";
        switch(b.Tool) {
            case Tool.Raise:if(painting)title="Raise";break;
            case Tool.Lower:title="Lower";color="#FFC28F";break;
            case Tool.Target:title=b.LevelLocked?"Level   Y "+b.Height.ToString("0.00"):"Sample level";color="#98E6FF";break;
            case Tool.Smooth:title=painting && landscape.Secondary?"Strong smooth":"Smooth";color="#BCEAFF";break;
            case Tool.Ramp:title="Slope";color="#D4C6FF";break;
            case Tool.Step:title="Step";color="#F3DEA6";break;
            case Tool.Soften:title="Ease step";color="#9AD9FF";break;
            case Tool.Protect:title="Mask";color="#FFABC0";break;
            case Tool.Release:title="Erase mask";break;
        }
        V a=live,z=live;
        int first=hover;
        bool blocked=!World.BrushSurface.Walkable(first) || (painting && landscape.Blocked);
        if(b.Tool==Tool.Ramp) {
            if(painting){a=landscape.Start.Point;first=landscape.Start.Face;z=landscape.Last.Point;}
            else if(landscape.SlopeEnd.HasValue)z=landscape.SlopeEnd.Value.Point;
            if(!painting && landscape.SlopeEnd.HasValue)
                blocked=World.BrushSurface.Trace(a,first,z,landscape.SlopeEnd.Value.Face)==null;
            if(a.DistanceXZ(z)>2) {
                title+="   "+((z.Y-a.Y)/a.DistanceXZ(z)).ToString("+0.0%;-0.0%;0%");
            }
        }
        var ids=World.BrushSurface.Footprint(a,z,first,b.Radius);
        bool mask=b.Tool==Tool.Protect || b.Tool==Tool.Release;
        int editable=0,clipped=0;
        foreach(int id in ids) {
            if(World.Border[id] || (!mask && World.Mask[id]))continue;
            if(b.Clip && !World.Rules.Allowed(id)){clipped++;continue;}
            editable++;
        }
        bool capped=painting && b.Clip && World.ReachedLimit;
        if(blocked || editable==0 || capped)color="#FFB38D";
        Ring(a,b.Radius,color,false,false,z);
        if(!mask && b.Tool!=Tool.Step) {
            float lo=0,hi=b.Radius;
            for(int i=0;i<10;i++) {
                float mid=(lo+hi)*0.5f;
                if(BrushSurface.Weight(mid,b.Radius,b.Falloff,false)>0.5f)lo=mid;else hi=mid;
            }
            Ring(a,lo,color,false,true,z);
        }
        foreach(int id in ids) {
            V p=World.Ground.Points[id];
            V pos=View.Cam.Project(p);
            if(pos.Z<=0)continue;
            bool locked=blocked || World.Border[id] || (b.Clip && !World.Rules.Allowed(id));
            float mix=BrushSurface.Weight(BrushSurface.Distance(p,a,z),b.Radius,b.Falloff,b.Tool==Tool.Step);
            Circle(ScreenPoint(pos),locked?3:3.5+mix*2.5,locked?"#5C6773":World.Mask[id]?"#FF7395":"#FAFFFF","#12232B");
        }
        if(b.Tool==Tool.Ramp) {
            SlopeLine(a,z);
            if(landscape.SlopeEnd.HasValue)Pin(landscape.SlopeEnd.Value.Point,"End");
            else if(painting)Pin(a,"Start");
        }
        var cursor=View.Cam.Project(live);
        if(cursor.Z>0)Circle(ScreenPoint(cursor),4.3,color,"#0B1B23");
        string status=blocked?"Disconnected or steep":capped?LimitCaption():editable==0?(clipped>0?"Try Free sculpt":ids.Count==0?"Increase radius or press V":"No unlocked vertices"):
            editable+(editable==1?" vertex":" vertices");
        if(painting && b.Tool!=Tool.Ramp && !mask)status+="    ΔY "+Signed(live.Y-point.Y);
        else status+="    R "+b.Radius.ToString("0");
        BrushBadge(title,status,color);
    }
}
}
