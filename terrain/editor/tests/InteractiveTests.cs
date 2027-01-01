using System;
using System.Linq;
using System.IO;
using System.Windows;
using System.Windows.Input;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;

namespace Terrain {
static partial class Tests {
    static void Flip(Editor e,string name) {
        var toggle=e.UI<ToggleButton>(name);
        toggle.IsChecked=toggle.IsChecked!=true;
        toggle.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
    }
    static Point Pixel(Editor e,V v) {
        V pix=e.View.Cam.Project(v);
        var grid=e.UI<Grid>("Viewport");
        return new Point(pix.X*grid.ActualWidth/e.View.Cam.W,pix.Y*grid.ActualHeight/e.View.Cam.H);
    }
    static void SliderValue(Editor e,int row,double value) {
        var grid=(Grid)e.UI<StackPanel>("Settings").Children[row];
        grid.Children.OfType<Slider>().Single().Value=value;
    }
    static void TestInteractive(string root) {
        var e=new Editor();
        e.Start(null);
        Screen(e,Path.Combine(root,"compact.png"),1050,644);
        var header=e.UI<Border>("Header");
        var primary=e.UI<Button>("BuildAll");
        var extent=primary.TranslatePoint(new Point(primary.ActualWidth,0),header);
        Require(extent.X<=header.ActualWidth && primary.ActualWidth>80,"primary button in compact header");
        Screen(e,Path.Combine(root,"landscape.png"),1450,900);
        Press(e,"Sources");
        Require(e.UI<TextBlock>("SourceState").Text.Contains("3 / 3") && e.UI<StackPanel>("SourceCards").Children.Count==3,
            "source inventory");
        Screen(e,Path.Combine(root,"sources.png"),1366,740);
        Press(e,"CloseSources");
        Press(e,"Locate");
        var c=Pixel(e,e.World.Center);
        var reference=e.World.Center;
        e.PointerMove(c);
        Screen(e,Path.Combine(root,"brush.png"),1366,740);
        Require(e.UI<Canvas>("Hud").Children.Count>8,"brush footprint preview");
        Require(!e.Brush.Clip && e.Brush.Rate==180 && e.Brush.Radius==365 && e.View.Changes,"free sculpt defaults");
        SliderValue(e,0,245);SliderValue(e,3,30);
        c=Pixel(e,e.World.Center);
        e.PointerDown(c,MouseButton.Left,ModifierKeys.None);
        e.TickBrush(0.125f);e.TickBrush(0.125f);
        e.EndDrag(false);
        Require(e.World.Undo.Count==1 && Math.Abs(e.World.Ground.Points[410].Y-reference.Y-10)<0.01f,
            "pointer hold raises by timed amount");
        Require(CheckResult.Run(e.World).Ok,"pointer raise passes validation");
        Press(e,"Undo");
        e.PointerDown(c,MouseButton.Right,ModifierKeys.None);
        e.TickBrush(0.125f);
        Require(e.World.Ground.Points[410].Y<reference.Y,"secondary brush lowers");
        e.EndDrag(true);
        Require(e.World.Ground.Changes==0 && e.World.Redo.Count==1,"pointer escape");
        Press(e,"Redo");
        var from=e.World;
        var pivot=e.View.Cam.Pivot;
        Flip(e,"USA");
        Require(e.World.Source.Game==Profile.All[1] && e.World.Dirty && (e.View.Cam.Pivot-pivot).Length==0,"USA preview keeps edit and camera");
        MatchScene(e.World,from,"interactive transfer");
        Press(e,"Undo");Flip(e,"EUR");Press(e,"Redo");
        MatchScene(e.World,from,"interactive cross-region undo and redo");
        Require(e.UI<Button>("Build").Content.ToString().Contains("EUR"),"single-region target");
        Flip(e,"Luma");
        Require(e.UI<ToggleButton>("Luma").IsChecked==true && e.UI<ToggleButton>("Azahar").IsChecked==false,"Luma selected");
        Flip(e,"Azahar");
        Flip(e,"JPN");
        Press(e,"Undo");
        e.SetTool((int)Tool.Target);
        e.PointerDown(c,MouseButton.Right,ModifierKeys.None);e.EndDrag(false);
        Require(e.Brush.LevelLocked && Math.Abs(e.Brush.Height-reference.Y)<0.02 && e.World.Ground.Changes==0,"surface Y pick from cursor");
        Press(e,"ClearSample");
        Require(!e.Brush.LevelLocked,"clear level");
        Flip(e,"Snap");
        Point nearby=c+new Vector(-9,8);
        e.PointerDown(nearby,MouseButton.Right,ModifierKeys.None);e.EndDrag(false);
        Require(e.Brush.Height==reference.Y && e.UI<TextBlock>("Coordinates").Text.Contains("v410"),"exact vertex snap");
        e.SetTool((int)Tool.Raise);
        Flip(e,"Stamp");
        e.PointerDown(nearby,MouseButton.Left,ModifierKeys.None);e.EndDrag(false);
        Require(Project.From(e.World).EditSha==Project.Read(Path.Combine(root,"JPN.terrain")).EditSha,"manual snap reproduces sample");
        Press(e,"Undo");Flip(e,"Flow");
        Flip(e,"Snap");
        e.SetTool((int)Tool.Ramp);
        Point end=Pixel(e,e.World.Ground.Points[543]);
        e.PointerDown(end,MouseButton.Right,ModifierKeys.None);e.EndDrag(false);
        e.PointerMove(c);
        Require(e.UI<TextBlock>("SampleState").Text.StartsWith("End at Y"),"slope endpoint");
        Screen(e,Path.Combine(root,"slope.png"),1366,740);
        e.PointerDown(c,MouseButton.Left,ModifierKeys.None);e.EndDrag(false);
        Require(e.World.Ground.Changes>0,"slope screen gesture");
        Press(e,"Undo");
        e.SetTool((int)Tool.Protect);
        e.PointerDown(c,MouseButton.Left,ModifierKeys.None);e.EndDrag(false);
        Require(e.World.Mask[410],"pointer mask");
        e.PointerDown(c,MouseButton.Right,ModifierKeys.None);e.EndDrag(false);
        Require(!e.World.Mask[410],"pointer erase");
        e.SetTool((int)Tool.Raise);
        var dist=e.View.Cam.Distance;
        e.Wheel(120,ModifierKeys.Control);e.Wheel(-120,ModifierKeys.Shift);
        Require(e.Brush.Radius>245 && Math.Abs(e.Brush.Strength-0.95f)<0.001 && e.View.Cam.Distance==dist,"wheel modifiers");
        e.Wheel(120,ModifierKeys.None);
        Require(e.View.Cam.Distance<dist,"wheel zoom");
        float yaw=e.View.Cam.Yaw;
        e.PointerDown(c,MouseButton.Left,ModifierKeys.Alt);e.PointerMove(c+new Vector(20,0));e.EndDrag(false);
        Require(e.View.Cam.Yaw!=yaw && e.World.Ground.Changes==0,"orbit without paint");
        e.PointerDown(c,MouseButton.Middle,ModifierKeys.None);e.PointerMove(c+new Vector(20,12));e.EndDrag(false);
        Require((e.View.Cam.Pivot-pivot).Length>0,"pan");
        Flip(e,"Before");
        e.PointerDown(c,MouseButton.Left,ModifierKeys.None);e.EndDrag(false);
        Require(e.World.Ground.Changes==0,"before read only");
        Flip(e,"Before");
        Press(e,"Locate");Press(e,"Top");
        int[] flat=e.View.Pixels.ToArray();
        Flip(e,"Contours");
        Require(e.View.Cam.Pitch>1.569 && e.View.Pixels.Where((q,i)=>q!=flat[i]).Count()>1000,"top view contour overlay");
        Flip(e,"Stamp");Require(!e.Brush.Flow,"stamp button");
        Flip(e,"Flow");Require(e.Brush.Flow,"flow button");
        Press(e,"Example");Press(e,"Top");
        var originalScreen=Pixel(e,e.World.Ground.Points[543]);
        e.PointerMove(originalScreen);e.Wheel(120,ModifierKeys.None);
        Require((originalScreen-Pixel(e,e.World.Ground.Points[543])).Length<0.1,"cursor-centered zoom");
        e.PointerMove(Pixel(e,e.World.Ground.Points[410]));
        Screen(e,Path.Combine(root,"contours.png"),1366,740);
        string set=Path.Combine(root,"m01a01-Azahar-all");
        e.ShowExport(set,true,false);
        Require(e.UI<TextBlock>("ExportFiles").Text.Split('\n').Length==3 &&
            Profile.All.All(p=>e.UI<TextBlock>("ExportFiles").Text.Contains(p.Title)) &&
            e.UI<TextBox>("ExportPath").Text==set,"regional export receipts");
        Screen(e,Path.Combine(root,"export.png"),1366,740);
        Press(e,"CloseExport");
        Flip(e,"Assist");
        Require(e.Brush.Clip,"assist on");
        e.SetTool((int)Tool.Smooth);
        e.PointerDown(Pixel(e,e.World.Ground.Points[410]),MouseButton.Right,ModifierKeys.None);
        e.TickBrush(0.15f);
        e.EndDrag(false);
        Require(CheckResult.Run(e.World).Ok,"assist after sample");
        Flip(e,"Free");
        Require(!e.Brush.Clip,"unrestricted preview");
        string file=Path.Combine(root,"workspace.terrain");
        Project.Save(e.World,file);
        var other=new Editor();
        other.Load(Source.Default(Profile.All[1]));
        other.OpenProject(file);
        Require(other.World.Source.Game==Profile.All[1] && other.World.Origin==Profile.All[0],"reopen in different preview");
        MatchScene(e.World,other.World,"interactive reopen in another region");
        var startup=new Editor();startup.Start(file);
        MatchScene(e.World,startup.World,"command line project startup");
        string regenerated=Output.AllRegions(other.World,new SourceLibrary(),Path.Combine(root,"reopened"),false);
        CheckSet(regenerated,other.World,false);
        var prior=Project.Read(file);
        Require(Project.Read(Path.Combine(regenerated,"m01a01.terrain")).EditSha==prior.EditSha,"save reopen rebuild");
        Console.WriteLine("Interaction   toolbar, mouse mapping, wheel, samples, region preview, compact layout and contours");
    }
}
}
