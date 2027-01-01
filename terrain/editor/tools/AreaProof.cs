using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.IO.Compression;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
// Off-screen WPF views of the exact default recipe, using the shipping renderer.
static partial class AreaProof {
    // Compare every rendered main MOD, accompanying model and collision
    // layer with the actual combined JPN ZIP, including packed normals.
    static Dictionary<string,Arc> packed;
    static void Confirm(AreaPreview preview){
        if(packed==null)return;
        var a=preview.Fit;
        var local=packed[a.Name];
        var shared=packed[AreaCatalog.Name(a.Stage,0)];
        int parts=0;
        foreach(var m in new[]{preview.After.Surface}.Concat(preview.After.AreaPieces)){
            var matches=new[]{local,shared}.SelectMany(arc=>arc.Entries.Where(e=>e.Id==m.Member.Id)
                    .Select(e=>arc.Raw(e))).ToArray();
            Bin.Check(matches.Length>0 && matches.All(x=>x.SequenceEqual(m.Bytes)),
                "Rendered MOD differs from ZIP in "+a.Name+" "+m.Member.Leaf);
            parts++;
        }
        Bin.Check(a.Physical.Count==5 && a.Physical.Values.All(c=>
            shared.Raw(shared.Entries.Single(e=>e.Id==c.Member.Id)).SequenceEqual(c.Bytes)),
            "Rendered collision differs from ZIP in "+a.Name);
        Console.WriteLine("Matched ZIP   "+a.Name+"   "+parts+" model instances and 5 collision layers");
    }
    static Brush Ink(int color){
        var b=new SolidColorBrush(Color.FromRgb((byte)(color>>16),(byte)(color>>8),(byte)color));b.Freeze();return b;
    }
    static void Label(DrawingContext g,int x,int y,string value,int size,int color,bool bold=false){
        var face=new Typeface(new FontFamily("Segoe UI"),FontStyles.Normal,bold?FontWeights.SemiBold:FontWeights.Normal,FontStretches.Normal);
        g.DrawText(new FormattedText(value,CultureInfo.InvariantCulture,FlowDirection.LeftToRight,face,size,Ink(color),1.0),new Point(x,y));
    }
    static void Save(string root,string name,DrawingVisual panel,int width,int height){
        var target=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        target.Render(panel);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(target));
        using(var f=File.Open(Path.Combine(root,name+".png"),FileMode.CreateNew))png.Save(f);
    }
    static BitmapSource Frame(AreaPreview room,int w,int h,bool grades,bool stock,bool day=false){
        var v=new Renderer{HideSelection=true,BaseLight=true,ShowGround=false};
        v.Grades=grades;v.GradeMask=day?room.DayFaces:stock?room.OldFaces:room.NewFaces;
        v.Before=stock;
        V before,after;
        var c=v.Cam;AreaPanel.FieldCamera(room,c,out before,out after);
        c.Pivot=stock && !day?before:after;
        if(grades){
            c.Pitch=1.56f;c.Yaw=0;c.Pivot=stock?room.OldCenter:room.NewCenter;
            c.Distance=room.Extent*1.09f;
        }
        v.Render(day?room.Day:stock?room.Before:room.After,w,h);
        return v.Bitmap;
    }
    static void Key(DrawingContext g,int x,int y){
        string[] names={"0–3°","3–6°","6–10°","10–22°",">22°"};
        int i=0;
        foreach(int a in new[]{2,5,8,18,25}){
            g.DrawRectangle(Ink(Renderer.GradeColor(a)),null,new Rect(x,y+5,13,13));
            Label(g,x+22,y,names[i++],16,0xc7d2d6);x+=93;
        }
    }
    static void Sheet(Source source,string root,int stage,int[] rooms,int index){
        const int w=500,h=272,space=18,sm=270;
        int[] x={32,32+w+space,32+2*(w+space),32+2*(w+space)+sm+space};
        int width=x[3]+sm+32, height=180+(h+65)*rooms.Length;
        var previews=new AreaPreview[rooms.Length];
        var image=new DrawingVisual();
        using(var g=image.RenderOpen()){
            g.DrawRectangle(Ink(0x10171f),null,new Rect(0,0,width,height));
            Label(g,32,21,"TERRAIN EDITOR     /     "+FlightExport.Revision+"     /     JPN     /     OFFLINE PREVIEW",16,0x8bcfba,true);
            Label(g,31,47,AreaCatalog.Stage(stage),32,0xf0f3f6,true);
            Key(g,x[2],56);
            var titles=new[]{"Original scene","Edited scene","Original floor slope","Edited floor slope"};
            for(int j=0;j<4;j++)Label(g,x[j],101,titles[j],19,j%2==1?0x71e5bf:0xe2e9ef,true);
            int y=139;
            int row=0;
            foreach(var n in rooms){
                Console.WriteLine("Preview "+stage+" / "+n);
                var q=previews[row++]=new AreaPreview(source,AreaChoice.Default(stage*100+n));
                Confirm(q);
                for(int j=0;j<4;j++){
                    int dx=j<2?w:sm;
                    g.DrawImage(Frame(q,dx,h,j>=2,j%2==0),new Rect(x[j],y,dx,h));
                }
                var a=q.Fit;
                Label(g,x[0],y+h+8,"Area "+n.ToString("00"),20,0xf6c580,true);
                Label(g,x[0]+110,y+h+10,a.Name+"    /    "+a.Items.Count(t=>t.Changed)+" of "+a.Items.Length+
                    " gathering records moved    /    "+a.Gates.Length+" routes checked",17,0xb1bfc8);
                string message=a.Stage==5?a.Footprint.Text(a.Number):a.Jump!=null?"One local jump lip":AreaFit.HasFlow(a.Code)?"Sand motion disabled in the contact test":
                    n==10?"Wider sandy basin":a.Code==1506?"Colour only":a.Code==1508?"Two footholds and a local colour lift":"";
                Label(g,x[2],y+h+10,message,17,0xa5d9ff,true);
                y+=h+65;
            }
            Label(g,32,height-36,"Static mesh preview only. Dynamic effects, transparency, game lighting and interactions need a field test.",15,0x92a4b0);
        }
        Save(root,AreaCatalog.Name(stage,0)+"-"+index,image,width,height);
        LightSheet(root,stage,index,previews,false);
    }
    internal static void Create(Source src,string root,string package=null,bool prior=false){
        if(package!=null){
            const string prefix="load/mods/000400000011D700/romfs/data/m";
            packed=new Dictionary<string,Arc>();
            using(var z=ZipFile.OpenRead(package)){
                foreach(var e in z.Entries.Where(k=>k.FullName.StartsWith(prefix,StringComparison.Ordinal))){
                    Bin.Check(e.Length>0 && e.Length<64*1024*1024,"Unexpected map size");
                    using(var file=e.Open())using(var mem=new MemoryStream()){
                        file.CopyTo(mem);
                        packed.Add(Path.GetFileNameWithoutExtension(e.Name),new Arc(mem.ToArray()));
                    }
                }
            }
            Bin.Check(packed.Count==38,"Use a JPN Azahar combined ZIP");
        }
        if(prior){
            Compare03(src,root);
            return;
        }
        foreach(int stage in AreaCatalog.Stages){
            var rooms=AreaCatalog.Rooms(stage);
            int size=rooms.Length>6?4:rooms.Length;
            for(int i=0;i<rooms.Length;i+=size)Sheet(src,root,stage,rooms.Skip(i).Take(size).ToArray(),i/size+1);
            if(stage==5){
                MountViews(src,root);
                continue;
            }
            LightSheet(root,stage,0,Review(stage).Select(c=>new AreaPreview(src,AreaChoice.Default(c.Code))).ToArray(),true);
        }
    }
}
}
