using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class BuildFields {
    static void Save(string file,BitmapSource bitmap){
        var encoder=new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(bitmap));
        using(var f=new FileStream(file,FileMode.CreateNew))encoder.Save(f);
    }
    static void Panel(FieldPanel ui,string file,int width,int height){
        var root=(Grid)ui.Window.Content;
        root.Measure(new Size(width,height));root.Arrange(new Rect(0,0,width,height));root.UpdateLayout();
        ui.Paint();root.UpdateLayout();
        var bitmap=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        bitmap.Render(root);Save(file,bitmap);
    }
    static void Preview(FieldPanel ui,string folder) {
        var row=ui.Choice;
        var cam=ui.Edited.Cam;
        ui.Get<ToggleButton>("Split").IsChecked=false;
        ui.Get<ToggleButton>("Original").IsChecked=false;
        ui.Get<ToggleButton>("Slope").IsChecked=false;
        ui.Get<ToggleButton>("ItemPins").IsChecked=false;
        ui.ShowLayout(ui.Layout,true);
        Panel(ui,Path.Combine(folder,row.Area+"-editor.png"),1440,892);
        ui.Get<ToggleButton>("Split").IsChecked=true;
        Panel(ui,Path.Combine(folder,row.Area+"-split.png"),1320,814);
        ui.Get<ToggleButton>("Split").IsChecked=false;
        var plan=ui.Layout;
        if(plan.Level!=null){
            ui.Frame(true);ui.Get<ToggleButton>("ItemPins").IsChecked=true;
            Panel(ui,Path.Combine(folder,row.Area+"-sites.png"),1440,932);
            string label=plan.Number==4?"G2.3":"G2.2";
            var focus=ui.Get<WrapPanel>("ReviewSites").Children.OfType<Button>()
                .Single(b=>b.Content.ToString().StartsWith(label+" "));
            focus.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            var sample=plan.Number==4?new V(1235,-1084.25f,-566):new V(-1980,8000,-946);
            var pick=cam.Project(sample);
            Bin.Check(ui.ProbeSite(pick.X,pick.Y,false) && ui.Get<TextBlock>("RangeDetail").Text.Contains("Inside range"),
                "Failed to sample a candidate near "+label);
            Panel(ui,Path.Combine(folder,row.Area+"-range.png"),1440,932);
            ui.Get<ToggleButton>("ItemPins").IsChecked=false;
            ui.Frame(false);
        }
        string area=row.Area;
        foreach(var kind in new[]{"surface","slope","detail"}) {
            if(kind=="slope")ui.Frame(true);
            else if(kind=="detail"){
                ui.Frame(false);
                if(plan.Level!=null)ui.Get<Button>("Hotspot").RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                else{
                    cam.Pivot=FieldPreview.FacePoint(plan.World.Ground,ui.Stats.Focus);cam.Distance=2900;cam.Pitch=.72f;
                }
            }
            ui.Paint();
            var view=new Renderer{Field=ui.Preview,ShowGround=false,Grades=kind=="slope",Cam=cam};
            foreach(bool old in new[]{true,false}) {
                view.Before=old;view.Cam=old?ui.OriginalView.Cam:ui.Edited.Cam;
                view.Render(plan.World,1180,796);
                Save(Path.Combine(folder,area+"-"+kind+(old?"-original.png":"-edited.png")),view.Bitmap);
            }
        }
    }
    [STAThread] static int Main(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            var app=new Application();
            string parent=Path.GetFullPath(args[0]);
            var source=Source.Default(Profile.All[0]);
            Output.Guard(source,parent);
            Bin.Check(!Directory.Exists(parent) && !File.Exists(parent),"Choose a new release directory");
            var lib=new SourceLibrary();lib.Remember(source);
            var cache=new Dictionary<string,FieldLayout>();
            var all=FieldProject.LevelPlan(2,3,4,6,7,8,9);
            var releases=new List<object>();
            foreach(var plan in new[]{all,FieldProject.LevelPlan(4,7),FieldProject.LevelPlan(4),FieldProject.LevelPlan(7)}){
                foreach(bool luma in new[]{false,true}){
                    var folder=Output.Fields(source,lib,plan,parent,true,luma,null,cache);
                    string leaf=Path.GetFileName(folder);
                    Console.WriteLine("Staged and read back   "+leaf);
                    releases.Add(new{pack=leaf,sha256=Bin.Hash(File.ReadAllBytes(Path.Combine(folder,"fields.json")))});
                }
            }
            var preview=Directory.CreateDirectory(Path.Combine(parent,"preview")).FullName;
            var e=new Editor();e.Load(source);
            var ui=new FieldPanel(e,all);
            foreach(var row in all.Areas){
                ui.Choice=row;
                ui.Layout=FieldLayout.Open(source,row,cache[row.Area]);
                Preview(ui,preview);
                Console.WriteLine("Previewed   "+row.Area+"   "+ui.Stats.Before.ToString("0.00")+" to "+ui.Stats.After.ToString("0.00"));
            }
            string exe=typeof(FieldLayout).Assembly.Location;
            File.WriteAllText(Path.Combine(parent,"packs.json"),Bin.Json(new{version=typeof(FieldLayout).Assembly.GetName().Version.ToString(),
                editorSha256=Bin.Hash(File.ReadAllBytes(exe)),packs=releases}));
            Console.WriteLine("PASS    "+parent);return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
