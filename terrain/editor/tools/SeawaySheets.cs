using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
// Render contact sheets directly from the desktop viewport. These are
// comparisons of the decoded geometry, not screenshots taken in the game.
static class SeawaySheets {
    static readonly Brush Paper=Colour(14,23,34),Light=Colour(229,241,253),Dim=Colour(158,184,202),
        Blue=Colour(139,207,251),Mint=Colour(125,233,202);
    static SolidColorBrush Colour(byte r,byte g,byte b){return new SolidColorBrush(Color.FromRgb(r,g,b));}
    static void Text(DrawingContext dc,string value,int x,int y,double size,Brush ink,bool strong=false){
        var text=new FormattedText(value,CultureInfo.InvariantCulture,FlowDirection.LeftToRight,
            new Typeface(new FontFamily("Segoe UI"),FontStyles.Normal,strong?FontWeights.SemiBold:FontWeights.Normal,
            FontStretches.Normal),size,ink,1.0);
        dc.DrawText(text,new Point(x,y));
    }
    static void Write(Visual data,int w,int h,string path){
        var bitmap=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);bitmap.Render(data);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bitmap));
        using(var f=File.Open(path,FileMode.CreateNew))png.Save(f);
    }
    static void Frame(DrawingContext dc,SeawayPanel panel,int x,int y,int w,int h,bool before,bool slope,bool baseLight){
        panel.Find<ToggleButton>("Original").IsChecked=before;
        panel.Find<ToggleButton>("Slope").IsChecked=slope;
        panel.Find<ToggleButton>("LightBase").IsChecked=baseLight;
        panel.Render(w,h);
        var picture=panel.View.Bitmap.Clone();picture.Freeze();
        dc.DrawImage(picture,new Rect(x,y,w,h));
    }
    static void Compare(SeawayPanel panel,string folder){
        var r=panel.Room;bool three=r.Number==3;
        var canvas=new DrawingVisual();
        using(var ctx=canvas.RenderOpen()){
            ctx.DrawRectangle(Paper,null,new Rect(0,0,1620,1110));
            Text(ctx,"FROZEN SEAWAY     /     0"+r.Number+"     +     ENTRY FROM 0"+r.Anchor,34,24,16,Blue,true);
            Text(ctx,three?"Four ledges across the ice shelf":"The curved ledge above the passage",34,51,32,Light,true);
            Text(ctx,"TERRAIN EDITOR    0.9.0    /    OFFLINE VIEW",1243,30,16,Dim,true);
            Text(ctx,"Reference Y    "+r.Datum.ToString("N2"),1243,59,21,Mint,true);
            for(int i=0;i<2;i++){
                int x=34+786*i;bool before=i==0;
                Text(ctx,before?"ORIGINAL":"LEVELLED    /    ADAPTIVE SHADING",x,114,17,before?Dim:Mint,true);
                var cam=panel.View.Cam;
                if(three){
                    // Reframe the long room across the screen. Both views
                    // use the same focal length, azimuth and point on the floor.
                    cam.Distance=8460;cam.Yaw=-1.42f;cam.Pitch=.83f;
                }else{cam.Distance=5010;cam.Yaw=-.38f;cam.Pitch=.79f;}
                Frame(ctx,panel,x,148,766,436,before,false,false);
                cam.Distance=three?10740:8110;cam.Yaw=three?-1.57f:1.57f;cam.Pitch=1.53f;
                Frame(ctx,panel,x,649,766,356,before,true,false);
                string ratio=(100*panel.View.LowArea/panel.View.GradeArea).ToString("0.0")+"%";
                Text(ctx,"Slope at or below 10°",x,605,20,Light,true);
                Text(ctx,ratio,x+645,599,25,before?Dim:Mint,true);
            }
            Text(ctx,"SLOPE     /     Green   0–3°      ·      Blue   3–10°      ·      Amber to red   above 10°",34,1026,17,Blue,true);
            Text(ctx,"Projected area of the selected ground triangles, including terrain past the exits. Camera height follows the same local surface in both views.",34,1060,17,Dim);
        }
        Write(canvas,1620,1110,Path.Combine(folder,"Area0"+r.Number+".png"));
        panel.Find<ToggleButton>("Slope").IsChecked=false;panel.ResetCamera(false);
    }

    static void Routes(SeawayPanel panel,string folder){
        var r=panel.Room;
        int[] peers=r.Number==3?new[]{6,4,9,1,2}:new[]{3,7};
        const int width=1380,band=255,left=330,gw=504,gh=228;
        int height=146+band*peers.Length+66;
        var canvas=new DrawingVisual();
        using(var dc=canvas.RenderOpen()){
            dc.DrawRectangle(Paper,null,new Rect(0,0,width,height));
            Text(dc,"FROZEN SEAWAY    /    AREA 0"+r.Number+"    /    OFFLINE VIEW",28,18,16,Blue,true);
            Text(dc,"Passages and landings",28,44,32,Light,true);
            Text(dc,"Reference floor Y   "+r.Datum.ToString("N2"),1038,48,22,Mint,true);
            Text(dc,"LOCAL HEIGHTS",28,106,16,Dim,true);
            Text(dc,"ORIGINAL",left,106,16,Dim,true);
            Text(dc,"LEVELLED    /    ADAPTIVE SHADING",left+gw+14,106,16,Mint,true);
            var gold=Colour(255,205,87);
            for(int row=0;row<peers.Length;row++){
                int peer=peers[row];var path=r.Paths[peer];
                panel.Approach(peer,true);
                var cam=panel.View.Cam;
                cam.Pitch=path.Drop?.87f:.76f;
                cam.Distance=path.Drop?2650:2550;
                int y=141+band*row;
                string type=path.Drop?"Drop to ":"Walk to ";
                dc.DrawRoundedRectangle(Colour(26,40,55),null,new Rect(26,y,left-40,gh),9,9);
                Text(dc,type+"0"+peer,45,y+15,24,Light,true);
                Text(dc,path.Entry==null?"NO RETURN RECORD":"ARRIVAL   /   FROM 0"+peer,45,y+64,14,Mint,true);
                if(path.Entry!=null){
                    var g=path.Entry;
                    Text(dc,String.Format("{0:N1}   →   {1:N1}",g.Position.Y,r.Routes[g].Y),45,y+86,20,Light,true);
                }
                Text(dc,path.Drop?"FALL RIM   /   FLOOR":"TRIGGER EDGE   /   FLOOR",45,y+130,14,gold,true);
                Text(dc,String.Format("{0:N1}   →   {1:N1}",path.At(false).Y,path.At(true).Y),45,y+152,20,Light,true);
                float dy=r.Routes[path.Exit].Y-path.Exit.Position.Y;
                Text(dc,"Exit centre shift    "+dy.ToString("+0.0;-0.0;0"),45,y+193,16,Dim);
                for(int i=0;i<=1;i++){
                    int x=left+(gw+14)*i;
                    bool before=i==0;
                    Frame(dc,panel,x,y,gw,gh,before,false,false);
                    Action<V,Brush> draw=(p,ink)=>{
                        V projected=cam.Project(p);
                        var pt=new Point(x+projected.X*gw/cam.W,y+projected.Y*gh/cam.H);
                        if(projected.Z<=0 || pt.X<x+8 || pt.X>x+gw-8 || pt.Y<y+8 || pt.Y>y+gh-8)
                            throw new InvalidOperationException("Marker outside route view "+r.Number+" to "+peer);
                        dc.DrawEllipse(Colour(19,29,42),new Pen(Colour(19,29,42),6),pt,6,6);
                        dc.DrawEllipse(null,new Pen(ink,3),pt,6,6);
                    };
                    if(path.Entry!=null)draw(before?path.Entry.Position:r.Routes[path.Entry],Mint);
                    draw(path.At(!before),gold);
                }
            }
            int note=height-66;
            Text(dc,"Mint    Arrival",28,note,16,Mint,true);
            Text(dc,"Gold    Exit edge or rim",176,note,16,gold,true);
            Text(dc,"The view follows the floor. Markers show projected positions, including points behind visible scenery.",425,note,16,Dim);
            Text(dc,"Arrival height includes the original clearance. Drop triggers remain below the lip. Confirm each crossing and camera cut in game.",28,note+27,16,Dim);
        }
        Write(canvas,width,height,Path.Combine(folder,"Routes0"+r.Number+".png"));
        panel.Find<ToggleButton>("Original").IsChecked=false;
        panel.ResetCamera(false);
    }
    static void Desktop(SeawayPanel panel,string folder){
        var root=(Grid)panel.Window.Content;var host=panel.Find<Grid>("Host");
        const int w=1400,h=920;
        root.Measure(new Size(w,h));root.Arrange(new Rect(0,0,w,h));root.UpdateLayout();
        panel.Render((int)host.ActualWidth,(int)host.ActualHeight);root.UpdateLayout();
        Write(root,w,h,Path.Combine(folder,"Editor0"+panel.Room.Number+".png"));
    }
    static void LightSheet(SeawayPanel panel,string folder){
        var r=panel.Room;
        var canvas=new DrawingVisual();
        using(var ctx=canvas.RenderOpen()){
            ctx.DrawRectangle(Paper,null,new Rect(0,0,1620,672));
            Text(ctx,"AREA 0"+r.Number+"     /     SURFACE SHADING",34,22,16,Blue,true);
            Text(ctx,"Same terrain and camera",34,50,30,Light,true);
            Text(ctx,"ORIGINAL VERTEX COLOURS",34,110,17,Dim,true);
            Text(ctx,"ADJUSTED VERTEX COLOURS",820,110,17,Mint,true);
            Frame(ctx,panel,34,148,766,424,false,false,true);
            var old=(int[])panel.View.Pixels.Clone();var depth=(float[])panel.View.Depth.Clone();
            Frame(ctx,panel,820,148,766,424,false,false,false);
            Bin.Check(depth.SequenceEqual(panel.View.Depth) && !old.SequenceEqual(panel.View.Pixels),"Invalid lighting pair");
            var l=r.Model.Lighting;
            Text(ctx,String.Format("{0:N0} adjusted vertices     /     {1:N0} brighter     ·     {2:N0} darker",l.Changed,l.Brighter,l.Darker),
                34,592,19,Light,true);
            Text(ctx,"Editor preview of the fitted model. Scene lighting, weather and hardware blending still need an in-game check.",34,628,17,Dim);
        }
        Write(canvas,1620,672,Path.Combine(folder,"Shading0"+r.Number+".png"));
    }
    public static void Create(Source source,string root){
        var output=Path.Combine(root,"preview");
        Bin.Check(!Directory.Exists(output),"Preview folder exists");
        Directory.CreateDirectory(output);
        var owner=new Editor();owner.Load(source);
        var panel=new SeawayPanel(owner,new SeawayPlan{KeepSteppe=true});
        foreach(int n in SeawayPlan.Numbers){
            var room=new SeawayRoom(source,n);
            panel.Show(room);
            Compare(panel,output);LightSheet(panel,output);Routes(panel,output);
            if(n==9)panel.Approach(3,true);
            panel.Find<ToggleButton>("Split").IsChecked=n==9;
            panel.SetDivider(n==9?.39:.5);
            Desktop(panel,output);
            Console.WriteLine("Rendered comparison and interface for Area 0"+n);
        }
    }
}
}
