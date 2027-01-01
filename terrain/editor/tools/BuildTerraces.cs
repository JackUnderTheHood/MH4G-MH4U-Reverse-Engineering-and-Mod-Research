using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class BuildTerraces {
    [STAThread] static int Main(string[] args){return FieldSheets.Terraces(args);}
}
static partial class FieldSheets {
    // Every comparison uses a fresh project read and the same camera as
    // the field panel. Refuse mismatches between a preview and the ZIP.
    static void Photo(DrawingVisual panel,string name,int w,int h){
        var image=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);image.Render(panel);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(image));
        using(var fs=new FileStream(name,FileMode.CreateNew))enc.Save(fs);
    }
    static void ReadPlate(ZipArchive zip,FieldLayout l){
        var level=l.Level;
        Bin.Check(level.Terraced && level.Physical.Count==5,"Missing terrace");
        foreach(var c in level.Physical.Values)
            Bin.Check(Read(zip,c.Member,"m01").SequenceEqual(c.Bytes),"Collision preview mismatch");
        Bin.Check(Read(zip,level.InfoMember,"m01").SequenceEqual(level.Info),"SIS preview mismatch");
        foreach(var mod in level.OutputModels)
            Bin.Check(Read(zip,mod.Key,l.World.Area.Id).SequenceEqual(mod.Value),"Model preview mismatch");
        if(l.Number==9 || (l.Number==4 && level.Trail))
            foreach(var piece in level.OutputModels.Where(kv=>kv.Key.Leaf.StartsWith("k0")))
                Bin.Check(Read(zip,piece.Key,"m01").SequenceEqual(piece.Value),"Local model copy mismatch");
        foreach(var rows in l.Gathering.Sites.GroupBy(s=>s.File)){
            var data=Read(zip,l.World.Shared.Find(FieldGathering.SetType,rows.Key),"m01");
            foreach(var s in rows)Bin.Check(V.Read(data,s.Offset-4).Equals(s.Position),"Items preview mismatch");
        }
    }
    static void GatesSheet(FieldLayout l,string dir){
        var f=new FieldPreview(l){TerrainOnly=false};
        var sheet=new DrawingVisual();
        int height=156+l.Gates.Count(a=>a.Arrival)*334;
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1260,height,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA "+l.Number.ToString("00")+"     /     ENTRANCES",32,16,18,Edited,true);
            Text(d,"JPN 1.2     /     TERRAIN EDITOR  0.7.8",1228,16,16,Quiet,true,true);
            Text(d,"Original",32,46,28,Ink,true);Text(d,l.Level.Name,640,46,28,Ink,true);
            int y=94;
            foreach(var a in l.Gates.Where(p=>p.Arrival)){
                for(int j=0;j<2;j++){
                    bool old=j==0;
                    var cam=FieldPanel.PortalCamera(l,a,old);
                    var r=new Renderer{Field=f,Cam=cam,ShowGround=false,Before=old,HideSelection=true};
                    r.Render(l.World,1176,632);
                    int x=32+608*j;
                    d.DrawImage(r.Bitmap,new Rect(x,y,588,316));
                    Box(d,x+13,y+13,88,34,Paper);
                    bool drop=l.Number==9 && a.Peer==5;
                    Text(d,drop?"05  /  "+(a.Tag==0?"A":"B"):"To "+a.Peer.ToString("00"),x+31,y+17,17,old?Stock:Edited,true);
                }
                y+=334;
            }
            Text(d,"The camera follows the floor. These editor previews omit native effects, transparency and lighting. Check both directions in game.",32,y+6,17,Sub);
        }
        Photo(sheet,Path.Combine(dir,l.World.Area.Id+"-entrances.png"),1260,height);
    }
    static Camera CopyCam(Camera c){
        return new Camera{Yaw=c.Yaw,Pitch=c.Pitch,Distance=c.Distance,Pivot=c.Pivot};
    }
    static void LedgeSheet(Source source,Dictionary<int,FieldLayout> layouts,string preview){
        // Use the verified JPN room meshes and the stock Area 02. Keep
        // pitch, eye height and projection fixed for every profile.
        var baseRoom=source.Areas.Single(a=>a.Id=="m01a02");
        var original=new FieldLayout(new Scene(source,baseRoom));
        var plots=new[]{
            new {Id=2,Name="Native bank",Label="REFERENCE"},
            new {Id=8,Name="Jump face",Label="CLEARING"},
            new {Id=4,Name="West step",Label="WEST BANK"},
            new {Id=4,Name="East step",Label="EAST BANK"},
            new {Id=7,Name="West step",Label="WEST LEDGE"},
            new {Id=7,Name="East step",Label="EAST LEDGE"},
            new {Id=4,Name="North lip",Label="NORTH EDGE"},
            new {Id=4,Name="South lip",Label="SOUTH EDGE"}
        };
        var sheet=new DrawingVisual();
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1320,1592,Paper);
            Text(d,"ANCESTRAL STEPPE     /     LEDGE PROFILES",32,18,18,Edited,true);
            Text(d,"JPN 1.2     /     TERRAIN EDITOR  0.7.8",1288,18,16,Quiet,true,true);
            Text(d,"Five low ledges and two bridge edges",30,43,33,Ink,true);
            Text(d,"The crest rises 100 units above the local ground. Each approach retains its own width and material.",32,94,19,Sub);
            for(int i=0;i<plots.Length;i++){
                var row=plots[i];
                var layout=i==0?original:layouts[row.Id];
                var spot=i==0?FieldDetail.Reference:FieldDetail.For(row.Id).Single(v=>v.Name==row.Name);
                var renderer=new Renderer{Field=new FieldPreview(layout){TerrainOnly=false},Cam=spot.View(),
                    ShowGround=false,HideSelection=true,Before=i==0};
                renderer.Render(layout.World,1236,600);
                int x=32+(i%2)*638,y=142+(i/2)*350;
                Box(d,x,y,618,35,Panel);
                Text(d,"AREA "+row.Id.ToString("00")+"     /     "+row.Label,x+12,y+5,16,Ink,true);
                Text(d,i==0?"ORIGINAL":"EDITED",x+605,y+6,15,i==0?Stock:Edited,true,true);
                d.DrawImage(renderer.Bitmap,new Rect(x,y+35,618,300));
            }
            Text(d,"Editor views from the low side. The jump action and landing still require a game test.",32,1544,17,Sub);
        }
        Photo(sheet,Path.Combine(preview,"steppe-ledges.png"),1320,1592);
    }
    static void DetailSheet(Source source,FieldProject current,FieldLayout layout,string dir){
        int room=layout.Number;
        if(!layout.Level.Refined)return;
        var legacy=current.Copy();legacy.Revision=room==9?"0.7.5":"0.7.7";legacy.Validate();
        var old=FieldLayout.Open(source,legacy.Areas.Single(q=>q.Area==layout.World.Area.Id));
        var earlier=new FieldPreview(old){TerrainOnly=false};
        var latest=new FieldPreview(layout){TerrainOnly=false};
        var views=FieldDetail.For(room).Where(v=>room==4 ||
            room==7 && (v.Name.EndsWith("step") || v.Name=="Court" || v.Name=="South floor") ||
            room==8 && (v.Name=="Run-up" || v.Name=="Jump face" || v.Name=="West flat" || v.Name=="Lower field") ||
            room==9 && (v.Name=="Root" || v.Name=="Foot" || v.Name=="Nest")).ToArray();
        Bin.Check(views.Length==(room==4?6:room==9?3:4),"Incomplete detail sheet");
        var title=room==9?"The rooted vine and the nest":room==4?"Jump from either side of the bridge":room==7?"Ground shading on the raised court":"Ground shading across the low meadow";
        int height=191+views.Length*355;
        var sheet=new DrawingVisual();
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1320,height,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA "+room.ToString("00"),32,18,18,Edited,true);
            Text(d,"JPN 1.2     /     EDITOR PREVIEW",1288,18,16,Quiet,true,true);
            Text(d,title,30,43,33,Ink,true);
            Text(d,legacy.Revision+"    /    PREVIOUS",32,103,16,Stock,true);
            Text(d,"0.7.8    /    CURRENT",670,103,16,Edited,true);
            int y=137;
            foreach(var spot in views){
                Box(d,32,y,1256,35,Panel);
                Text(d,spot.Caption,44,y+3,19,Ink,true);
                Text(d,"VIEW    /    "+spot.Name.ToUpperInvariant(),1274,y+7,14,Sub,true,true);
                for(int i=0;i<2;i++){
                    var r=new Renderer{Field=i==0?earlier:latest,Cam=spot.View(),ShowGround=false,HideSelection=true};
                    r.Render(i==0?old.World:layout.World,1236,600);
                    d.DrawImage(r.Bitmap,new Rect(32+638*i,y+35,618,300));
                }
                y+=355;
            }
            Text(d,room==4?"Two 100-unit drops flank a level deck. Both ends have sloped approaches. Test the jumps in the game.":
                "Matched editor cameras. Vertex colours approximate surface lighting. Native shadows and effects can differ.",32,y+4,16,Sub);
        }
        Photo(sheet,Path.Combine(dir,layout.World.Area.Id+"-changes.png"),1320,height);
    }
    static void Views(FieldPanel ui,string dir){
        var l=ui.Layout;string name=Path.Combine(dir,l.World.Area.Id);
        var grid=(Grid)ui.Window.Content;
        var size=new Size(1440,900);
        Action<string> capture=kind=>{
            grid.Measure(size);grid.Arrange(new Rect(size));grid.UpdateLayout();
            ui.Paint();grid.UpdateLayout();
            var image=new RenderTargetBitmap(1440,900,96,96,PixelFormats.Pbgra32);image.Render(grid);
            var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(image));
            using(var fs=new FileStream(name+"-"+kind+".png",FileMode.CreateNew))enc.Save(fs);
        };
        ui.Get<ToggleButton>("Split").IsChecked=false;
        ui.Get<ToggleButton>("Original").IsChecked=false;
        ui.Get<ToggleButton>("ItemPins").IsChecked=false;
        ui.Get<ToggleButton>("Cutaway").IsChecked=true;
        ui.Get<ToggleButton>("Local").IsChecked=true;
        ui.Frame(false);capture("editor");
        var sheet=new DrawingVisual();
        string caption=l.Number==4?"Across the bridge":l.Number==6?"Approaches from 05 and 08":
            l.Number==7?"The climb to 05":l.Number==9?"The clearing beside the nest":"The meadow below the 07 ridge";
        string detail=l.Number==4?"Bridge, channel and approaches":l.Number==6?"The pool and the two lower trails":
            l.Number==7?"North wall and its landing":l.Number==9?"The climb toward Area 04":"One short step near the center";
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1440,1068,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA "+l.Number.ToString("00")+"     /     JPN 1.2",36,16,18,Edited,true);
            Text(d,"TERRAIN EDITOR  0.7.8",1404,16,17,Sub,true,true);
            Text(d,caption,35,47,34,Ink,true);
            for(int k=0;k<2;k++){
                if(k==1){
                    Text(d,detail,36,520,22,Ink,true);
                    ui.Get<Button>("Hotspot").RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                }
                ui.Get<ToggleButton>("Split").IsChecked=true;ui.Paint();
                foreach(bool old in new[]{true,false}){
                    int x=old?36:728,y=k==0?111:568;
                    var c=CopyCam((old?ui.OriginalView:ui.Edited).Cam);
                    var r=new Renderer{Field=ui.Preview,Cam=c,Before=old,ShowGround=false,HideSelection=true};
                    r.Render(l.World,1352,786);
                    d.DrawImage(r.Bitmap,new Rect(x,y,676,393));
                    Box(d,x+14,y+14,old?118:96,34,Paper);
                    Text(d,old?"ORIGINAL":"EDITED",x+28,y+19,17,old?Stock:Edited,true);
                }
            }
            Text(d,l.Gathering.Changed+" of "+l.Gathering.Sites.Count+" gathering records shifted vertically. The original XZ and reward tables are retained.",36,983,19,Edited);
            Text(d,"Editor previews with matched cameras. Lighting and vertex colours are approximate. Native movement and item activation require a game trial.",36,1019,17,Sub);
        }
        Photo(sheet,name+"-comparison.png",1440,1068);
        ui.Get<ToggleButton>("Split").IsChecked=false;ui.Get<ToggleButton>("ItemPins").IsChecked=true;
        ui.Frame(true);capture("sites");
        GatesSheet(l,dir);
        if(!ui.Choice.Monsters)return;
        ui.Get<ToggleButton>("ItemPins").IsChecked=false;
        ui.Get<ToggleButton>("Split").IsChecked=true;
        var list=ui.Get<ComboBox>("ActorList");
        var filter=ui.Get<ComboBox>("ActorFilter");
        string actor=l.Number==7?"Seltas ":l.Number==4?"Rathalos ":l.Number==6?"Gargwa ":l.Number==9?"Jaggi ":"Tigrex ";
        filter.SelectedIndex=l.Number==7?3:l.Number==6 || l.Number==9?1:0;
        list.SelectedIndex=Enumerable.Range(0,list.Items.Count).First(i=>list.Items[i].ToString().StartsWith(actor));
        var shown=ui.Get<TextBlock>("ActorDetail");
        Bin.Check(shown.Text.Contains("EM "),"Actor inspector unavailable");
        shown.UpdateLayout();shown.BringIntoView();
        capture("placements");
        ui.Get<ToggleButton>("Split").IsChecked=false;
        ui.Get<ToggleButton>("ActorPins").IsChecked=false;
        ui.Frame(false);
    }
    public static int Terraces(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            string dest=Path.GetFullPath(args[0]);
            var source=Source.Default(Profile.All[0]);Output.Guard(source,dest);
            Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Choose an unused output directory");
            var lib=new SourceLibrary();lib.Remember(source);
            var all=FieldProject.Terraces(4,6,7,8,9);
            var packs=new List<object>();
            bool draft=args.Length>1 && args[1]=="draft";
            var recipes=new[]{all,FieldProject.Terraces(9)};
            var cache=new Dictionary<string,FieldLayout>();
            foreach(var p in recipes.Take(draft?1:recipes.Length)){
                foreach(bool luma in new[]{false,true}.Take(draft?1:2)){
                    string folder=Output.Fields(source,lib,p,dest,!draft,luma,null,cache);
                    string name=Path.GetFileName(folder);
                    Console.WriteLine("Read back   "+name);
                    packs.Add(new{pack=name,sha256=Bin.Hash(File.ReadAllBytes(Path.Combine(folder,"fields.json")))});
                    if(packs.Count!=1)continue;
                    string preview=Directory.CreateDirectory(Path.Combine(dest,"preview")).FullName;
                    var opened=FieldProject.Read(Path.Combine(folder,"Steppe.mhfield"));
                    var e=new Editor();e.Load(source);var ui=new FieldPanel(e,opened);
                    var layouts=new Dictionary<int,FieldLayout>();
                    using(var z=ZipFile.OpenRead(Directory.GetFiles(folder,"JPN-*.zip").Single())){
                        foreach(var row in opened.Areas.Where(q=>q.Include)){
                            var l=FieldLayout.Open(source,row);ReadPlate(z,l);layouts.Add(l.Number,l);
                            ui.Choice=row;ui.ShowLayout(l,true);
                            Views(ui,preview);
                            DetailSheet(source,opened,l,preview);
                            if(l.Number==9)VineViews(l,dest);
                            Console.WriteLine("Verified preview    "+row.Area+"   "+ui.Stats.After.ToString("0.0")+"%");
                        }
                        LedgeSheet(source,layouts,preview);
                    }
                }
            }
            var assembly=typeof(FieldLayout).Assembly;
            File.WriteAllText(Path.Combine(dest,"packs.json"),Bin.Json(new {version=assembly.GetName().Version.ToString(),
                editorSha256=Bin.Hash(File.ReadAllBytes(assembly.Location)),draft=draft,packs=packs}));
            Console.WriteLine("PASS   "+dest);return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
