using System;
using System.IO;
using System.Globalization;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class Locator {
    static SolidColorBrush Color(string hex){return new SolidColorBrush((Color)ColorConverter.ConvertFromString(hex));}
    static void Label(DrawingContext dc,double x,double y,string s,int size,string color,bool bold=false) {
        var face=new Typeface(new FontFamily("Segoe UI"),FontStyles.Normal,bold?FontWeights.SemiBold:FontWeights.Normal,FontStretches.Normal);
        dc.DrawText(new FormattedText(s,CultureInfo.InvariantCulture,FlowDirection.LeftToRight,face,size,Color(color),1.0),new Point(x,y));
    }
    static Point Place(Camera cam,V q) {V p=cam.Project(q);return new Point(24+p.X,100+p.Y);}
    static void Mark(DrawingContext dc,Point at,string caption,double width,bool active=false) {
        var accent=Color(active?"#80FFDA":"#F5F2DA");
        var dark=Color("#101B22");var shift=active?43:30;
        dc.DrawLine(new Pen(dark,5),at,new Point(at.X,at.Y-shift));
        dc.DrawLine(new Pen(accent,2),at,new Point(at.X,at.Y-shift));
        dc.DrawEllipse(accent,new Pen(dark,3),at,6,6);
        if(active)dc.DrawEllipse(null,new Pen(accent,2.5),at,23,23);
        dc.DrawRoundedRectangle(dark,null,new Rect(at.X-width/2,at.Y-shift-31,width,32),5,5);
        Label(dc,at.X-width/2+10,at.Y-shift-26,caption,15,active?"#80FFDA":"#F5F2DA",true);
    }
    static float Y(Mesh m,V q,bool after) {
        V weights;int face=m.Closest(q,180,out weights);
        if(face<0)throw new InvalidDataException("Profile misses the surface");
        return m.Faces[face].Y(after?m.Points:m.Original,weights);
    }
    public static void Create(Scene w,string file) {
        var view=new Renderer{ShowGround=false,Before=true};
        var cam=view.Cam;cam.Pivot=new V(0,0,0);cam.Yaw=0;cam.Pitch=1.56f;cam.Distance=7750;
        view.Render(w,1040,730);
        var visual=new DrawingVisual();
        using(var dc=visual.RenderOpen()) {
            dc.DrawRectangle(Color("#131C24"),null,new Rect(0,0,1088,1160));
            Label(dc,24,16,"m01   /   Area 01      •      Ground test site",29,"#EFF5FF",true);
            Label(dc,25,61,"Offline model view. Local +X points right and +Z points down. SIS arrivals are candidate landmarks.",16,"#AEC1D0");
            dc.DrawImage(view.Bitmap,new Rect(24,100,1040,730));
            var site=Place(cam,w.Center);
            var first=Place(cam,w.Markers[4]);
            var guide=new Pen(Color("#D3152933"),3){DashStyle=DashStyles.Dash};
            dc.DrawLine(guide,first,site);
            Mark(dc,first,"From 00",84);
            Mark(dc,Place(cam,w.Markers[5]),"From 02",84);
            Mark(dc,Place(cam,w.Markers[6]),"From 03",84);
            Mark(dc,site,"410   /   +30 Y",124,true);
            Label(dc,24,848,"Cross section through vertex 410",22,"#EFF5FF",true);
            Label(dc,24,883,"Z = -994.50    •    X = 329.20 to 829.20    •    Y scale exaggerated for comparison",15,"#AEC1D0");
            for(int j=0;j<4;j++) {
                double y=943+45*j;
                dc.DrawLine(new Pen(Color("#31424D"),1),new Point(82,y),new Point(1040,y));
                Label(dc,26,y-11,(-120-40*j).ToString(),14,"#AFC1D0");
            }
            for(int curve=0;curve<3;curve++) {
                var pen=new Pen(Color(new[]{"#BCD0E6","#71F4C5","#F9B767"}[curve]),curve==1?4:2.4);
                if(curve==2)pen.DashStyle=DashStyles.Dash;
                Point previous=new Point();
                for(int i=0;i<=500;i++) {
                    var q=w.Center+new V(i-250,0,0);
                    float y=Y(curve==2?(Mesh)w.Surface:w.Ground,q,curve!=0);
                    var p=new Point(82+i*958.0/500,943+(-120-y)*1.125);
                    if(i>0)dc.DrawLine(pen,previous,p);
                    previous=p;
                }
            }
            Label(dc,82,1106,"Original ground",16,"#BCD0E6",true);
            Label(dc,302,1106,"Edited ground",16,"#71F4C5",true);
            Label(dc,526,1106,"Edited model",16,"#F9B767",true);
            Label(dc,758,1106,"Y     -205.77   →   -175.77",16,"#EFF5FF",true);
        }
        var bmp=new RenderTargetBitmap(1088,1160,96,96,PixelFormats.Pbgra32);bmp.Render(visual);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bmp));
        using(var output=File.Create(file))png.Save(output);
    }
}
}
