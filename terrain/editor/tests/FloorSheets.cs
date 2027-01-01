using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
// These private views are generated from the caller's own projects and data.
// They are excluded from the editor distribution.
sealed class FloorSheets {
    const int Ink=0xf0f5fb,Mint=0x7be5c3,Faint=0xafbfce,Canvas=0x111820,Panel=0x1b2734,Line=0x344454;
    static System.Windows.Media.Brush Paint(int color) {
        return new SolidColorBrush(Color.FromRgb((byte)(color>>16),(byte)(color>>8),(byte)color));
    }
    static void Text(DrawingContext d,string label,double x,double y,double size,int color=Ink,bool bold=false,bool right=false) {
        var text=new FormattedText(label,CultureInfo.InvariantCulture,FlowDirection.LeftToRight,
            new Typeface(bold?"Segoe UI Semibold":"Segoe UI"),size,Paint(color),1.0);
        d.DrawText(text,new Point(right?x-text.Width:x,y));
    }
    static void Box(DrawingContext d,double x,double y,double w,double h,int fill,double r=0) {
        d.DrawRoundedRectangle(Paint(fill),null,new Rect(x,y,w,h),r,r);
    }
    readonly string folder;
    readonly List<FloorMetrics> areas=new List<FloorMetrics>();
    readonly List<string> ids=new List<string>();
    readonly List<FloorMetrics.Spot> examples=new List<FloorMetrics.Spot>();
    readonly List<int> counts=new List<int>();
    public FloorSheets(string root) {
        folder=Path.Combine(root,"preview");Directory.CreateDirectory(folder);
    }
    void Write(string id,int width,int height,Action<DrawingContext> draw) {
        var art=new DrawingVisual();
        TextOptions.SetTextFormattingMode(art,TextFormattingMode.Display);
        using(var d=art.RenderOpen()) {
            Box(d,0,0,width,height,Canvas);draw(d);
        }
        var pixels=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        pixels.Render(art);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(pixels));
        using(var f=File.Create(Path.Combine(folder,id+".png")))png.Save(f);
    }
    static string Part(double value,double sum) {return (value/sum*100).ToString("0.0")+"%";}
    static string M(double value){return (value/1000000).ToString("0.00");}
    static void Key(DrawingContext d,int x,int y) {
        int[] upper={3,6,10,22,90};
        string[] key={"≤3°","3–6°","6–10°","10–22°",">22°"};
        for(int i=0;i<upper.Length;i++) {
            Box(d,x+98*i,y+6,15,15,Renderer.GradeColor(upper[i]),3);
            Text(d,key[i],x+98*i+22,y,17,Faint);
        }
    }
    static void Image(DrawingContext d,Scene w,FloorMetrics.Spot spot,bool before,bool slope,int x,int y,int width,int height) {
        var renderer=new Renderer{Before=before,Grades=slope,HideSelection=true,ShowGround=false,Wire=slope,Changes=!slope && !before};
        var camera=renderer.Cam;
        camera.Pivot=spot.Center;camera.Distance=slope?2530:2220;
        camera.Yaw=0;camera.Pitch=slope?(float)(Math.PI/2):.84f;
        renderer.Render(w,width*2,height*2);
        d.PushClip(new RectangleGeometry(new Rect(x,y,width,height),9,9));
        d.DrawImage(renderer.Bitmap,new Rect(x,y,width,height));
        if(slope) {
            Point center=new Point(x+width/2,y+height/2);
            d.DrawEllipse(null,new Pen(Paint(Canvas),5),center,10,10);
            d.DrawEllipse(null,new Pen(Paint(0xffffff),2.5),center,10,10);
        }
        d.Pop();
    }
    public void Make(Scene w) {
        string id=w.Area.Id.Substring(4);
        var spot=FloorMetrics.Spots(w)[0];var m=FloorMetrics.Measure(w);
        ids.Add(id);areas.Add(m);examples.Add(spot);counts.Add(w.Ground.Changes);
        Write("area-"+id,1440,1040,d=>{
            Text(d,"ANCESTRAL STEPPE    /    "+w.Area.Id.ToUpperInvariant(),42,22,17,Mint,true);
            Text(d,"Area "+id+"    ·    Combat floor",40,48,34,Ink,true);
            Text(d,"Ground ≤10° across the checked area",1396,22,17,Faint,false,true);
            Text(d,Part(m.Before.Under10,m.SurveyArea)+"  →  "+Part(m.After.Under10,m.SurveyArea),1398,49,31,Mint,true,true);
            Box(d,42,110,1356,1,Line);
            Text(d,"Local slope    /    Face "+spot.Face,42,126,20,Ink,true);
            Text(d,string.Format("{0:0.0}°   →   {1:0.0}°",spot.Before,spot.After),316,126,20,Mint,true);
            Key(d,912,126);
            for(int i=0;i<2;i++) {
                int x=42+i*687;
                Image(d,w,spot,i==0,true,x,170,669,378);
                Box(d,x+15,185,123,34,Canvas,5);
                Text(d,i==0?"ORIGINAL":"EDITED",x+30,191,15,i==0?Ink:Mint,true);
                Image(d,w,spot,i==0,false,x,620,669,294);
            }
            Text(d,"Textured model    /    Same camera in both views",42,567,20,Ink,true);
            Box(d,1082,575,14,14,0xffa338,3);Text(d,"Raised",1105,568,18,Faint);
            Box(d,1202,575,14,14,0x48bbff,3);Text(d,"Lowered",1225,568,18,Faint);
            Text(d,string.Format("Center    X {0:0.0}    Z {1:0.0}      /      {2} changed ground vertices    ·    {3} model vertices",spot.Center.X,spot.Center.Z,w.Ground.Changes,w.Surface.Changes),42,934,18,Ink,true);
            Text(d,"Bright faces touch screened vertices. The ring marks the first change found with N. Press G for slopes and X to compare.",42,969,17,Faint);
            Text(d,"OFFLINE   /   0.4.1",1399,970,15,Mint,true,true);
        });
    }
    public void Index() {
        var total=areas.Sum(m=>m.SurveyArea);
        var a=areas.Sum(m=>m.Before.Under10);var b=areas.Sum(m=>m.After.Under10);
        var c=areas.Sum(m=>m.Before.Under3);var e=areas.Sum(m=>m.After.Under3);
        Write("Overview",1380,868,d=>{
            Text(d,"MH4G  /  MH4U     ·     TERRAIN EDITOR     /     0.4.1",40,21,16,Mint,true);
            Text(d,"Ancestral Steppe    /    Combat floors",38,48,35,Ink,true);
            Text(d,"7 AREAS     /     OFFLINE GEOMETRY",1338,60,16,Faint,true,true);
            string[] labels={"Ground at or below 3°","Ground at or below 10°","Ground vertices changed"};
            string[] values={Part(c,total)+"  →  "+Part(e,total),Part(a,total)+"  →  "+Part(b,total),counts.Sum().ToString()};
            for(int i=0;i<3;i++) {
                int x=40+i*438;
                Box(d,x,117,422,102,Panel,8);
                Text(d,labels[i],x+24,131,18,Faint);
                Text(d,values[i],x+22,158,31,i==2?Ink:Mint,true);
            }
            Text(d,"Area",40,250,18,Ink,true);
            Text(d,"Share ≤10°",151,250,18,Ink,true);
            Box(d,410,256,14,14,0x7a92ac,3);Text(d,"Original",433,249,17,Faint);
            Box(d,550,256,14,14,Mint,3);Text(d,"Edited",573,249,17,Faint);
            Text(d,"Largest connected patch ≤10°",790,250,18,Ink,true);
            Text(d,"First change (N)",1337,250,18,Ink,true,true);
            for(int i=0;i<areas.Count;i++) {
                var m=areas[i];var spot=examples[i];int y=287+i*65;
                Box(d,40,y,1300,1,Line);
                Text(d,ids[i],43,y+14,23,Mint,true);
                double old=m.Before.Under10/m.SurveyArea,now=m.After.Under10/m.SurveyArea;
                Text(d,Part(old,1)+"  →  "+Part(now,1),151,y+16,20,Ink,true);
                Box(d,408,y+17,310,10,Panel,3);Box(d,408,y+33,310,10,Panel,3);
                Box(d,408,y+17,310*old,10,0x7a92ac,3);Box(d,408,y+33,310*now,10,Mint,3);
                Text(d,M(m.Before.Largest10)+"   →   "+M(m.After.Largest10)+" M units²",791,y+16,19,Ink);
                Text(d,string.Format("{0:0.0}°   →   {1:0.0}°",spot.Before,spot.After),1338,y+16,19,Ink,false,true);
            }
            Box(d,40,742,1300,1,Line);
            Text(d,"Shares use the same screened triangles before and after each edit. Totals are weighted by projected XZ area.",40,766,18,Ink);
            Text(d,"M denotes one million square game units. The angles describe geometry only. In-game movement still needs testing.",40,800,17,Faint);
        });
    }
}
}
