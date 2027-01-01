using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class BuildLighting {
    [STAThread] static int Main(string[] args){
        if(args.Length==2 && args[1]=="controls")return FieldSheets.LightingResponse(args[0]);
        return FieldSheets.Lighting(args);
    }
}
static partial class FieldSheets {
    static IEnumerable<Tuple<string,Camera>> Shots(int n){
        if(n==6){
            yield return Tuple.Create("Pool and approaches",new Camera{Pivot=new V(1560,45,1070),Distance=7280,Pitch=.94f,Yaw=-.48f});
            yield return Tuple.Create("Lower paths",new Camera{Pivot=new V(1350,65,700),Distance=4950,Pitch=.78f,Yaw=.81f});
            yield break;
        }
        var names=n==4?new[]{"Deck","East step","West step"}:
            n==7?new[]{"West step","Court","South floor","East step"}:
            n==8?new[]{"West flat","Run-up","Lower field","Jump face"}:new[]{"Root","Clearing","Nest"};
        foreach(var name in names)yield return Tuple.Create(name,FieldDetail.For(n).Single(v=>v.Name==name).View());
    }
    // Both columns use the same edited geometry. Verify the final colour
    // stream against the ZIP before drawing either of them.
    static object LightingSheet(FieldLayout l,ZipArchive zip,string preview){
        var m=l.World.Surface;
        var bake=l.Lighting;
        string area=l.World.Area.Id;
        Bin.Check(bake!=null && bake.Changed>0 && bake.Colors.SequenceEqual(Read(zip,m.Member,area)),"Lighting archive read-back "+area);
        foreach(var c in l.Level.Physical.Values)
            Bin.Check(c.Bytes.SequenceEqual(Read(zip,c.Member,"m01")),"Collision read-back "+c.Member.Id);
        var field=new FieldPreview(l){TerrainOnly=false};
        var shots=Shots(l.Number).ToArray();
        var stats=new List<object>();
        var sheet=new DrawingVisual();
        int height=191+shots.Length*355;
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1320,height,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA "+area.Substring(4),32,18,18,Edited,true);
            Text(d,"0.8.0     /     JPN    1.2     /     EDITOR PREVIEW",1288,18,16,Sub,true,true);
            Text(d,l.Level.Name,30,43,33,Ink,true);
            Text(d,"BASE LIGHTING",32,103,16,Stock,true);
            Text(d,"AUTO LIGHTING",670,103,16,Edited,true);
            Text(d,bake.Changed.ToString("N0")+" adjusted vertices",1288,103,16,Sub,false,true);
            int y=137;
            foreach(var spot in shots){
                Box(d,32,y,1256,35,Panel);
                Text(d,spot.Item1,44,y+3,19,Ink,true);
                Renderer first=null;
                for(int i=0;i<2;i++){
                    var r=new Renderer{Field=field,Cam=spot.Item2,ShowGround=false,HideSelection=true,BaseLight=i==0};
                    r.Render(l.World,1236,600);
                    d.DrawImage(r.Bitmap,new Rect(32+638*i,y+35,618,300));
                    if(first==null){first=r;continue;}
                    Bin.Check(first.Depth.SequenceEqual(r.Depth),"Lighting moved a rendered surface in "+area);
                    int light=0,dark=0,changed=0;
                    for(int k=0;k<r.Pixels.Length;k++){
                        int old=first.Pixels[k],now=r.Pixels[k];
                        if(old==now)continue;
                        int delta=((now>>16)&255)+2*((now>>8)&255)+(now&255)-((old>>16)&255)-2*((old>>8)&255)-(old&255);
                        if(delta>0)light++;else if(delta<0)dark++;
                        changed++;
                    }
                    stats.Add(new{camera=spot.Item1,changed=changed,lighter=light,darker=dark});
                    Text(d,changed.ToString("N0")+" changed pixels at 1236 x 600",1274,y+7,14,Sub,false,true);
                }
                y+=355;
            }
            Text(d,"Same edited terrain and camera in both views. The editor estimates static light. Check the final appearance in the game.",32,y+4,16,Sub);
        }
        string name=area+"-lighting.png";
        var image=new RenderTargetBitmap(1320,height,96,96,PixelFormats.Pbgra32);image.Render(sheet);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(image));
        string path=Path.Combine(preview,name);
        using(var fs=new FileStream(path,FileMode.CreateNew))enc.Save(fs);
        return new {area=area,lighting=bake.Report(),image=name,sha256=Bin.Hash(File.ReadAllBytes(path)),shots=stats};
    }
    public static int Lighting(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            string dest=Path.GetFullPath(args[0]);
            var source=Source.Default(Profile.All[0]);Output.Guard(source,dest);
            Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Choose a fresh directory");
            var lib=new SourceLibrary();lib.Remember(source);
            var packs=new List<object>();var images=new List<object>();
            bool draft=args.Length>1 && args[1]=="draft";
            var cache=new Dictionary<string,FieldLayout>();
            foreach(var p in new[]{FieldProject.Adaptive(4,6,7,8,9),FieldProject.Adaptive(9)}.Take(draft?1:2)){
                foreach(bool luma in new[]{false,true}.Take(draft?1:2)){
                    string dir=Output.Fields(source,lib,p,dest,!draft,luma,null,cache);
                    Console.WriteLine("Read back   "+Path.GetFileName(dir));
                    packs.Add(new{pack=Path.GetFileName(dir),sha256=Bin.Hash(File.ReadAllBytes(Path.Combine(dir,"fields.json")))});
                    if(packs.Count!=1)continue;
                    string preview=Directory.CreateDirectory(Path.Combine(dest,"preview")).FullName;
                    var opened=FieldProject.Read(Path.Combine(dir,"Steppe.mhfield"));
                    using(var z=ZipFile.OpenRead(Directory.GetFiles(dir,"JPN-*.zip").Single())){
                        foreach(var row in opened.Areas.Where(q=>q.Include)){
                            var l=FieldLayout.Open(source,row);
                            images.Add(LightingSheet(l,z,preview));
                            Console.WriteLine("Matched cameras   "+row.Area+"   "+l.Lighting.Changed+" adjusted");
                        }
                    }
                }
            }
            var app=typeof(FieldLayout).Assembly;
            File.WriteAllText(Path.Combine(dest,"packs.json"),Bin.Json(new {version=app.GetName().Version.ToString(),
                editorSha256=Bin.Hash(File.ReadAllBytes(app.Location)),draft=draft,packs=packs,views=images}));
            Console.WriteLine("PASS   "+dest);return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
