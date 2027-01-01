using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static partial class Tests {
    static int checks;
    static void Require(bool ok,string name) {
        if(!ok)throw new Exception("FAILED "+name);
        checks++;
    }
    static void Fails(Action act,string name) {
        try {act();}catch(InvalidDataException){checks++;return;}
        throw new Exception("Unexpected acceptance: "+name);
    }
    static void Screen(Editor editor,string file,int width,int height) {
        var grid=(Grid)editor.Window.Content;
        grid.Measure(new Size(width,height));grid.Arrange(new Rect(0,0,width,height));grid.UpdateLayout();editor.Render();grid.UpdateLayout();
        var bitmap=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        bitmap.Render(grid);var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bitmap));
        using(var f=File.Create(file))png.Save(f);
    }
    static void Press(Editor e,string name) {
        e.UI<Button>(name).RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
    }
    static void UI(string root,Scene w) {
        var e=new Editor();e.Start(null);
        Screen(e,Path.Combine(root,"editor.png"),1450,900);
        Require(e.World.Area.Id=="m01a01" && e.World.Writable,"default trial");
        Press(e,"Locate");
        V q;int i;
        var c=e.View.Cam;
        int f=e.View.Pick(e.World.Ground,c.W/2f,c.H/2f,out q,out i);
        Require(f>=0 && i==410 && (q-w.Center).Length<0.1,"pick vertex at center");
        SliderValue(e,0,245);
        e.World.Begin(f,q);e.World.Dab(e.Brush,q,f);e.World.Dab(e.Brush,q,f);e.World.Finish();
        Require(e.World.Undo.Count==1 && Math.Abs(e.World.Ground.Points[410].Y-w.Center.Y-30)<0.02,"single drag history");
        Require(CheckResult.Run(e.World).Ok,"screen-space brush candidate");
        Press(e,"Undo");Require(e.World.Ground.Changes==0 && e.World.Surface.Changes==0,"UI undo");
        Press(e,"Redo");Require(e.World.Ground.Changes!=0,"UI redo");
        Press(e,"Reset");Press(e,"Example");
        Require(e.World.Ground.Points.SequenceEqual(w.Ground.Points),"example button");
        e.View.ShowGround=true;e.UI<CheckBox>("Ground").IsChecked=true;
        Screen(e,Path.Combine(root,"trial.png"),1450,900);
        e.View.Before=true;e.View.Render(e.World,800,600);int[] old=(int[])e.View.Pixels.Clone();
        e.View.Before=false;e.View.Render(e.World,800,600);
        int diff=old.Where((v,k)=>v!=e.View.Pixels[k]).Count();
        Require(diff>500,"before and after raster");
        e.View.Normals=true;e.View.Wire=true;e.View.Visual=false;e.View.Extra.Add("g00-shell");
        e.View.Render(e.World,680,510);
        Require(e.View.Depth.Any(d=>d>0),"collision-only viewport");
        Console.WriteLine("UI center pick {0} face {1}, vertex {2}. Changed preview pixels {3}",q,f,i,diff);
    }
    static void BrushTests(Scene w) {
        int f=w.AnchorFace;
        var s=new BrushSettings{Tool=Tool.Protect};w.Begin(f,w.Center);w.Dab(s,w.Center,f);w.Finish();
        Require(w.Mask[410],"mask paint");
        s.Tool=Tool.Raise;w.Begin(f,w.Center);w.Dab(s,w.Center,f);w.Finish();
        Require(w.Ground.Changes==0,"protect blocks edits");
        w.Reset();
        foreach(Tool tool in new[]{Tool.Raise,Tool.Lower,Tool.Flatten,Tool.Smooth,Tool.Ramp,Tool.Target,Tool.Step,Tool.Soften}) {
            s.Tool=tool;
            w.Begin(f,w.Center);w.Dab(s,w.Center,f);
            if(tool==Tool.Ramp)w.Dab(s,w.Ground.Points[543],f);
            w.Finish();Require(w.Ground.Changes>0 && w.Surface.Changes>0,"connected "+tool);w.History(false);
            Require(w.Ground.Changes==0,"undo "+tool);
        }
        s.Tool=Tool.Raise;s.Radius=320;s.Delta=40;
        w.Begin(f,w.Center);w.Dab(s,w.Center,f);w.Finish();
        var rejected=CheckResult.Run(w);
        Require(!rejected.Ok && rejected.Message.Contains("cam"),"unqualified camera crossing");
        w.Reset();s.Tool=Tool.Lower;s.Delta=5;s.Radius=245;
        w.Begin(f,w.Center);w.Dab(s,w.Center,f);w.Finish();
        Require(w.Ground.Points[410].Y==w.Center.Y-5 && CheckResult.Run(w).Ok,"qualified small lower stroke");
        w.Reset();s.Delta=20;w.Begin(f,w.Center);w.Dab(s,w.Center,f);w.Finish();
        rejected=CheckResult.Run(w);
        Require(!rejected.Ok && rejected.Message.Contains("g00-shell face 203") && rejected.Message.Contains("cam face 11"),"shell corner crossing");
        var copy=Project.From(w).Open(w.Source);
        Require(copy.Ground.Points[410].Y==w.Center.Y-20 && !CheckResult.Run(copy).Ok,"old edit readable but refused");
        w.Reset();s.Delta=30;w.Begin(f,w.Center);w.Dab(s,w.Center,f);w.Finish();
        Require(!CheckResult.Run(w).Ok,"excessive tilt on existing thin shell");
        w.Reset();w.Ground.Points[0].Y+=4;w.Synchronize();
        Require(!CheckResult.Run(w).Ok,"remote edit rejected");w.Reset();
    }
    static void Region(Profile profile,string root,List<string> catalog) {
        var source=Source.Default(profile);
        Require(source.Verified && source.Areas.Count==139,"local title and update");
        var area=source.Areas.Single(a=>a.Id=="m01a01");
        var w=new Scene(source,area);
        if(profile.Region=="JPN") {
            var direct=Source.Open(Source.Titles,profile,null);
            var active=direct.Areas.Single(a=>a.Id=="m01a01");
            Require(direct.Verified && active.Visual.Read().SequenceEqual(w.Visual.Data) && active.Shared.Read().SequenceEqual(w.Shared.Data),"JPN NCCH and dump");
        }
        Require(w.Writable && w.Layers.Count==5 && w.Surface.Faces.Length==7610 && w.Ground.Faces.Length==1380,"scene decode");
        Require(w.Ground.CheckEdges(null)==3542 && w.Shell.CheckEdges(null)==1642,"directed edge census");
        foreach(var arc in new[]{w.Shared,w.Visual}) {
            foreach(var member in arc.Entries)Require(arc.Raw(member).Length==member.Size,"zlib validation "+member.Name);
            Require(arc.Write(new Dictionary<Entry,byte[]>()).SequenceEqual(arc.Data),"no edits round trip");
            var first=arc.Entries.First();Require(arc.Write(new Dictionary<Entry,byte[]>{{first,arc.Raw(first)}}).SequenceEqual(arc.Data),"unchanged replacement");
        }
        var corrupt=(byte[])w.Ground.Bytes.Clone();corrupt[w.Ground.Grid+6]^=1;
        Fails(()=>new Collision(corrupt,w.Ground.Member).CheckIndex(),"invalid grid");
        Fails(()=>Output.Guard(source,Path.Combine(source.Root,"sample.terrain")),"write protection");
        Fails(()=>Output.Guard(source,Path.Combine(root,"load","mods","example","sample.terrain")),"live destination");
        BrushTests(w);
        TestCamOverlap(w,root);
        w.Example();
        var result=CheckResult.Run(w);
        Require(result.Ok,result.Message);
        Require(result.ModifiedGround==4 && result.ModifiedModel==23 && result.ModifiedShell==2,"deformation size");
        Require(result.GroundCam.Samples==56 && result.ModelCam.Samples==120 && result.ShellCam.Samples==58,
            "reference cam overlap sample counts");
        Require(Math.Abs(w.Ground.Points[410].Y-w.Center.Y-30)<0.001,"ground anchor");
        Require((w.Shell.Points[211]-w.Ground.Points[410]).Length<0.01,"shell anchor");
        string file=Path.Combine(root,profile.Region+".terrain");
        Project.Save(w,file);
        var data=Project.Read(file);var reopened=data.Open(source);
        Require(reopened.Ground.Points.SequenceEqual(w.Ground.Points) && reopened.Surface.Points.SequenceEqual(w.Surface.Points),"project reload");
        data.SharedSha="wrong";Fails(()=>data.Open(source),"wrong archive");data.SharedSha=w.Shared.Sha;
        data.Title="other";Fails(()=>data.Open(source),"wrong title");
        string saved=source.UpdateHash;source.UpdateHash="";Require(!CheckResult.Run(w).Ok,"unknown update");source.UpdateHash=saved;
        string patch=Output.Patch(reopened,root,false);
        using(var zip=ZipFile.OpenRead(patch+".zip"))Require(zip.Entries.Count==2 && zip.Entries.All(x=>x.FullName.StartsWith("load/mods/"+profile.Title+"/romfs/")),"minimal zip");
        Require(Output.Conflict(w,Path.Combine(patch,"load","mods",profile.Title,"romfs")).Contains("m01.arc"),"overlay conflict");
        if(profile.Region=="JPN") {
            string overlay=Path.Combine(patch,"load","mods",profile.Title,"romfs");
            string backup=Output.Backup(w,overlay,root);
            foreach(var r in new[]{area.Shared,area.Visual})
                Require(File.ReadAllBytes(Path.Combine(backup,"previous",r.Key)).SequenceEqual(File.ReadAllBytes(Path.Combine(overlay,r.Key))),"isolated backup");
            var luma=Output.Patch(w,root,true);
            using(var zip=ZipFile.OpenRead(luma+".zip"))Require(zip.Entries.Count==2 && zip.Entries.All(x=>x.FullName.StartsWith("luma/titles/"+profile.Title+"/romfs/")),"Luma paths");
            string assets=Interchange.Export(w,root);
            var glb=File.ReadAllBytes(Path.Combine(assets,"surface.glb"));
            Require(Bin.I(glb,0)==0x46546c67 && Bin.I(glb,8)==glb.Length && glb.Length%4==0,"GLB header");
            Require(File.ReadLines(Path.Combine(assets,"surface.obj")).Count(x=>x.StartsWith("f "))==7610,"OBJ");
            UI(root,w);
            Locator.Create(w,Path.Combine(root,"m01a01-locator.png"));
        }
        int areas=0,tri=0,models=0,partial=0;
        foreach(var a in source.Areas) {
            Scene item=new Scene(source,a);
            if(!a.Village) {areas++;tri+=item.Ground.Faces.Length;}
            Require(item.Ground!=null,"collision "+a.Id);
            Require(item.Writable==(AreaRules.Get(a.Id)!=null),"area writer scope "+profile.Region+" "+a.Id);
            if(item.Surface!=null) {models++;if(item.Notes.Count>0)partial++;}
            string note=item.Notes.Count>0?string.Join(" / ",item.Notes):item.Surface==null?"No dedicated visual member":"";
            catalog.Add(string.Join(",",profile.Region,a.Id,a.Village?"village":a.QR?"QR":"stage",a.Shared.Key,a.Visual==null?"":a.Visual.Key,
                item.Ground.Faces.Length.ToString(),item.Surface==null?"":item.Surface.Faces.Length.ToString(),
                item.Writable?(item.Rules.Reference?"reference trial":"combat floor"):"read only","unverified",note.Replace(","," ")));
        }
        Require(areas==127 && tri==139363,"handoff comparison");
        Console.WriteLine("{0}   {1} areas, {2} base faces + villages, {3} static models ({4} count warnings)",source.Label,source.Areas.Count,tri,models,partial);
    }
    [STAThread] static int Main(string[] args) {
        try {
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            var app=new Application();
            string parent=Environment.GetEnvironmentVariable("MH4T_TEST_OUTPUT");
            if(String.IsNullOrWhiteSpace(parent))throw new InvalidOperationException("Set MH4T_TEST_OUTPUT to a private test directory.");
            string root=Path.Combine(Path.GetFullPath(parent),"tests-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff"));
            Directory.CreateDirectory(root); Console.WriteLine(root);
            if(args.SequenceEqual(new[]{"--areas-only"})){
                TestAreas(root);
                Console.WriteLine("PASS   "+checks+" terrain set assertions");return 0;
            }
            if(args.SequenceEqual(new[]{"--seaway-only"})){
                TestSeaway(root);
                Console.WriteLine("PASS   "+checks+" Frozen Seaway assertions");return 0;
            }
            if(args.SequenceEqual(new[]{"--lighting-only"})){
                TestLighting(root);
                Console.WriteLine("PASS   "+checks+" lighting assertions");return 0;
            }
            if(args.SequenceEqual(new[]{"--terraces-only"})){
                TestTerraces(root);
                Console.WriteLine("PASS   "+checks+" terrace assertions");return 0;
            }
            if(args.SequenceEqual(new[]{"--levels-only"})){
                TestLevels(root);
                Console.WriteLine("PASS   "+checks+" level assertions");return 0;
            }
            Require(args.Length==0,"known test arguments");
            var catalog=new List<string>{"region,area,kind,shared,visual,ground_faces,model_faces,edit,game_status,notes"};
            foreach(var p in Profile.All)Region(p,root,catalog);
            File.WriteAllLines(Path.Combine(root,"compatibility.csv"),catalog);
            TestLandscape();
            TestSites(root);
            TestRegions(root);
            TestInteractive(root);
            TestBrushRegression(root);
            TestRendering(root);
            PaintMatrix(root);
            TestClippedContact();
            TestSteppeMotion(root);
            TestSteppeUI(root);
            TestSteppe(root);
            TestSteppeBrushes(root);
            TestFields(root);
            TestLevels(root);
            TestTerraces(root);
            TestLighting(root);
            TestSeaway(root);
            TestAreas(root);
            Console.WriteLine("PASS   "+checks+" assertions");return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
