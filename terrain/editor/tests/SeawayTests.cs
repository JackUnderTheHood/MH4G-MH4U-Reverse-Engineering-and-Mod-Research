using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static partial class Tests {
    static void TestSeaway(string root) {
        var s=Source.Default(Profile.All[0]);
        var lib=new SourceLibrary();
        foreach(var profile in Profile.All)TestSeawayOverlay(root,Source.Default(profile));
        var p=new SeawayPlan{KeepSteppe=true};
        var file=Path.Combine(root,"Seaway.mhice");
        Fails(()=>new SeawayRoom(s,6),"no implicit third room");
        Fails(()=>p.Configure(9,-1,LightOptions.Default),"negative grade");
        Fails(()=>p.Configure(3,101,LightOptions.Default),"overshoot");
        Fails(()=>p.Save(s,file+".terrain"),"wrong plan extension");
        p.Save(s,file);var saved=p.Digest();
        p.Configure(3,46,new LightOptions(true,81,-10,56));
        p.Save(s,file);
        var q=SeawayPlan.Read(file);
        Require(q.Amount(3)==46 && q.Amount(9)==100 && q.Lighting(3).Exposure==-10 &&
            q.Digest()==p.Digest() && q.Digest()!=saved && q.KeepSteppe,"portable two-room plan");
        var copy=q.Copy();copy.Light[0][2]=33;copy.Grade[1]=0;
        Require(p.Digest()==q.Digest() && copy.Digest()!=p.Digest(),"deep copy lighting and grade arrays");
        File.WriteAllText(file,File.ReadAllText(file).Replace(q.Checksum,"bad"));
        Fails(()=>SeawayPlan.Read(file),"reject modified checksum");
        p.Grade[0]=p.Grade[1]=0;
        Fails(()=>Output.Seaway(s,lib,p,root,false,false),"empty export");
        p.Grade[1]=73;
        Fails(()=>Output.Seaway(s,lib,p,Path.Combine(root,"load","mods","test"),false,false),"protected destination");
        var patch=Output.Seaway(s,lib,p,root,false,false);
        var plan=SeawayPlan.Read(Path.Combine(patch,"Seaway.mhice"));
        Require(plan.Digest()==p.Digest(),"read exported plan");
        using(var zip=ZipFile.OpenRead(Directory.GetFiles(patch,"*.zip").Single())){
            Require(zip.Entries.Count==5 && zip.Entries.All(e=>e.FullName.StartsWith("load/mods/"+s.Game.Title+"/romfs/")) &&
                zip.Entries.Any(e=>e.Name=="m04a09.arc") && !zip.Entries.Any(e=>e.Name=="m04a03.arc" || e.Name.StartsWith("m01")),
                "single-room companion has no Steppe map or Seaway 03 archive");
        }
        p.KeepSteppe=false;p.Grade[1]=0;p.Grade[0]=1;
        patch=Output.Seaway(s,lib,p,root,true,false);
        using(var zip=ZipFile.OpenRead(Directory.GetFiles(patch,"*.zip").Single())){
            Require(zip.Entries.Count==5 && zip.Entries.All(e=>e.FullName.StartsWith("luma/titles/"+s.Game.Title+"/romfs/")) &&
                zip.Entries.Any(e=>e.Name=="m04a03.arc") && zip.Entries.All(e=>e.Name!="m04a09.arc"),"single-room Luma output");
        }
        var editor=new Editor();editor.Load(s);
        var panel=new SeawayPanel(editor,new SeawayPlan{KeepSteppe=true});
        foreach(var game in Profile.All){
            var source=Source.Default(game);
            foreach(int n in SeawayPlan.Numbers){
                var r=new SeawayRoom(source,n);
                Require(r.Anchor==(n==3?6:3) && r.Pairs.Count==(n==3?16:26),"native ledges and anchor");
                var world=r.World;
                var members=world.Layers.Values.Cast<Mesh>().Concat(new[]{r.Model}).ToList();
                var solved=members.Select(m=>(V[])m.Points.Clone()).ToArray();
                string lit=r.Model.Lighting.Digest();
                Fails(()=>r.SetGrade(102),"bounded grade");
                r.SetGrade(0);
                Require(members.All(m=>m.Points.SequenceEqual(m.Original)) && r.AreaInfo().SequenceEqual(world.Shared.Raw(r.Info))
                    && r.Items.All(item=>item.Position.Equals(item.Original))
                    && (n!=3 || r.FallZones().SequenceEqual(world.Visual.Raw(r.CameraZones))),"lossless grade zero");
                var anchor=r.Gates.Single(g=>g.Arrival && g.Peer==r.Anchor);
                var p0=r.Ground.Original;var p1=r.Ground.Points;
                for(int amount=1;amount<=100;amount+=game==Profile.All[0]?1:33){
                    r.SetGrade(amount);
                    Require(r.Routes[anchor].Equals(anchor.Position),"do not move the reference arrival");
                    Require(r.Pairs.All(pair=>Math.Abs((p1[pair[1]].Y-p1[pair[0]].Y)-(p0[pair[1]].Y-p0[pair[0]].Y))<.002),
                        "preserve native rise at every grade");
                    Require(members.All(m=>m.Faces.All(t=>{
                        V normal=t.Cross(m.Original);
                        return normal.Length<.0001 || normal.Dot(t.Cross(m.Points))>0;
                    })),"no reversed nondegenerate face in "+n+" at "+amount);
                    if(game==Profile.All[0] && (amount%25==0 || amount==1 || amount==99)){
                        foreach(var layer in world.Layers.Values)
                            Require(layer.EncodeField(levelRoom:true,seaway:true).Length==layer.Member.Size,"encoded field size");
                        var mod=FieldStreams.EncodeModel(r.Model,levelRoom:true,seaway:true);
                        r.Model.Lighting.Write(mod);
                        Require(r.Model.Lighting.Changed>0,"nonempty RGB correction at "+amount);
                    }
                }
                Require(members.Select((m,i)=>m.Points.SequenceEqual(solved[i])).All(match=>match) && lit==r.Model.Lighting.Digest(),
                    "no cumulative changes after 0 to 100 sweep");
                Require(r.Gates.Where(g=>g.Arrival).All(g=>Math.Abs(r.Bed(g.Position,true)-r.Datum)<.005),"landing surfaces");
                Require(r.Drops.All(d=>Math.Abs(p1[r.DropRims[d.Key]].Y-p0[r.DropRims[d.Key]].Y-d.Value)<.002),"drop rims");
                if(game==Profile.All[0])TestSeawayView(root,panel,r);
                Console.WriteLine("Frozen Seaway {0} 0{1}   datum {2:F3}, {3} paired rises, {4} routes, {5} sites",
                    game.Region,n,r.Datum,r.Pairs.Count,r.Routes.Count,r.Items.Length);
            }
        }
        panel.History(false);
        Require(panel.Room.Number==9 && panel.Plan.Amount(9)==100,"undo current room");
        panel.History(false);
        Require(panel.Room.Number==3 && panel.Plan.Amount(3)==100,"undo prior room");
        panel.History(true);panel.History(true);
        Require(panel.Room.Number==9 && panel.Plan.Grade.All(i=>i==68),"redo across both rooms");
    }

    static void TestSeawayOverlay(string root,Source source) {
        string region=source.Game.Region;
        string scratch=Path.Combine(root,"overlay-fixture",source.Game.Title);
        string overlay=Path.Combine(scratch,"romfs");
        Directory.CreateDirectory(overlay);
        string report;
        Require(Output.MatchSeaway(source,overlay,out report)==false,"empty overlay matches stock mode");
        string blank=Output.BackupSeaway(source,overlay,root);
        Require(!Directory.Exists(Path.Combine(blank,"previous")) && File.Exists(Path.Combine(blank,"backup.json")),
                "backup tracks all absent files");
        Fails(()=>Output.BackupSeaway(source,overlay,Path.Combine(overlay,"backup")),"backup outside overlay");
        Fails(()=>Output.MatchSeaway(source,scratch,out report),"reject title folder");
        Fails(()=>Output.MatchSeaway(Source.Default(Profile.All[region=="JPN"?1:0]),overlay,out report),"reject wrong region");
        foreach(string variant in new[]{"Lit04","Lit"}){
            var dir=Directory.GetDirectories("exports/Steppe-Fields-v0.8.3","*-Ford04-"+variant+"-Azahar-all").Single();
            string fixture=Path.Combine(root,"ford-overlay",region,variant);
            ZipFile.ExtractToDirectory(Directory.GetFiles(dir,region+"-*.zip").Single(),fixture);
            string ford=Path.Combine(fixture,"load","mods",source.Game.Title,"romfs");
            Require(!Output.MatchSeaway(source,ford,out report).HasValue && report.Contains("0.8.3 ford"),
                "Do not apply Steppe081 placement data to a ford "+region+" "+variant);
            var plan=new AreaPlan();plan.Select(17,18);
            Fails(()=>Output.MatchAreas(source,plan,ford),"Guard the ford in terrain sets");
        }
        var archive=Path.Combine("exports","Steppe-Fields-v0.8.1");
        foreach(string preset in new[]{"Lit04","Lit"}){
            string folder=Directory.GetDirectories(archive,"*-Seltas-Native04-"+preset+"-Azahar-all").Single();
            string file=Directory.GetFiles(folder,region+"-*.zip").Single();
            string sample=Path.Combine(root,"samples",region,preset);
            ZipFile.ExtractToDirectory(file,sample);
            string previous=Path.Combine(sample,"load","mods",source.Game.Title,"romfs");
            Require(Output.MatchSeaway(source,previous,out report)==true,"accepted Steppe overlay "+region+" "+preset);
            if(preset!="Lit04")continue;
            string backup=Output.BackupSeaway(source,previous,root);
            var saved=Directory.GetFiles(Path.Combine(backup,"previous"),"*",SearchOption.AllDirectories);
            Require(saved.Length==3 && saved.All(f=>!Path.GetFileName(f).StartsWith("m0")),"only actors existed");
            string enemy=Path.Combine(previous,"data","em_data.arc");
            var bytes=File.ReadAllBytes(enemy);
            Require(File.ReadAllBytes(Path.Combine(backup,"previous","data","em_data.arc")).SequenceEqual(bytes),"backup exact");
            var changed=(byte[])bytes.Clone();changed[changed.Length-1]^=1;
            File.WriteAllBytes(enemy,changed);
            Require(!Output.MatchSeaway(source,previous,out report).HasValue,"unknown actor mismatch");
            File.WriteAllBytes(enemy,bytes);
            var active=Path.Combine(previous,source.StagePrefix+"m04.arc");
            File.WriteAllBytes(active,new byte[]{1,2,3,4});
            Require(!Output.MatchSeaway(source,previous,out report).HasValue,"already installed map needs review");
        }
        Console.WriteLine("Overlay   "+region+"   matched stock and both 0.8.1 sets, rejected partial and conflicting fixtures");
    }

    static void TestSeawayView(string root,SeawayPanel panel,SeawayRoom r) {
        panel.Show(r);
        int n=r.Number;
        var grid=(Grid)panel.Window.Content;
        var host=panel.Find<Grid>("Host");
        foreach(int width in new[]{1024,1392}){
            int height=width==1024?660:868;
            grid.Measure(new Size(width,height));grid.Arrange(new Rect(0,0,width,height));grid.UpdateLayout();
            Require(host.ActualWidth>=320 && host.ActualHeight>=300,"usable Seaway canvas");
            panel.Render((int)host.ActualWidth,(int)host.ActualHeight);
            grid.UpdateLayout();
            var image=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
            image.Render(grid);
            var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(image));
            using(var output=File.Create(Path.Combine(root,"Seaway-0"+n+"-"+width+".png")))png.Save(output);
        }
        Action refresh=()=>panel.Render(576,378);
        refresh();
        var pixels=(int[])panel.View.Pixels.Clone();var depth=(float[])panel.View.Depth.Clone();
        var light=panel.Find<ToggleButton>("LightBase");var original=panel.Find<ToggleButton>("Original");
        light.IsChecked=true;refresh();
        int delta=pixels.Zip(panel.View.Pixels,(a,b)=>a!=b?1:0).Sum();
        Require(delta>300 && depth.SequenceEqual(panel.View.Depth),"RGB preview changes colour only");
        light.IsChecked=false;original.IsChecked=true;refresh();
        Require(!depth.SequenceEqual(panel.View.Depth),"original geometry comparison");
        var slope=panel.Find<ToggleButton>("Slope");slope.IsChecked=true;refresh();
        double old=panel.View.LowArea/panel.View.GradeArea;
        original.IsChecked=false;refresh();
        double next=panel.View.LowArea/panel.View.GradeArea;
        Console.WriteLine("Area 0{0}   <=10 degrees {1:P2} to {2:P2}, RGB preview changed {3} pixels",n,old,next,delta);
        Require(next>.80 && next>old,"playable grade preview excludes the lower safety plane");
        slope.IsChecked=false;
        foreach(var exit in r.Gates.Where(g=>!g.Arrival)){
            panel.Approach(exit.Peer,false);refresh();
            if(exit.Peer==1){panel.Approach(1,true);refresh();}
            Require(panel.Find<TextBlock>("RouteInfo").Text.Contains("Exit Y") &&
                panel.Find<Canvas>("Pins").Children.Count>=2,"visible route marker");
        }
        foreach(var gate in r.Gates){
            panel.CycleRoute(1);refresh();
            Require(panel.Find<Canvas>("Pins").Children.Count>=2,"route cycle");
        }
        foreach(string key in new[]{"g00-shell","w00-shell","cam",""}){
            panel.CycleLayer();refresh();
            Require(key==""?panel.View.Extra.Count==0:panel.View.Extra.SetEquals(new[]{key}),"extra overlay cycle");
        }
        for(int j=0;j<(n==3?4:5);j++){panel.Ledge();refresh();}
        for(int j=0;j<r.Items.Length;j++){panel.Item();refresh();}
        panel.ResetCamera(false);refresh();
        var split=panel.Find<ToggleButton>("Split");
        var fingerprint=panel.Plan.Digest();
        split.IsChecked=true;refresh();
        Require(panel.Comparison.Before && !panel.View.Before &&
            !panel.Comparison.Depth.SequenceEqual(panel.View.Depth),"terrain wipe");
        panel.SetDivider(.32);
        Require(Math.Abs(panel.Find<Image>("Before").Clip.Bounds.Width-.32*host.ActualWidth)<1,"live divider");
        light.IsChecked=true;refresh();
        Require(!panel.Comparison.Before && panel.Comparison.BaseLight && !panel.View.BaseLight &&
            panel.Comparison.Depth.SequenceEqual(panel.View.Depth) && !panel.Comparison.Pixels.SequenceEqual(panel.View.Pixels),
            "shading wipe holds exact depth");
        light.IsChecked=false;panel.SetDivider(.67);refresh();
        panel.Pick(new Point(host.ActualWidth*.5,host.ActualHeight*.5));refresh();
        Require(panel.Find<TextBlock>("Contact").Visibility==Visibility.Visible &&
            panel.Find<TextBlock>("Contact").Text.Contains("Skin minus floor") && panel.Plan.Digest()==fingerprint,
            "double-click on original half inspects floor without changing plan");
        Require(panel.Find<TextBlock>("Contact").Text.Contains("Shell minus floor") &&
                panel.Find<TextBlock>("Contact").Text.Contains("Slope"),"both surfaces and grade reported");
        panel.SetDivider(.5);split.IsChecked=false;
        panel.ResetCamera(true);refresh();
        var grade=panel.Find<Slider>("Grade");
        panel.StartLevelDrag(180);
        panel.DragLevel(370);panel.DragLevel(380);refresh();
        Require(panel.Plan.Amount(n)==0 && r.Percent==0,"drag to restore");
        panel.DragLevel(346);panel.EndLevelDrag(true);refresh();
        Require(panel.Plan.Digest()==fingerprint && r.Percent==100,"escape restores original plan");
        panel.StartLevelDrag(110);
        panel.DragLevel(140);panel.DragLevel(175);panel.DragLevel(210);
        panel.EndLevelDrag(false);refresh();
        Require(grade.Value==50 && r.Percent==50,"one drag changes all linked surfaces");
        panel.History(false);
        Require(panel.Plan.Digest()==fingerprint && r.Percent==100,"entire drag undone in one step");
        panel.StartLevelDrag(250);panel.DragLevel(310);panel.EndLevelDrag(true);
        panel.History(true);
        Require(panel.Plan.Amount(n)==50 && r.Percent==50,"cancel preserves redo");
        panel.StartLevelDrag(200);panel.DragLevel(20);panel.EndLevelDrag(true);
        panel.History(false);
        Require(panel.Plan.Digest()==fingerprint,"return to full plan");
        grade.Value=68;
        Require(r.Percent==68 && panel.Plan.Amount(n)==68,"two-way grade control");
        panel.History(false);Require(grade.Value==100 && r.Percent==100,"undo grade");
        panel.History(true);Require(grade.Value==68 && r.Percent==68,"redo grade");
        panel.Approach(n==3?9:3,true);refresh();
    }
}
}
