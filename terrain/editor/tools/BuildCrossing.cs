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
static class BuildCrossing {
    [STAThread] static int Main(string[] args){return FieldSheets.Crossing(args);}
}

static partial class FieldSheets {
    static FieldLayout CrossingView(Source source,string folder,bool raised){
        var saved=FieldProject.Read(Path.Combine(folder,"Steppe.mhfield"));
        var row=saved.Areas.Single(q=>q.Include && q.Area=="m01a04");
        Bin.Check(row.RaisedBridge==raised && row.Light.Enabled==raised,"Unexpected comparison plan");
        var l=FieldLayout.Open(source,row);
        using(var zip=ZipFile.OpenRead(Directory.GetFiles(folder,"JPN-*.zip").Single())){
            foreach(var c in l.Level.Physical.Values)
                Bin.Check(c.Bytes.SequenceEqual(Read(zip,c.Member,"m01")),"Collision read-back "+c.Member.Id);
            if(raised)foreach(var kv in l.Level.Span.Scripts){
                foreach(string arc in new[]{"m01","m01a04"})
                    Bin.Check(kv.Value.SequenceEqual(Read(zip,kv.Key,arc)),"Bridge scene read-back "+arc+" "+kv.Key.Id);
            }
            foreach(var kv in l.Level.OutputModels){
                bool main=kv.Key.Leaf=="m01a04d";
                var model=raised && main?l.Lighting.Colors:kv.Value;
                Bin.Check(model.SequenceEqual(Read(zip,kv.Key,"m01a04")),"Local model read-back "+kv.Key.Id);
                if(!main)Bin.Check(model.SequenceEqual(Read(zip,kv.Key,"m01")),"Shared model read-back "+kv.Key.Id);
            }
        }
        return l;
    }

