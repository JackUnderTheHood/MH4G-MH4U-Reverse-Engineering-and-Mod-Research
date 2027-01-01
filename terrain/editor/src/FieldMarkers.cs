using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;

namespace Terrain {
sealed partial class FieldPanel {
    // Positions stay on the projected records. Only the captions move.
    sealed class Pin {
        public int Id,Tint,Priority;
        public Point Anchor;
        public bool Before,DotOnly;
        public string Name;
        public Rect Box=Rect.Empty;
        public Border Tag;
    }
    readonly List<Pin> itemLabels=new List<Pin>();
    static readonly Vector[] directions={
        new Vector(0,-1),new Vector(1,0),new Vector(-1,0),new Vector(0,1),
        new Vector(1,-1),new Vector(-1,-1),new Vector(1,1),new Vector(-1,1),
        new Vector(.55,-1),new Vector(-.55,-1),new Vector(.55,1),new Vector(-.55,1),
        new Vector(1,-.56),new Vector(-1,-.56),new Vector(1,.56),new Vector(-1,.56)
    };
    static Rect PlacePin(Point center,Size size,Rect region,List<Rect> obstacles) {
        if(region.Width<size.Width || region.Height<size.Height)return Rect.Empty;
        for(int step=0;step<=70;step+=11)foreach(var dir in directions){
            double x=center.X+dir.X*(size.Width*.5+10+step)-size.Width*.5;
            double y=center.Y+dir.Y*(size.Height*.5+10+step)-size.Height*.5;
            var box=new Rect(x,y,size.Width,size.Height);
            if(!region.Contains(box))continue;
            var space=box;space.Inflate(3,3);
            bool occupied=false;
            foreach(var rect in obstacles)if(rect.IntersectsWith(space)){occupied=true;break;}
            if(occupied)continue;
            // Keep the connector visible when a label must sit beyond an adjacent dot.
            Vector path=new Point(box.X+box.Width/2,box.Y+box.Height/2)-center;
            int count=(int)Math.Ceiling(path.Length/4);
            for(int n=2;n<count && !occupied;n++){
                Point p=center+path*((double)n/count);
                if(box.Contains(p))break;
                foreach(var rect in obstacles)
                    if(!rect.Contains(center) && rect.Contains(p)){occupied=true;break;}
            }
            if(!occupied)return box;
        }
        // Omit a crowded label. The original dot and the site's list entry remain usable.
        return Rect.Empty;
    }
    void Markers(Canvas host,Canvas content,bool before) {
        bool split=On("Split");
        if(!split && before!=On("Original"))return;
        double w=fieldHost.ActualWidth,h=fieldHost.ActualHeight;
        double left=split && !before?w*fraction:0,right=split && before?w*fraction:w;
        var region=new Rect(left,0,right-left,h);
        var pins=new List<Pin>();
        if(On("ItemPins") && Layout.Gathering!=null){
            var g=Layout.Gathering;
            for(int i=0;i<g.Sites.Count;i++) {
                var p=g.Sites[i];var xy=ToScreen(before?p.Original:p.Position,before);
                if(!xy.HasValue || !region.Contains(xy.Value) || (split && before && xy.Value.X==right))continue;
                pins.Add(new Pin{Id=i,Before=before,Anchor=xy.Value,Name=p.Label,Priority=i==site?0:p.Review?1:3,
                    Tint=i==site?0xFFFFFF:p.Review?0xFFBD71:p.Changed?0x80EACA:0xCAD4E0});
            }
        }
        if(On("Pins"))foreach(var a in Layout.Gates.Where(q=>q.Arrival)){
            var at=ToScreen(Layout.LandingPosition(a,before),before);
            if(!at.HasValue || !region.Contains(at.Value) || (split && before && at.Value.X==right))continue;
            pins.Add(new Pin{Id=-1,Before=before,Anchor=at.Value,Name="From "+a.Peer.ToString("00"),Priority=2,Tint=0xBAE5FF});
        }
        ActorMarkers(pins,region,before);
        if(pins.Count==0 && site<0)return;
        var pane=new Canvas{Clip=new RectangleGeometry(region),Tag=before};
        host.Children.Add(pane);
        if(site>=0 && Layout.Gathering!=null && On("ItemPins"))DrawRange(pane,before);
        // Keep both sides of the divider's hit zone free, including its handle.
        var obstacles=new List<Rect>();
        if(split) {
            obstacles.Add(new Rect(w*fraction-16,0,32,h));
            obstacles.Add(new Rect(w*fraction-28,h*.5-15,56,30));
        }
        foreach(string name in new[]{"TitleCard","Scale"}){
            var border=Get<Border>(name);
            if(border.Visibility==Visibility.Collapsed)continue;
            border.Measure(new Size(w,h));
            var size=border.DesiredSize;
            obstacles.Add(new Rect(name=="Scale"?(w-size.Width)/2:0,name=="Scale"?h-size.Height:0,size.Width,size.Height));
        }
        if(!before)foreach(var b in content.Children.OfType<Border>())
            obstacles.Add(new Rect(new Point(Canvas.GetLeft(b),Canvas.GetTop(b)),b.DesiredSize));
        foreach(var pin in pins)obstacles.Add(new Rect(pin.Anchor.X-5,pin.Anchor.Y-5,10,10));
        region.Inflate(-4,-4);
        // Label the most crowded candidates first, leaving the rim available to outliers.
        foreach(var pin in pins.OrderBy(p=>p.Priority).ThenByDescending(p=>
            pins.Sum(q=>Math.Max(0,80-(p.Anchor-q.Anchor).Length)))){
            if(pin.Id<=-2)itemLabels.Add(pin);
            if(pin.DotOnly)continue;
            pin.Tag=MarkerLabel(pin.Name,pin.Tint);
            pin.Box=PlacePin(pin.Anchor,pin.Tag.DesiredSize,region,obstacles);
            if(pin.Box.IsEmpty)continue;
            obstacles.Add(pin.Box);
            var b=pin.Box;
            var line=new Line{X1=pin.Anchor.X,Y1=pin.Anchor.Y,X2=b.X+b.Width*.5,Y2=b.Y+b.Height*.5,
                Stroke=ColorOf(pin.Tint),StrokeThickness=1.3};
            pane.Children.Add(line);
            Vector path=new Point(line.X2,line.Y2)-pin.Anchor;
            int count=(int)Math.Ceiling(path.Length/6);
            for(int n=1;n<count;n++) {
                Point p=pin.Anchor+path*((double)n/count);
                if(b.Contains(p))break;
                obstacles.Add(new Rect(p.X-1.5,p.Y-1.5,3,3));
            }
            Canvas.SetLeft(pin.Tag,b.X);Canvas.SetTop(pin.Tag,b.Y);
            if(pin.Id>=0)itemLabels.Add(pin);
        }
        foreach(var pin in pins.OrderByDescending(p=>p.Priority)){
            var dot=pin.Id<0?(Shape)new Rectangle():new Ellipse();
            dot.Width=dot.Height=pin.Id<0 || pin.Id==site?11:9;
            dot.Fill=ColorOf(pin.Tint);dot.Stroke=ColorOf(0x182632);dot.StrokeThickness=1.5;
            Canvas.SetLeft(dot,pin.Anchor.X-dot.Width/2);Canvas.SetTop(dot,pin.Anchor.Y-dot.Height/2);
            pane.Children.Add(dot);
            if(!pin.Box.IsEmpty)pane.Children.Add(pin.Tag);
        }
    }
}
}
