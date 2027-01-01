using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Threading;

namespace Terrain {
static partial class Tests {
    static void FieldSize(FieldPanel ui,int width,int height) {
        var grid=(Grid)ui.Window.Content;
        grid.Measure(new Size(width,height));
        grid.Arrange(new Rect(0,0,width,height));grid.UpdateLayout();
        ui.Paint();grid.UpdateLayout();
    }
    static void DrainField(FieldPanel ui) {
        if(!ui.Busy)return;
        var frame=new DispatcherFrame();
        var until=DateTime.UtcNow.AddMinutes(2);
        var pulse=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(25)};
        pulse.Tick+=delegate{if(!ui.Busy || DateTime.UtcNow>=until)frame.Continue=false;};
        pulse.Start();
        try{Dispatcher.PushFrame(frame);}finally{pulse.Stop();}
        Require(!ui.Busy && ui.Layout!=null,"asynchronous field solve completed");
    }
    static void Control(FieldPanel ui,ButtonBase b) {
        Require(b.IsEnabled,"enabled field control "+b.Content);
        var toggle=b as ToggleButton;
        if(toggle!=null)toggle.IsChecked=toggle.IsChecked!=true;
        b.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
        DrainField(ui);
    }
    static void Control(FieldPanel ui,string name){Control(ui,ui.Get<ButtonBase>(name));}
    static void FieldScene(FieldPanel ui,int row) {
        var box=(DockPanel)ui.Get<StackPanel>("AreaRows").Children[row];
        Control(ui,(Button)box.Children[1]);FieldSize(ui,1060,630);
    }
    static void TestFields(string root) {
        var sync=SynchronizationContext.Current;
        try {
            SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
            var source=Source.Default(Profile.All[0]);
            Console.WriteLine("Field layout   /   Starting editor and archive tests");
            var e=new Editor();e.Start(null);
            Require(e.UI<Button>("Fields").IsEnabled && e.SourceData.Game==source.Game,"editor field entry");
            Press(e,"Example");
            var brush=e.World;
            var retained=brush.Ground.Points.ToArray();
            var ui=new FieldPanel(e,FieldProject.New(4,7));
            var plan=ui.Project;
            string folder=Path.Combine(root,"fields");Directory.CreateDirectory(folder);
            string path=Path.Combine(folder,"test.mhfield");
            plan.Save(source,path);
            Require(FieldProject.Read(path).Digest()==plan.Digest(),"field round trip");
            var edited=plan.Copy();edited.Areas[0].Strength=26;
            File.WriteAllText(path,Bin.Json(edited));
            Fails(()=>FieldProject.Read(path),"changed field checksum");
            Fails(()=>plan.Save(source,Path.Combine(folder,"romfs","test.mhfield")),"reserved deployment path");
            Fails(()=>plan.Save(source,Path.Combine(folder,"test.terrain")),"wrong project type");
            edited.Areas[1].Route=true;edited.Areas[2].Route=true;
            Fails(()=>edited.Validate(),"wrong area for approach");
            edited=plan.Copy();edited.Areas[0].Geometry="unknown";
            Fails(()=>edited.Validate(),"geometry mismatch");
            edited=plan.Copy();edited.Areas[0].Strength=101;
            Fails(()=>edited.Validate(),"strength outside slider");
            edited=plan.Copy();edited.Areas[1]=edited.Areas[0];
            Fails(()=>edited.Validate(),"duplicate areas");
            edited=plan.Copy();edited.Areas[0].Marks.Add(new FieldMark{Kind="Level",Face=64000,Radius=450});
            Fails(()=>FieldLayout.Open(source,edited.Areas[0]),"absent local target");
            FieldSize(ui,1060,630);ui.LoadArea(true);DrainField(ui);FieldSize(ui,1060,630);
            Require(ui.Choice.Area=="m01a04" && ui.Project.Areas.Count(a=>a.Include)==2,"prioritized pair");
            Require(ui.Get<Border>("RouteBlock").Visibility==Visibility.Collapsed,"route only for seven");
            Require(ui.Get<Grid>("CanvasHost").ActualWidth>500 && ui.Get<StackPanel>("AreaRows").Children.Count==7,
                "narrow window controls");
            var stats=ui.Stats;
            Require(stats.After>37 && stats.Before<30 && stats.South.Faces==241 && stats.South.After>47 &&
                stats.South.ConnectedAfter>stats.South.ConnectedBefore*5 && stats.Landings==4,"south court footprint");
            var four=ui.Layout;
            var ground=four.World.Ground;
            var full=ground.Points.ToArray();
            var changed=ui.Edited.Pixels.ToArray();
            Control(ui,"Original");
            int diff=changed.Where((p,i)=>p!=ui.OriginalView.Pixels[i]).Count();
            Require(diff>changed.Length*.05,"visible grade comparison");
            var strength=ui.Get<Slider>("Strength");
            strength.Value=0;
            Require(ground.Changes==0 && four.World.Surface.Changes==0 && !ui.Get<Button>("Export").IsEnabled &&
                ui.Get<ToggleButton>("Original").IsChecked==false && ui.Edited.Pixels.SequenceEqual(ui.OriginalView.Pixels),
                "stock strength and empty patch warning");
            strength.Value=50;
            Require(ground.Points.Select((p,j)=>Math.Abs((full[j].Y+ground.Original[j].Y)*.5-p.Y)).Max()<.001,
                "half strength interpolation");
            Control(ui,"Undo");Require(ui.Choice.Strength==0,"undo strength");
            Control(ui,"Redo");Require(ui.Choice.Strength==50,"redo strength");
            strength.Value=100;
            Require(ground.Points.SequenceEqual(full) && ui.Get<Button>("Export").IsEnabled,"strength restore");
            Control(ui,"All");Require(ui.Project.Areas.All(a=>a.Include),"all areas");
            Control(ui,"Only");Require(ui.Project.Areas.Count(a=>a.Include)==1,"one area");
            Control(ui,"Pair");
            Control(ui,"Split");Control(ui,"Slope");Control(ui,"Top");
            Require(ui.Get<Image>("Before").Clip!=null && ui.OriginalView.Cam==ui.Edited.Cam &&
                ui.Get<Border>("Scale").Visibility==Visibility.Visible && ui.Edited.Grades,"split slope comparison");
            Control(ui,"Split");Control(ui,"Slope");Control(ui,"Reset");
            Require(ui.Get<Image>("Before").Clip==null && ui.Get<Image>("Before").Visibility==Visibility.Collapsed,
                "split cleanup");
            Control(ui,"Wire");Control(ui,"Floor");Control(ui,"Shell");Control(ui,"Walls");Control(ui,"Camera");
            Require(ui.Edited.Wire && ui.Edited.ShowGround && ui.Edited.Extra.Count==4,"physical overlays");
            foreach(string name in new[]{"Wire","Floor","Shell","Walls","Camera"})Control(ui,name);
            Control(ui,"Hotspot");
            int hit=ui.Edited.Selected;
            Require(hit==stats.Focus && ui.Get<Button>("Level").IsEnabled,"native selection");
            ui.Get<Slider>("Radius").Value=1125;
            ui.Get<TextBox>("HeightBox").Text="-840";
            Control(ui,"Level");
            var local=ui.Layout.World.Ground.Points.ToArray();
            Require(!full.SequenceEqual(local) && ui.Choice.Marks.Count==1 && ui.Choice.Marks[0].Height==-840 &&
                ui.Choice.Marks[0].Radius==1125,"local level");
            Control(ui,"Protect");
            var locked=ui.Layout.World.Ground;
            Require(!locked.Faces[hit].Changed(locked.Original,locked.Points) &&
                !local.SequenceEqual(locked.Points) && ui.Choice.Marks.Count==2,"local protection");
            ui.Project.Save(source,path);
            var reopened=FieldProject.Read(path);
            Require(reopened.Areas[0].Marks[1].Kind=="Protect" && reopened.Digest()==ui.Project.Digest(),
                "marked project save and read back");
            Control(ui,"Undo");
            Require(local.SequenceEqual(ui.Layout.World.Ground.Points),"re-solve after undo");
            Control(ui,"Redo");Require(locked.Points.SequenceEqual(ui.Layout.World.Ground.Points),"re-solve after redo");
            Control(ui,"ClearMarks");
            Require(full.SequenceEqual(ui.Layout.World.Ground.Points),"clear restores preset");
            Console.WriteLine("Area 04   {0} changed pixels of {1}   focus {2}   {3:F2}% low slope",diff,changed.Length,hit,stats.South.After);
            FieldScene(ui,1);
            var seven=ui.Layout;
            Require(seven.Number==7 && seven.Route && seven.Bank.Faces.Length==280 && ui.Stats.Landings==3,
                "seven paired plan");
            var camera=ui.Edited.Cam;
            var mid=camera.Project(new V(0,4540,1760));
            Control(ui,"Tint");ui.Paint();
            int painted=ui.Edited.Pixels[(int)mid.Y*camera.W+(int)mid.X];
            Require(((painted>>8)&255)>2*((painted>>16)&255) && (painted&255)>2*((painted>>16)&255),
                "new approach has its own change colour");
            Control(ui,"Tint");
            ui.Inspect(mid.X,mid.Y,false,false);
            Require(ui.Get<TextBlock>("Selection").Text.Contains("Approach") && !ui.Get<Button>("Level").IsEnabled,
                "clicking approach does not select hidden floor");
            Control(ui,"Approach");
            Require(!seven.Route && seven.Walls.Mesh.Points.Select((p,j)=>!Causeway.IsCap((Collision)seven.Walls.Mesh,j) ||
                p.Equals(seven.Walls.Original[j])).All(ok=>ok),"east cap restored");
            Control(ui,"Undo");Require(seven.Route,"undo earthwork switch");
            Control(ui,"Redo");Require(!seven.Route,"redo earthwork switch");
            Control(ui,"Approach");
            var g=seven.World.Ground;
            foreach(int level in new[]{0,50,100}){
                strength.Value=level;
                Require(seven.Route && seven.Strength==level && ui.Get<Button>("Export").IsEnabled,
                    "independent earthwork strength");
                var extended=Collision.InspectField(g.EncodeField(),g.Member).AddCauseway(seven.Bank);
                var decoded=Collision.InspectField(extended,g.Member);
                var walk=FieldWalk.Check(decoded,(Collision)seven.Walls.Mesh,(Collision)seven.WallShell.Mesh,ui.Preview.Local);
                Require(decoded.Faces.Length==2013 && decoded.Points.Length==1280 && walk.Samples>550 &&
                    walk.Steepest<30 && walk.FaceGrade<30 && walk.Rise>1400 && walk.Rise<1800,"independent approach path");
                var bad=new Dictionary<Entry,byte[]>{{g.Member,extended}};
                Fails(()=>seven.World.Shared.Write(bad),"normal writer rejects extension");
                Fails(()=>seven.World.Shared.WriteField(bad,false),"grade writer rejects extension");
                bad[g.Member]=g.Bytes.Concat(new byte[]{0}).ToArray();
                Fails(()=>seven.World.Shared.WriteField(bad,true),"extension size guard");
            }
            Control(ui,"Top");Control(ui,"Slope");
            foreach(var gate in seven.Gates.Where(q=>q.Arrival)){
                var pt=camera.Project(gate.Position);
                Require(pt.Z>0 && pt.X>34 && pt.Y>16 && pt.X<camera.W-34 && pt.Y<camera.H-16,"arrival in top view");
            }
            foreach(Button b in ui.Get<WrapPanel>("Gates").Children){
                Control(ui,b);
                Require(seven.Gates.Any(gate=>gate.Arrival && gate.Position.Equals(camera.Pivot)),"arrival camera");
            }
            var saved=ui.Project.Digest();
            Control(ui,"Regions");Control(ui,"Luma");
            Require(ui.Get<TextBlock>("PackLabel").Text.Contains("3 regions") && ui.Get<TextBlock>("PackLabel").Text.Contains("Luma3DS")
                && ui.Project.Digest()==saved,"target settings independent of plan");
            var cache=new Dictionary<string,FieldLayout>{{ui.Choice.Area,seven}};
            var lib=e.FieldSources();
            var alone=FieldProject.New(7);
            string first=Output.Fields(source,lib,alone,folder,false,false,null,cache);
            string second=Output.Fields(source,lib,alone,folder,false,false,null,cache);
            Require(first!=second && File.Exists(Path.Combine(first,"fields.json")) &&
                FieldProject.Read(Path.Combine(second,"Steppe.mhfield")).Digest()==alone.Digest(),"unique staging");
            using(var zip=ZipFile.OpenRead(Directory.GetFiles(first,"*.zip").Single())){
                Require(zip.Entries.Count==2 && zip.Entries.All(j=>j.FullName.StartsWith("load/mods/"+source.Game.Title+"/romfs/data/")),
                    "single-region ZIP");
            }
            Fails(()=>Output.Fields(source,lib,FieldProject.New(),folder,false,false),"no selected areas");
            Require(ui.Get<Button>("FieldBackup").IsEnabled,"field backup button");
            var select=new[]{"m01a04","m01a07"};
            string rom=Path.Combine(Directory.GetDirectories(first).Single(),"load","mods",source.Game.Title,"romfs");
            string prior=Path.Combine(rom,"data","m01.arc");
            var previous=File.ReadAllBytes(prior);
            var outside=Output.FieldConflict(seven.World,rom,new[]{"m01a04"});
            Require(outside.Contains("m01a07") && outside.Contains("outside this selection"),"unpaired visual warning");
            string backup=Output.Backup(seven.World,rom,folder,select);
            Require(File.ReadAllBytes(prior).SequenceEqual(previous) &&
                File.ReadAllBytes(Path.Combine(backup,"previous","data","m01.arc")).SequenceEqual(previous) &&
                File.ReadAllText(Path.Combine(backup,"backup.json")).Contains("m01a04.arc") &&
                !File.Exists(Path.Combine(backup,"previous","data","m01a04.arc")),"mixed backup without overwriting");
            foreach(var profile in Profile.All.Skip(1)){
                var variant=FieldLayout.Open(Source.Default(profile),ui.Choice,seven);
                Require(variant.World.Source.Game==profile && variant.Layers.Count==seven.Layers.Count &&
                    variant.Layers.Select((l,k)=>l.Mesh.Points.SequenceEqual(seven.Layers[k].Mesh.Points)).All(ok=>ok),
                    "same geometry on "+profile.Region);
            }
            foreach(var row in ui.Project.Areas) {
                var surface=row.Area=="m01a04"?four:row.Area=="m01a07"?seven:FieldLayout.Open(source,row);
                var folds=FloorFold.Build(surface.World,true).ToArray();
                for(int pct=0;pct<=100;pct++) {
                    surface.Position(pct*.01);
                    LayoutSolver.CheckFolds(surface,folds);
                }
                surface.Set(row);
                var floor=FieldStats.Measure(surface);
                Require(floor.After>floor.Before && floor.MeanAfter<floor.MeanBefore,"graded native area "+row.Area);
                Console.WriteLine("{0}   {1} edges at 101 strengths   {2:F2}% to {3:F2}%   mean {4:F2} to {5:F2}",
                    row.Area,folds.Length,floor.Before,floor.After,floor.MeanBefore,floor.MeanAfter);
            }
            FieldScene(ui,0);
            Require(!ui.Choice.Route && ui.Layout.World.Ground.Points.SequenceEqual(full),"return to four");
            Require(brush==e.World && retained.SequenceEqual(brush.Ground.Points) && brush.Ground.Changes>0,
                "brush remains independent from fields");
            Require(plan.Revision=="0.5.1" && seven.Bank.Points[0].Y==5248,"current approach profile");
            var priorPlan=FieldProject.New(7);
            priorPlan.Revision="0.5.0";priorPlan.Areas[1].Strength=75;
            var previousPath=Path.Combine(folder,"legacy.mhfield");priorPlan.Save(source,previousPath);
            var previousPanel=new FieldPanel(e,FieldProject.Read(previousPath));
            FieldSize(previousPanel,1060,660);
            previousPanel.LoadArea(true);DrainField(previousPanel);
            Require(previousPanel.Layout.Bank.Points[0].Y==4890 &&
                previousPanel.Get<Button>("Upgrade").Visibility==Visibility.Visible,"previous profile");
            Control(previousPanel,"Upgrade");
            Require(previousPanel.Project.Revision=="0.5.1" && previousPanel.Choice.Strength==75 &&
                previousPanel.Layout.Bank.Points.SequenceEqual(seven.Bank.Points) &&
                previousPanel.Get<Button>("Upgrade").Visibility==Visibility.Collapsed,"upgrade preserves choices");
            Control(previousPanel,"Undo");
            Require(previousPanel.Project.Digest()==priorPlan.Digest() && previousPanel.Layout.Bank.Points[0].Y==4890,
                "restore 0.5.0 slope");
            Control(previousPanel,"Redo");
            Require(previousPanel.Layout.Bank.Points.SequenceEqual(seven.Bank.Points),"redo 0.5.1 slope");
            priorPlan.Revision="unknown";
            Fails(()=>priorPlan.Validate(),"unsupported slope revision");
            Console.WriteLine("Area 07   click, undo, three strengths, three entrances, all profiles and staging passed");
        } finally {SynchronizationContext.SetSynchronizationContext(sync);}
    }
}
}