    static object CrossingSheet(FieldLayout before,FieldLayout after,string dest,bool road){
        var photos=road?new[]{"02 road","02 gate","02 landing"}:new[]{"Side","West ramp","East end","Channel","East rock","North path"};
        var fields=new[]{new FieldPreview(before){TerrainOnly=false},new FieldPreview(after){TerrainOnly=false}};
        var stats=new List<object>();
        var sheet=new DrawingVisual();
        int height=191+photos.Length*355;
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1320,height,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA 04",32,18,18,Edited,true);
            Text(d,"0.8.1     /     JPN    1.2     /     EDITOR PREVIEW",1288,18,16,Sub,true,true);
            Text(d,road?"A level approach to Area 02":"The raised bridge and the river bed",30,43,33,Ink,true);
            Text(d,"0.7.8    /    PREVIOUS",32,103,16,Stock,true);
            Text(d,"0.8.1    /    NATIVE BRIDGE PROFILE",670,103,16,Edited,true);
            int y=137;
            foreach(string name in photos){
                var shot=FieldDetail.For(4,true).Single(v=>v.Name==name);
                int shift=name=="02 gate"?-1017:name=="02 road"?-26:name=="02 landing"?-601:0;
                Box(d,32,y,1256,35,Panel);
                Text(d,shot.Caption,44,y+3,19,Ink,true);
                if(shift!=0)Text(d,"Camera follows the ground",1274,y+7,14,Sub,false,true);
                Renderer first=null;
                for(int i=0;i<2;i++){
                    var cam=shot.View();
                    if(i==0)cam.Pivot+=new V(0,shift,0);
                    var r=new Renderer{Field=fields[i],Cam=cam,ShowGround=false,HideSelection=true};
                    r.Render(i==0?before.World:after.World,1236,600);
                    d.DrawImage(r.Bitmap,new Rect(32+638*i,y+35,618,300));
                    if(first==null){first=r;continue;}
                    int diff=0;
                    for(int k=0;k<r.Pixels.Length;k++)if(first.Pixels[k]!=r.Pixels[k])diff++;
                    Bin.Check(diff>0,"No change visible in "+name);
                    stats.Add(new{camera=name,oldCameraShift=shift,changed=diff});
                }
                y+=355;
            }
            Text(d,"Both views use the same heading and lens. The desktop renderer estimates the scene. Check the final result in the game.",32,y+4,16,Sub);
        }
        string image=road?"m01a04-entrance.png":"m01a04-crossing.png";
        var bitmap=new RenderTargetBitmap(1320,height,96,96,PixelFormats.Pbgra32);
        bitmap.Render(sheet);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bitmap));
        string path=Path.Combine(dest,image);
        using(var fs=new FileStream(path,FileMode.CreateNew))enc.Save(fs);
        return new {image=image,sha256=Bin.Hash(File.ReadAllBytes(path)),shots=stats};
    }

    static object StateSheet(FieldLayout after,string dest){
        var sheet=new DrawingVisual();
        var field=new FieldPreview(after){TerrainOnly=false};
        var shots=new List<object>();
        var photo=FieldDetail.For(4,true).Single(v=>v.Name=="Spans");
        string[] titles={"Both spans intact","West span down","East span down","Both spans down"};
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1480,1032,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA 04",32,18,18,Edited,true);
            Text(d,"0.8.1    /    JPN    1.2    /    EDITOR PREVIEW",1448,18,16,Sub,true,true);
            Text(d,"Two spans above a level river bed",30,44,34,Ink,true);
            var seen=new List<int[]>();
            for(int i=0;i<4;i++){
                field.WestUp=(i&1)==0;field.EastUp=(i&2)==0;
                var r=new Renderer{Field=field,Cam=photo.View(),HideSelection=true,ShowGround=false};
                r.Render(after.World,1396,764);
                int x=32+718*(i%2),y=112+442*(i/2);
                Box(d,x,y,698,40,Panel);
                Text(d,titles[i],x+13,y+5,20,Ink,true);
                d.DrawImage(r.Bitmap,new Rect(x,y+40,698,382));
                var changes=seen.Select(p=>p.Zip(r.Pixels,(a,b)=>a!=b).Count(v=>v)).ToArray();
                Bin.Check(changes.All(n=>n>2500),"Obscured panel in "+titles[i]);
                seen.Add(r.Pixels.ToArray());
                shots.Add(new{camera=photo.Name,name=titles[i],west=field.WestUp,east=field.EastUp,changed=changes});
            }
            Text(d,"The span switches illustrate possible collision states. They do not predict damage thresholds or the timing of a collapse.",32,988,17,Sub);
        }
        string image="m01a04-states.png";
        var bitmap=new RenderTargetBitmap(1480,1032,96,96,PixelFormats.Pbgra32);
        bitmap.Render(sheet);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bitmap));
        string path=Path.Combine(dest,image);
        using(var fs=new FileStream(path,FileMode.CreateNew))enc.Save(fs);
        return new{image=image,sha256=Bin.Hash(File.ReadAllBytes(path)),shots=shots};
    }
    public static int Crossing(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            string dest=Path.GetFullPath(args[0]),baseline=Path.GetFullPath(args[1]);
            var source=Source.Default(Profile.All[0]);Output.Guard(source,dest);
            Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Choose a fresh directory");
            var lib=new SourceLibrary();lib.Remember(source);
            var packs=new List<object>();var images=new List<object>();
            bool draft=args.Length>2 && args[2]=="draft";
            // Upgrade the actual earlier plan. Match the rest of its rooms
            // exactly. Offer a full lighting plan and a clean-base option too.
            var focused=FieldProject.Read(Path.Combine(baseline,"Steppe.mhfield"));
            Bin.Check(focused.Revision=="0.7.8" && focused.Format=="MH4T/field/1","Use the previous deck for comparison");
            focused.UpgradeTerraces();
            focused.SetLight(focused.Areas.Single(q=>q.Area=="m01a04"),LightOptions.Default);
            var cache=new Dictionary<string,FieldLayout>();
            foreach(var p in new[]{focused,FieldProject.Adaptive(4,6,7,8,9),FieldProject.Adaptive(4)}.Take(draft?1:3)){
                foreach(bool luma in new[]{false,true}.Take(draft?1:2)){
                    string dir=Output.Fields(source,lib,p,dest,!draft,luma,null,cache);
                    Console.WriteLine("Read back   "+Path.GetFileName(dir));
                    packs.Add(new{pack=Path.GetFileName(dir),sha256=Bin.Hash(File.ReadAllBytes(Path.Combine(dir,"fields.json")))});
                    if(packs.Count!=1)continue;
                    string preview=Directory.CreateDirectory(Path.Combine(dest,"preview")).FullName;
                    var before=CrossingView(source,baseline,false);
                    var after=CrossingView(source,dir,true);
                    foreach(bool road in new[]{false,true})images.Add(CrossingSheet(before,after,preview,road));
                    images.Add(StateSheet(after,preview));
                    Console.WriteLine("Checked Area 04 and both bridge panels. Adjusted vertices   "+after.Lighting.Changed);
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
