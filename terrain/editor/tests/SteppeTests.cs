using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;

namespace Terrain {
static partial class Tests {
    static void TestSteppeUI(string root) {
        var e=new Editor();
        e.Start(null);
        Screen(e,Path.Combine(root,"steppe-start.png"),1450,900);
        Press(e,"Steppe");
        Screen(e,Path.Combine(root,"steppe-pack.png"),1210,712);
        var rows=e.UI<StackPanel>("FloorList");
        Require(rows.Children.Count==7 && e.FloorSelection().Count==7 && e.FloorSelection().All(p=>p.Value==null),"seven presets");
        var first=((DockPanel)rows.Children[0]).Children.OfType<CheckBox>().Single();
        first.IsChecked=false;first.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
        Require(!e.FloorSelection().ContainsKey("m01a02") && e.FloorSelection().Count==6,"omit a combat area");
        Press(e,"ResetPicks");
        var preview=rows.Children.Cast<DockPanel>().SelectMany(row=>row.Children.OfType<Button>()).Single(b=>(string)b.Tag=="m01a07");
        preview.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
        var w=e.World;
        Require(w.Dirty && w.Area.Id=="m01a07" && w.Undo.Count==1 && CheckResult.Run(w).Ok,"open an editable floor");
        var project=Project.From(w);
        Require(e.UI<Grid>("SteppeDialog").Visibility==Visibility.Collapsed && !e.UI<Button>("Example").IsEnabled,"preview returns to editor");
        Screen(e,Path.Combine(root,"steppe-edit.png"),1450,900);
        Press(e,"Top");Flip(e,"GradeMap");
        var grade=e.View.Pixels.ToArray();
        double low=e.View.LowArea;
        var metrics=FloorMetrics.Measure(w);
        Require(e.View.Grades && Math.Abs(low-metrics.After.Under10)<.01,"grade overlay matches measurement");
        Require(e.View.FrontFloors,"slope cutaway on a combat area");
        Flip(e,"Cutaway");
        Require(!e.View.FrontFloors && e.View.Grades && e.View.LowArea==low,"depth changes do not change measurements");
        Flip(e,"Cutaway");
        Require(w.Ground.Points.Where((p,j)=>p.Y!=w.Ground.Original[j].Y).Select(e.View.Cam.Project)
            .All(v=>v.Z>0 && v.X>0 && v.Y>0 && v.X<e.View.Cam.W && v.Y<e.View.Cam.H),"top view frames full grade");
        Screen(e,Path.Combine(root,"steppe-slopes.png"),1450,900);
        Flip(e,"Before");
        Require(e.View.Grades && e.View.LowArea<low && Math.Abs(metrics.Before.Under10-e.View.LowArea)<.01 &&
                e.View.Pixels.Where((p,i)=>p!=grade[i]).Count()>1000,"slope comparison changes the ground picture");
        Screen(e,Path.Combine(root,"steppe-original.png"),1450,900);
        Flip(e,"Before");Flip(e,"Compare");Press(e,"Locate");
        var spots=FloorMetrics.Spots(w);
        var frame=e.UI<Image>("StockFrame");
        var viewport=e.UI<Grid>("Viewport");
        var clip=frame.Clip.Bounds;
        var yaw=e.View.Cam.Yaw;
        Require(e.UI<Grid>("CompareLayer").Visibility==Visibility.Visible && frame.Source!=null && e.View.HideSelection &&
            Math.Abs(clip.Width-viewport.ActualWidth/2)<1 && e.UI<TextBlock>("GradeShare").Text.Contains("→"),"X shares a camera and clips stock");
        Require(spots.Length>1 && e.View.Selected==spots[0].Face && (e.View.Cam.Pivot-spots[0].Center).Length<.01 &&
            e.UI<TextBlock>("Status").Text.Contains("Slope "),"N locates the first changed face");
        var finger=new Point(clip.Width,clip.Height*.5);
        e.PointerDown(finger,MouseButton.Left,ModifierKeys.None);
        e.PointerMove(finger+new Vector(97,28));e.EndDrag(false);
        Require(Math.Abs(frame.Clip.Bounds.Width-clip.Width-97)<.1 && yaw==e.View.Cam.Yaw,"divider drag is isolated from orbit");
        Screen(e,Path.Combine(root,"steppe-compare.png"),1450,900);
        e.PointerDown(finger,MouseButton.Left,ModifierKeys.None);
        e.PointerMove(finger+new Vector(21,46));e.EndDrag(false);
        Require(yaw!=e.View.Cam.Yaw && Math.Abs(frame.Clip.Bounds.Width-clip.Width-97)<.1,"orbit without moving the divider");
        Press(e,"Locate");Require(e.View.Selected==spots[1].Face,"N advances through the changes");
        Flip(e,"Navigate");
        Require(!e.View.HideSelection && frame.Source==null && !e.UI<TextBlock>("GradeShare").Text.Contains("→"),"space exits comparison");
        Require(e.UI<TextBlock>("Coordinates").Text.StartsWith("Face "+spots[1].Face+" "),"location matches the changed face");
        Flip(e,"Compare");Flip(e,"Before");
        Require(!e.View.HideSelection && frame.Source==null && e.View.Before,"B shows the complete original");
        Flip(e,"Before");Flip(e,"GradeMap");Flip(e,"Compare");Flip(e,"Compare");
        Require(!e.View.Before && !e.View.Grades && !e.View.HideSelection && Project.From(w).EditSha==project.EditSha &&
            w.Undo.Count==1 && !e.UI<ToggleButton>("Navigate").IsChecked.Value,"comparison never paints or changes history");
        Press(e,"Steppe");
        Require(e.FloorSelection()[w.Area.Id].EditSha==project.EditSha && e.UI<Button>("FloorAll").IsEnabled,
            "the pack includes the current floor by default");
        Press(e,"ResetPicks");
        Require(e.FloorSelection()[w.Area.Id]==null && e.UI<TextBlock>("FloorNote").Text.Contains("overrides"),
            "explicit preset overrides the viewport");
        Press(e,"ActiveFloor");
        Require(e.FloorSelection()[w.Area.Id].EditSha==project.EditSha,"explicit snapshot");
        Screen(e,Path.Combine(root,"steppe-snapshot.png"),1050,645);
        Press(e,"CloseSteppe");Flip(e,"Compare");Press(e,"Undo");
        Require(!e.View.HideSelection && !e.UI<ToggleButton>("Compare").IsEnabled && frame.Source==null,"last undo clears comparison");
        Require(!w.Dirty && w.Ground.Changes==0 && e.UI<Button>("Example").IsEnabled,
            "grade undo restores unmodified source");
        Require(e.FloorSelection()[w.Area.Id].EditSha==project.EditSha,"snapshot stays frozen after viewport undo");
        Press(e,"Example");
        Require(Project.From(w).EditSha==project.EditSha,"single-area grade matches catalog preset");
        Press(e,"Undo");Press(e,"Redo");
        Require(Project.From(w).EditSha==project.EditSha,"redo replays exact grade");
        foreach(var region in new[]{"USA","EUR","JPN"}) {
            Flip(e,region);
            Require(e.World.Source.Game.Region==region && Project.From(e.World).EditSha==project.EditSha,"regional UI selection "+region);
            MatchScene(w,e.World,"combat profile switch");
        }
        Press(e,"Undo");Press(e,"Locate");
        Require(e.View.Vertex==w.Site && e.View.Cam.Pivot.Equals(w.Center),"area-specific site camera");
        Press(e,"Top");Flip(e,"Assist");
        var cursor=Pixel(e,e.World.Center);
        e.PointerDown(cursor,MouseButton.Left,ModifierKeys.None);e.TickBrush(.11f);e.EndDrag(false);
        Require(e.World.Ground.Changes>0 && e.World.Surface.Changes>0 && CheckResult.Run(e.World).Ok,
            "mouse edit in area 7 "+e.UI<TextBlock>("Status").Text);
        Screen(e,Path.Combine(root,"steppe-brush.png"),1340,820);
        Press(e,"Undo");
        int outside=Enumerable.Range(0,e.World.Border.Length).First(i=>!e.World.Border[i] && !e.World.Rules.Allowed(i));
        var ground=e.World.Ground;
        ground.Points[outside].Y+=30;e.World.Synchronize();
        Press(e,"Steppe");
        Require(e.FloorSelection()[w.Area.Id].Edits.Single().Vertex==outside && !e.UI<Button>("FloorAll").IsEnabled &&
            !e.UI<Button>("FloorOne").IsEnabled && e.UI<TextBlock>("FloorNote").Text.Contains("Fit to patch"),
            "a free edit outside the export area never silently becomes a preset");
        var activeRow=rows.Children.Cast<DockPanel>().Single(b=>b.Children.OfType<Button>().Any(btn=>(string)btn.Tag==w.Area.Id));
        var enabled=activeRow.Children.OfType<CheckBox>().Single();
        enabled.IsChecked=false;enabled.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
        Require(e.UI<Button>("FloorAll").IsEnabled && !e.FloorSelection().ContainsKey(w.Area.Id),"unchecking a draft allows the other rows");
        Press(e,"ResetPicks");Press(e,"CloseSteppe");
        ground.Points[outside]=ground.Original[outside];e.World.Synchronize();
        var maps=e.UI<ListBox>("Maps");
        foreach(var rule in AreaRules.Combat) {
            maps.SelectedItem=maps.Items.Cast<ListBoxItem>().Single(item=>item.Tag is Area && ((Area)item.Tag).Id==rule.Id);
            Require(e.World.Area.Id==rule.Id && e.World.Site==e.View.Vertex && e.World.Writable,"select "+rule.Id);
            var cam=e.View.Cam;
            V hit;int vertex;
            int face=e.View.Pick(e.World.Ground,cam.W*.5f,cam.H*.5f,out hit,out vertex);
            Require(face>=0 && vertex==e.World.Site && (hit-e.World.Center).Length<.1f &&
                Math.Abs(cam.Distance-1/e.View.Depth[cam.W/2+cam.H/2*cam.W])<45,"clear opening camera "+rule.Id);
            Press(e,"Locate");Press(e,"Top");
            Require(e.UI<TextBlock>("Coordinates").Text.Contains("Site "+rule.Focus+" "),"HUD focus "+rule.Id);
        }
        maps.SelectedItem=maps.Items.Cast<ListBoxItem>().Single(item=>item.Tag is Area && ((Area)item.Tag).Id=="m01a05");
        Require(!e.World.Writable && !e.UI<Button>("Example").IsEnabled,"tilting area stays read only");
        e.Window.Close();
        Console.WriteLine("Steppe UI   panel, preview, angle palette, undo, region switch, mouse and seven local sites");
    }
    static byte[] Unzip(string file,string key) {
        using(var zip=ZipFile.OpenRead(file)) {
            var e=zip.Entries.Single(item=>item.Name==key);
            using(var reader=new BinaryReader(e.Open()))return reader.ReadBytes((int)e.Length);
        }
    }
    static void TestCutaway(Scene world) {
        var g=world.Ground;
        var view=new Renderer {Grades=true,HideSelection=true};
        view.Cam.Yaw=0;view.Cam.Pitch=(float)(Math.PI/2);view.Cam.Distance=2580;
        int covered=0,focused=0,tight=0,adjusted=0;
        var spots=FloorMetrics.Spots(world);
        foreach(var spot in spots) {
            view.Cam.Pivot=spot.Center;
            V hit;int vertex;
            view.Before=false;view.Cutaway=false;
            view.Render(world,320,224);
            if(view.Pick(g,160,112,out hit,out vertex)!=spot.Face)covered++;
            view.Cutaway=true;
            foreach(bool stock in new[]{false,true}) {
                view.Before=stock;
                view.Render(world,320,224);
                int face=view.Pick(g,160,112,out hit,out vertex);
                int rgb=Renderer.GradeColor(stock?spot.Before:spot.After);
                Require(face==spot.Face && view.Pixels[112*320+160]==rgb,"pick and slope at "+world.Area.Id+" "+spot.Face);
            }
        }
        var model=new Renderer{HideSelection=true,ShowGround=false};
        foreach(bool stock in new[]{false,true}) {
            view.Before=stock;view.Cutaway=true;view.Render(world,500,400);
            var points=stock?g.Original:g.Points;
            foreach(var angles in new[]{new[]{1.5707963f,0f,1230f},new[]{.72f,3.63f,1230f},new[]{1.2f,5.4f,800f}})
                foreach(int id in world.Rules.Sites) {
                    var cam=view.Cam;
                    cam.Pivot=points[id];cam.Yaw=angles[1];cam.Pitch=angles[0];cam.Distance=angles[2];cam.Set(500,400);
                    V hit;int vertex;
                    int f=view.Pick(g,250,200,out hit,out vertex);
                    Require(f>=0 && vertex==id && (hit-points[id]).Length<.1f,"shared-vertex pick "+world.Area.Id+" "+id);
                }
        }
        foreach(bool top in new[]{true,false})foreach(var spot in spots) {
            var cam=model.Cam;
            float pitch=top?(float)(Math.PI/2):1.03f,yaw=top?0:3.63f;
            cam.Pivot=spot.Center;cam.Pitch=pitch;cam.Yaw=yaw;cam.Distance=2580;
            if(!ChangeCamera.Fit(world,spot,ref cam.Pitch,ref cam.Yaw,ref cam.Distance)) {
                tight++;
                continue;
            }
            if(cam.Distance!=2580 || cam.Pitch!=pitch || cam.Yaw!=yaw)adjusted++;
            model.Render(world,321,221);
            V hit;int vertex;
            Require(model.Pick(g,160.5f,110.5f,out hit,out vertex)==spot.Face &&
                Math.Abs(cam.Distance-1/model.Depth[160+110*321])<=55,"focused ground and visible model "+world.Area.Id+" "+spot.Face);
            focused++;
        }
        if(world.Area.Id=="m01a09")Require(covered>0,"stacked surface regression");
        Console.WriteLine("Cutaway   {0}   {1} spots, {2} covered at ordinary depth",world.Area.Id,spots.Length,covered);
        Console.WriteLine("Camera   {0}   {1} clear, {2} adjusted, {3} cutaway",world.Area.Id,focused,adjusted,tight);
    }
    static void TestSteppe(string root) {
        var two=new FloorStep(2,1);
        two.Clip(new[]{0,1},new[]{-1.0,-1.0},0,true);
        two.Clip(new[]{0},new[]{1.0},.4,false);
        two.Clip(new[]{1},new[]{1.0},.6,false);
        var solution=two.Solve(1);
        Require(solution!=null && Math.Abs(solution[0]-.4)<1e-7 && Math.Abs(solution[1]-.6)<1e-7,"joint height solution");
        two.Clip(new[]{0},new[]{1.0},.39,false);
        Require(two.Solve(1)==null,"infeasible height target");
        Require(Math.Abs(FloorFold.Degrees(new Gradient{SlopeX=1},new Gradient{SlopeX=-1})-90)<1e-7,"face normal angle");
        var profiles=Profile.All.Select(Source.Default).ToArray();
        var s=profiles[0];var lib=new SourceLibrary();
        foreach(var p in profiles)lib.Remember(p);
        Require(AreaRules.Combat.Count()==7 && AreaRules.Get("m01a05")==null && AreaRules.Get("m01a10")==null,"combat area scope");
        var presets=AreaRules.Combat.ToDictionary(r=>r.Id,r=>(Project)null);
        string result=Output.Steppe(s,lib,presets,root,true,false);
        string sd=Output.Steppe(s,lib,presets,root,true,true);
        var projects=new Dictionary<string,Project>();
        var report=new List<object>();
        var sheets=new FloorSheets(root);
        foreach(var r in AreaRules.Combat) {
            string key=r.Id;
            var common=Project.Read(Path.Combine(result,"projects",key+".terrain"));
            projects.Add(key,common);
            Require(common.EditSha==Project.Read(Path.Combine(sd,"projects",key+".terrain")).EditSha,"platform agreement "+key);
            var baseline=common.Open(s);
            TestCutaway(baseline);
            sheets.Make(baseline);
            foreach(var profile in profiles) {
                var world=Combat(profile,r);
                var measurement=world.GradeFloor();
                var check=CheckResult.Run(world);
                Require(check.Ok && world.Dirty && world.Undo.Count==1,"independent grade "+key);
                Require(Project.From(world).EditSha==common.EditSha && world.Site==r.Focus,"portable identity "+key);
                MatchScene(world,baseline,"same native heights "+key);
                Require(measurement.After.MeanDegrees<measurement.Before.MeanDegrees &&
                    measurement.After.Under10>measurement.Before.Under10 && measurement.LostBands==0,"gentler ground "+key);
                var folds=measurement.Folds;
                Require(folds.Improved && folds.Edges>100 && folds.MaxIncrease<=5 &&
                    folds.MeanAfter<folds.MeanBefore && folds.RmsAfter<folds.RmsBefore,"smoother joins "+key);
                foreach(var edge in world.Folds) {
                    var p=world.Ground.Points;
                    var dot=edge.Left.Cross(p).Unit.Dot(edge.Right.Cross(p).Unit);
                    var actual=Math.Acos(Math.Min(1,Math.Max(-1,dot)))*180/Math.PI;
                    Require(actual<=Math.Min(edge.Angle+5,Math.Max(22,edge.Angle))+.003,"ground fold "+key);
                }
                if(key=="m01a07")Require(measurement.After.Largest10>measurement.Before.Largest10*2.4,"connected floor in 07");
                Require(world.Ground.Fixed.Select((fixedPoint,i)=>!fixedPoint || world.Ground.Points[i].Equals(world.Ground.Original[i])).All(x=>x),
                    "fixed ground "+key);
                var history=world.Undo.Count;
                Fails(()=>world.GradeFloor(),"protect the current edit");
                Require(history==world.Undo.Count && Project.From(world).EditSha==common.EditSha,"unchanged after grade refusal");
                world.History(false);
                Require(world.Ground.Changes==0 && world.Surface.Changes==0 && world.Shell.Changes==0,"full undo "+key);
                world.History(true);
                MatchScene(world,baseline,"full redo "+key);
                report.Add(new {region=profile.Game.Region,area=key,edit=common.EditSha,geometry=r.Geometry,sites=r.Sites.Length,
                    protectedGround=world.Ground.Fixed.Count(v=>v),protectedShell=world.Shell.Fixed.Count(v=>v),checks=check,metrics=measurement});
            }
            var masked=Combat(s,r);
            int chosen=common.Edits.OrderByDescending(t=>Math.Abs(t.Y-masked.Ground.Original[t.Vertex].Y)).First().Vertex;
            masked.Mask[chosen]=true;
            Require(masked.GradeFloor().Folds.Improved,"masked floor bends "+key);
            Require(masked.Mask[chosen] && masked.Ground.Original[chosen].Equals(masked.Ground.Points[chosen]) &&
                CheckResult.Run(masked).Ok,"protected vertex "+key);
            masked.History(false);
            Require(masked.Mask[chosen] && masked.Ground.Changes==0,"mask survives undo");
            foreach(int i in r.Sites)masked.Mask[i]=true;
            Fails(()=>masked.GradeFloor(),"all masked "+key);
            Require(masked.Ground.Changes==0 && masked.Undo.Count==0,"mask refusal is atomic");
        }
        sheets.Index();
        File.WriteAllText(Path.Combine(root,"steppe-tests.json"),Bin.Json(report));
        var active=projects["m01a04"].Open(profiles[1]);
        string scratch=Path.Combine(root,"steppe-checks");
        var single=Output.Patch(active,scratch,false);
        Require(single.EndsWith("USA-m01a04-Azahar") && File.Exists(single+".zip"),"single-area archive name");
        var combo=new Dictionary<string,Project>{{"m01a04",projects["m01a04"]},{"m01a08",projects["m01a08"]}};
        string pair=Output.Steppe(profiles[1],lib,combo,scratch,false,false);
        string archive=Path.Combine(pair,"USA-Steppe-Azahar.zip");
        using(var z=ZipFile.OpenRead(archive))Require(z.Entries.Count==3,"two areas share a single m01.arc");
        Require(Unzip(archive,"m01a04.arc").SequenceEqual(Unzip(single+".zip","m01a04.arc")),"single and combined visuals");
        var shared=new Arc(Unzip(archive,"m01.arc"));
        var original=active.Shared;
        var all=new Arc(Unzip(Path.Combine(result,"USA-Steppe-Azahar.zip"),"m01.arc"));
        foreach(var item in original.Entries.Where(m=>m.Type==Entry.SBC)) {
            bool chosen=combo.Keys.Any(k=>item.Leaf.StartsWith(k+"d-a-"));
            var expected=chosen?all:original;
            Require(shared.Raw(shared.Find(item.Type,item.Leaf)).SequenceEqual(expected.Raw(expected.Find(item.Type,item.Leaf))),
                "subset collision "+item.Id);
        }
        var duplicate=Output.Steppe(profiles[1],lib,combo,scratch,false,false);
        Require(duplicate!=pair && File.Exists(archive),"fresh folder on repeat");
        string overlay=Path.Combine(scratch,"previous");
        string sourceFile=Path.Combine(overlay,"loc","data","m01a08.arc");
        Directory.CreateDirectory(Path.GetDirectoryName(sourceFile));File.WriteAllText(sourceFile,"test overlay");
        Require(Output.Conflict(active,overlay,combo.Keys.ToArray()).Contains("m01a08.arc"),"subset conflict");
        Fails(()=>Output.Backup(active,overlay,Path.Combine(overlay,"backup"),combo.Keys.ToArray()),"cannot write into a custom overlay");
        Fails(()=>Output.Backup(active,overlay,overlay,combo.Keys.ToArray()),"cannot write at an overlay root");
        Require(!Directory.Exists(Path.Combine(overlay,"backup")),"failed backup leaves overlay unchanged");
        string backup=Output.Backup(active,overlay,scratch,combo.Keys.ToArray());
        Require(File.ReadAllText(Path.Combine(backup,"previous","loc","data","m01a08.arc"))=="test overlay" &&
            File.ReadAllText(sourceFile)=="test overlay" && File.ReadAllText(Path.Combine(backup,"backup.json")).Contains("m01a04.arc"),
            "subset backup and absent paths");
        string refused=Path.Combine(scratch,"refused");
        Fails(()=>Output.Steppe(s,lib,presets,Path.Combine(refused,"load","mods"),true,false),"live deployment refusal");
        Fails(()=>Output.Steppe(s,lib,new Dictionary<string,Project>{{"m01a05",null}},refused,false,false),"tilting area blocked");
        Fails(()=>Output.Steppe(s,lib,new Dictionary<string,Project>(),refused,false,false),"empty selection blocked");
        Fails(()=>Output.Steppe(s,lib,new Dictionary<string,Project>{{"m01a04",projects["m01a02"]}},refused,false,false),"swapped project blocked");
        var bad=lib.Copy();
        string extracted=Path.Combine(scratch,"unverified",profiles[2].Game.Title,"loc","data");
        Directory.CreateDirectory(extracted);
        File.WriteAllBytes(Path.Combine(extracted,"m01.arc"),profiles[2].Areas.First(a=>a.Id=="m01a02").Shared.Read());
        File.WriteAllBytes(Path.Combine(extracted,"m01a02.arc"),profiles[2].Areas.First(a=>a.Id=="m01a02").Visual.Read());
        bad.Remember(Source.Open(Path.GetFullPath(Path.Combine(extracted,"..","..")),profiles[2].Game,null));
        Fails(()=>Output.Steppe(s,bad,combo,refused,true,false),"unverified foreign target rejected before writing");
        Require(!Directory.Exists(refused),"no partial regional output");
        var editor=new Editor();editor.Start(Path.Combine(result,"projects","m01a07.terrain"));
        Require(!editor.World.Dirty && editor.World.Area.Id=="m01a07","reopened staged project");
        Press(editor,"Steppe");editor.UseProjects(projects.Values.ToArray());
        Require(editor.FloorSelection().All(k=>k.Value.EditSha==projects[k.Key].EditSha),"all seven shared projects reload");
        Fails(()=>editor.UseProjects(new[]{projects["m01a04"],projects["m01a04"]}),"duplicate project refusal");
        Press(editor,"CloseSteppe");
        editor.ShowSteppeResult(result,true,false,7);
        Screen(editor,Path.Combine(root,"steppe-result.png"),1280,780);
        Press(editor,"CloseExport");
        editor.Window.Close();
        Console.WriteLine("Steppe   21 source grades, protected sites, both combined sets, single area, subset, backups and rejection cases");
    }
}
}
