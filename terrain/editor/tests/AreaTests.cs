using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace Terrain {
static partial class Tests {
    static void WaitAreas(AreaPanel panel){
        var start=DateTime.UtcNow;
        while(panel.Working){
            if((DateTime.UtcNow-start).TotalSeconds>=60)throw new TimeoutException("Terrain set rebuild timeout");
            var frame=new DispatcherFrame();
            Dispatcher.CurrentDispatcher.BeginInvoke(DispatcherPriority.ContextIdle,new Action(()=>frame.Continue=false));
            Dispatcher.PushFrame(frame);Thread.Sleep(10);
        }
    }
    static void AreaSnapshot(AreaPanel panel,string root,int w,int h){
        var grid=(Grid)panel.Window.Content;
        var host=panel.Find<Grid>("Host");
        grid.Measure(new Size(w,h));grid.Arrange(new Rect(0,0,w,h));grid.UpdateLayout();
        int width=(int)host.ActualWidth,height=(int)host.ActualHeight;
        Require(width>360 && height>250,"usable map pane");
        panel.Render(width,height);grid.UpdateLayout();
        var export=panel.Find<Button>("Export");
        var xy=export.TranslatePoint(new Point(0,0),grid);
        Require(xy.Y>=0 && xy.Y+export.ActualHeight<=58 && xy.X+export.ActualWidth<w,"export stays in view");
        var bitmap=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);
        bitmap.Render(grid);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bitmap));
        using(var f=File.Create(Path.Combine(root,"terrain-set-"+panel.Code+"-"+w+".png")))png.Save(f);
        Require(panel.View.Pixels.Distinct().Count()>180,"terrain set textured preview");
    }
    static void TestAreaPanel(string root,Source src){
        var prev=SynchronizationContext.Current;
        try{
            SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
            var ed=new Editor();ed.Load(src);
            var plan=new AreaPlan();plan.Select(17,18);
            var panel=new AreaPanel(ed,plan);
            panel.Select(1702);WaitAreas(panel);
            Require(panel.Current!=null && panel.Current.Fit.Code==1702,"field loaded");
            var first=panel.Plan.Digest();
            panel.Edit("Trim",50);WaitAreas(panel);
            Require(panel.Plan.Choice(1702).Trim==50 && panel.Plan.Choice(1802).Trim==50 &&
                Math.Abs(panel.Current.Fit.Datum-panel.Current.Fit.Reference.Y-50)<1,"linked trim changes model");
            panel.History(false);WaitAreas(panel);
            Require(panel.Plan.Digest()==first && panel.Code==1702,"restore whole pair");
            panel.History(true);WaitAreas(panel);
            panel.Find<CheckBox>("Link").IsChecked=false;
            panel.Edit("Trim",25);WaitAreas(panel);
            Require(panel.Plan.Choice(1702).Trim==25 && panel.Plan.Choice(1802).Trim==50,"independent controls");
            panel.Find<CheckBox>("Link").IsChecked=true;
            panel.Edit("Reset");WaitAreas(panel);
            Require(panel.Plan.Digest()==first,"linked reset retains subset");
            panel.Find<Slider>("Detail").Value=17;WaitAreas(panel);
            Require(panel.Plan.Choice(1702).Detail==17 && panel.Plan.Choice(1802).Detail==17,"paired variation");
            panel.History(false);WaitAreas(panel);
            panel.Pair();WaitAreas(panel);
            Require(panel.Code==1802 && panel.Plan.Digest()==first,"day to night keeps recipe");
            panel.Select(1805);WaitAreas(panel);
            panel.Find<CheckBox>("Still").IsChecked=false;panel.Edit("Still");WaitAreas(panel);
            Require(!panel.Plan.Choice(1705).Still && !panel.Plan.Choice(1805).Still && panel.Plan.Choice(1807).Still,
                "sand control isolated to pair");
            panel.History(false);WaitAreas(panel);
            Require(panel.Plan.Digest()==first,"undo both contact changes");
            panel.Select(1807);WaitAreas(panel);panel.Pair();panel.Divider(.55);
            AreaSnapshot(panel,root,1024,640);AreaSnapshot(panel,root,1410,890);
            Require(panel.StockView.Pixels.Distinct().Count()>180 && panel.Find<TextBlock>("RoomName").Text.Contains("Day 07"),
                "intact cover preview");
            panel.Frame(true);panel.Render(630,420);
            Require(panel.View.GradeArea>0 && panel.StockView.GradeArea>0,"compare slopes for intact day and edited night");
            panel.Preset(4);WaitAreas(panel);
            panel.Select(409);WaitAreas(panel);
            Require(panel.Current.Fit.Jump!=null && panel.Plan.Selected().Length==2,"Seaway plan");
            string flight=panel.Find<TextBlock>("FlightY").Text;
            Require(flight.StartsWith("Flight Y") && flight.Contains("11064"),"Transfer preview");
            panel.Edit("Trim",50);WaitAreas(panel);
            Require(panel.Find<TextBlock>("FlightY").Text!=flight,"Transfer follows trim");
            panel.History(false);WaitAreas(panel);
            Require(panel.Find<TextBlock>("FlightY").Text==flight,"Transfer follows undo");
            panel.Find<CheckBox>("Step").IsChecked=false;panel.Edit("Step");WaitAreas(panel);
            Require(panel.Current.Fit.Jump==null,"jump can be removed");
            panel.Preset(AreaCatalog.Stages);WaitAreas(panel);
            panel.Select(1508);WaitAreas(panel);
            panel.Find<Slider>("Lift").Value=0;WaitAreas(panel);
            Require(panel.Current.Fit.Brightened==0 && panel.Plan.Choice(1508).Lift==0,"local lift disabled");
            panel.History(false);WaitAreas(panel);
            Require(panel.Current.Fit.Brightened>0 && panel.Plan.Choice(208).Lift==0,"only volcanic room brightened");
            panel.Select(403);WaitAreas(panel);panel.Frame(false);
            var original=panel.Plan.Digest();
            Require(new SurfaceLayers(panel.Current.After.Surface).EdgePairs==4 &&
                new SurfaceLayers(panel.Current.Control.Surface).EdgePairs==4,"Seaway frost edge pairs");
            panel.Find<CheckBox>("LightCompare").IsChecked=true;
            panel.Display("LightCompare");
            AreaSnapshot(panel,root,1360,800);
            Require(panel.StockView.Cam.Pivot.Equals(panel.View.Cam.Pivot) &&
                panel.StockView.Cam.Distance==panel.View.Cam.Distance &&
                !panel.StockView.Pixels.SequenceEqual(panel.View.Pixels) &&
                panel.Current.Control.Surface.Points.SequenceEqual(panel.Current.After.Surface.Points) &&
                panel.Current.Control.Ground==panel.Current.After.Ground &&
                original==panel.Plan.Digest(),"Compare paint at fixed geometry and camera");
            panel.Find<Slider>("Detail").Value=0;WaitAreas(panel);
            var paint=Bin.Hash(panel.Current.Fit.Visual);
            var ground=Bin.Hash(panel.Current.Fit.Physical["g00"].Bytes);
            panel.History(false);WaitAreas(panel);
            Require(original==panel.Plan.Digest() && paint!=Bin.Hash(panel.Current.Fit.Visual) &&
                 ground==Bin.Hash(panel.Current.Fit.Physical["g00"].Bytes),"Detail, undo and collision invariance");
            panel.Frame(true);
            Require(panel.Find<ToggleButton>("Slope").IsChecked==true &&
                panel.Find<ToggleButton>("Split").IsChecked==false &&
                panel.Find<CheckBox>("LightCompare").IsChecked==false,"overhead slopes clear colour split");
            panel.Find<CheckBox>("LightCompare").IsChecked=true;panel.Display("LightCompare");
            Require(panel.Find<ToggleButton>("Slope").IsChecked==false,"colour comparison disables slopes");
            panel.Find<ToggleButton>("Original").IsChecked=true;panel.Display("Original");
            Require(panel.Find<ToggleButton>("Split").IsChecked==false &&
                panel.Find<CheckBox>("LightCompare").IsChecked==false,"original clears light split");
            panel.Select(1506);WaitAreas(panel);
            Require(panel.Current.Fit.Ambient.Adjusted>800 && panel.Current.Fit.Ground.Changes==0 &&
                 !panel.Current.Fit.Visual.SequenceEqual(panel.Current.Fit.Model.Bytes),"Lighting only");
            panel.Find<CheckBox>("Auto").IsChecked=false;panel.Edit("Auto");WaitAreas(panel);
            Require(panel.Current.Fit.Visual.SequenceEqual(panel.Current.Fit.Model.Bytes) &&
                 panel.Current.Fit.Ambient.Adjusted==0,"Unlit Volcanic 06 equals retail bytes");
            panel.History(false);WaitAreas(panel);
            panel.Select(1710);WaitAreas(panel);
            foreach(string button in new[]{"Item","Ledge","Gate","Reference"}){
                panel.Visit(button);panel.Render(750,490);
                Require(panel.Find<TextBlock>("Readout").Text.Contains("Y "),"field stop "+button);
            }
            panel.Frame(false);AreaSnapshot(panel,root,1410,890);
            TestMountPanel(root,panel);
            panel.Preset();WaitAreas(panel);
            Require(!panel.Find<Button>("Export").IsEnabled,"empty plan cannot export");
        }finally{SynchronizationContext.SetSynchronizationContext(prev);}
    }
    static void TestAreaOverlay(string root,Source s){
        string region=s.Game.Region;
        string baseDir=Path.Combine(root,"terrain-fixtures",s.Game.Title);
        string overlay=Path.Combine(baseDir,"romfs");
        Directory.CreateDirectory(overlay);
        var plan=new AreaPlan();plan.Select(17,18);
        Require(Output.MatchAreas(s,plan,overlay).BaseName()=="Stock","original baseline");
        Fails(()=>Output.BackupAreas(s,plan,overlay,Path.Combine(overlay,"out")),"nested backup");
        var steppe=Directory.GetDirectories("exports/Steppe-Fields-v0.8.1","*-Seltas-Native04-Lit04-Azahar-all").Single();
        foreach(string path in new[]{steppe,"exports/Seaway-v0.9.0/Azahar-Steppe081"}){
            string zip=Directory.GetFiles(path,region+"-*.zip").Single();
            using(var z=ZipFile.OpenRead(zip)){
                foreach(var e in z.Entries){
                    string prefix="load/mods/"+s.Game.Title+"/romfs/";
                    Require(e.FullName.StartsWith(prefix) && !e.FullName.Contains("..") && !e.FullName.Contains("\\"),
                        "legacy fixture path");
                    string file=Path.Combine(overlay,e.FullName.Substring(prefix.Length));
                    Directory.CreateDirectory(Path.GetDirectoryName(file));e.ExtractToFile(file,true);
                }
            }
            if(path==steppe)Require(Output.MatchAreas(s,plan,overlay).BaseName()=="Steppe081","original Steppe detected");
        }
        Require(Output.MatchAreas(s,plan,overlay).BaseName()=="Steppe081-Ice090","both prior sets detected");
        var all=new AreaPlan();
        Require(Output.MatchAreas(s,all,overlay).BaseName()=="Steppe081","upgrading both Seaway rooms");
        all.Choice(403).Include=false;
        Fails(()=>Output.MatchAreas(s,all,overlay),"no partial Seaway upgrade");
        var backup=Output.BackupAreas(s,plan,overlay,root);
        Require(Directory.GetFiles(Path.Combine(backup,"previous"),"*",SearchOption.AllDirectories).Length==3,"three shared archives backed up");
        string unknown=Path.Combine(overlay,s.StagePrefix+"m17a07.arc");
        File.WriteAllBytes(unknown,new byte[]{8});
        Fails(()=>Output.MatchAreas(s,plan,overlay),"conflicting day 07 archive");
    }
    // Exercise upgrade recognition inside private directories. Match the
    // native directory layout for each region, then break individual inputs.
    static void UpgradeFixture(string root,Source s,bool carry){
        string region=s.Game.Region;
        string name=carry?"Steppe081":"Stock";
        string overlay=Path.Combine(root,"upgrade-"+name,s.Game.Title,"romfs");
        string prefix="load/mods/"+s.Game.Title+"/romfs/";
        var paths=new[]{Directory.GetDirectories("exports/Steppe-Fields-v0.8.1","*-Seltas-Native04-Lit04-Azahar-all").Single(),
            "exports/Areas-v0.10.0/Combined/Azahar-"+name};
        foreach(var dir in paths.Skip(carry?0:1)){
            using(var z=ZipFile.OpenRead(Directory.GetFiles(dir,region+"-*.zip").Single())){
                foreach(var e in z.Entries){
                    Require(e.FullName.StartsWith(prefix) && !e.FullName.Contains("..") && !e.FullName.Contains("\\"),
                        "legacy set archive path");
                    string file=Path.Combine(overlay,e.FullName.Substring(prefix.Length));
                    Directory.CreateDirectory(Path.GetDirectoryName(file));e.ExtractToFile(file,true);
                }
            }
        }
        var p=new AreaPlan{KeepSteppe=!carry};
        Require(Output.MatchAreas(s,p,overlay).KeepSteppe==carry && p.KeepSteppe!=carry,"combined upgrade "+region+name);
        p.Choice(208).Include=false;
        Fails(()=>Output.MatchAreas(s,p,overlay),"partial combined upgrade");
        p.Choice(208).Include=true;
        var last=Path.Combine(overlay,s.StagePrefix+"m15a06.arc");
        File.WriteAllBytes(last,new byte[]{12});
        Fails(()=>Output.MatchAreas(s,p,overlay),"unknown extra lighting file");
        File.Delete(last);
        string actor=Path.Combine(overlay,s.StagePrefix+"quest01.arc");
        File.WriteAllBytes(actor,new byte[]{53});
        Fails(()=>Output.MatchAreas(s,p,overlay),"wrong actor file in a compatible set");
        // Reject partially copied packages, including the intermediate
        // contact candidate that uses the same shared actor archive.
        foreach(string version in new[]{"0.10.1","0.10.2","0.10.3"}){
            var changed=version=="0.10.3"?new[]{"m02.arc","m15.arc","m17.arc","m18.arc"}:
                version=="0.10.2"?new[]{"m02.arc","m15.arc","em_data.arc"}:new string[0];
            string current="exports/Areas-v"+version+"/Combined/Azahar-"+name;
            using(var z=ZipFile.OpenRead(Directory.GetFiles(current,region+"-*.zip").Single())){
                Require(z.Entries.Count==38,"combined revision path count");
                int replacements=0;
                foreach(var e in z.Entries){
                    string rel=e.FullName.Substring(prefix.Length);
                    Require(e.FullName.StartsWith(prefix,StringComparison.Ordinal) &&
                        Output.AreaPaths(s,p).Contains(rel),"unexpected current archive path");
                    e.ExtractToFile(Path.Combine(overlay,rel),true);
                    if(changed.Contains(e.Name)){
                        replacements++;
                        if(replacements<changed.Length)Fails(()=>Output.MatchAreas(s,p,overlay),"mixed terrain versions");
                    }
                }
                Require(replacements==changed.Length,"expected paired archive changes");
            }
            var matched=Output.MatchAreas(s,p,overlay);
            Require(matched.KeepSteppe==carry && !matched.KeepIce,"current combined overlay "+region+name);
            p.Choice(1506).Include=false;
            Fails(()=>Output.MatchAreas(s,p,overlay),"current combined backup must cover 06");
            p.Choice(1506).Include=true;
        }
        File.Delete(last);
        Fails(()=>Output.MatchAreas(s,p,overlay),"new map set with missing light member");
        Console.WriteLine("PASS   combined upgrade   "+region+"   "+name);
    }
    static void TestAreas(string root){
        var s=Source.Default(Profile.All[0]);
        var p=new AreaPlan();
        Require(p.Selected().Length==32 && p.Selected().Distinct().Count()==32 &&
            !p.Selected().Contains(1707) && Output.AreaPaths(s,p).Length==41,"full set scope");
        TestMountRecipe(root,s);
        var legacy=AreaPlan.Read(@"exports\Areas-v0.10.0\Combined\Azahar-Steppe081\Terrain.mhset");
        Require(legacy.Migrated && legacy.KeepSteppe && legacy.Selected().Length==29 && !legacy.Choice(1506).Include &&
            legacy.Rooms.All(x=>x.Detail==65),"Migrate v1 while preserving previous selections");
        legacy.Choice(409).Detail=35;
        string converted=Path.Combine(root,"converted.mhset");
        legacy.Save(s,converted);
        var loaded=AreaPlan.Read(converted);
        Require(loaded.Digest()==legacy.Digest() && !loaded.Migrated && loaded.Choice(409).Detail==35,"Version 3 paint settings");
        loaded.Select(4);
        var stage=new Output.AreaSession(s,new SourceLibrary(),loaded,root,false).Export(loaded,false);
        Require(AreaPlan.Read(Path.Combine(stage,"Terrain.mhset")).Digest()==loaded.Digest(),
            "convert, save, load and export the edited Seaway pair");
        var single=new AreaPlan{KeepSteppe=true};single.Select();
        single.Choice(1506).Include=true;
        Require(Output.AreaPaths(s,single).SequenceEqual(new[]{s.StagePrefix+"m15a06.arc"}),"one-file lighting backup");
        var only=new Output.AreaSession(s,new SourceLibrary(),single,root,false).Export(single,false);
        using(var z=ZipFile.OpenRead(Directory.GetFiles(only,"*.zip").Single()))
            Require(z.Entries.Count==1 && z.Entries.Single().Name=="m15a06.arc","independent lighting file");
        TestFlightControls(root,s,stage,only);
        single.Choice(1506).Light=LightOptions.Off.Pack();
        Fails(()=>Output.AreaPaths(s,single),"no-op lighting-only export");
        loaded.Choice(409).Detail=101;Fails(()=>loaded.Validate(),"detail upper bound");
        File.WriteAllText(converted,File.ReadAllText(@"exports\Areas-v0.10.0\Combined\Azahar-Steppe081\Terrain.mhset")
            .Replace("\"Code\":403","\"Code\":403,\"Detail\":13"));
        Fails(()=>AreaPlan.Read(converted),"reject unverified fields in a legacy recipe");
        p.Select(17,18);
        Require(p.Selected().SequenceEqual(new[]{1702,1703,1704,1705,1710,1802,1803,1804,1805,1807,1810}) &&
            Output.AreaPaths(s,p).Length==16 && !Output.AreaPaths(s,p).Any(x=>x.Contains("m17a07")),"day 07 excluded");
        p.KeepSteppe=p.KeepIce=true;
        string file=Path.Combine(root,"checked.mhset");
        p.Save(s,file);
        p.Choice(1702).Trim=-50;
        p.Save(s,file);
        Require(AreaPlan.Read(file).Digest()==p.Digest(),"read and replace set");
        File.WriteAllText(file,File.ReadAllText(file).Replace("1702","1707"));
        Fails(()=>AreaPlan.Read(file),"foreign room");
        var other=p.Copy();other.Choice(1702).Trim=42;
        Fails(()=>other.Validate(),"invalid trim step");
        other=p.Copy();other.Choice(1710).Trim=25;
        Fails(()=>other.Validate(),"fixed shelf heights");
        other=p.Copy();other.Choice(1703).Still=true;
        Fails(()=>other.Validate(),"unqualified SAI");
        other=p.Copy();other.Choice(409).Include=true;
        Fails(()=>other.Validate(),"incompatible base");
        TestAreaPanel(root,s);
        Console.WriteLine("PASS   terrain set controls and views");
        TestHollowContacts(s);
        foreach(var profile in Profile.All){
            var src=Source.Default(profile);
            TestAreaOverlay(root,src);
            foreach(bool carry in new[]{false,true}){
                UpgradeFixture(root,src,carry);
                TestMountOverlay(root,src,carry);
            }
        }
        Console.WriteLine("PASS   terrain set backup and conflict fixtures");
        TestMountControls(s);
        Console.WriteLine("PASS   Mount lighting controls");
        var preview=new FlightPreview();
        foreach(var id in AreaCatalog.Codes){
            int count=0;
            var choice=AreaChoice.Default(id);
            foreach(int value in (id/100==5?Enumerable.Range(-4,9).Select(i=>i*25):
                new[]{AreaChoice.MinTrim(id),AreaChoice.MaxTrim(id)}.Distinct())){
                choice.Trim=value;
                var a=choice.Fit(s);
                Require(preview.Inspect(s,id,a.World,a.Physical,a.Place).StartsWith("Flight Y"),"Flight endpoint "+id);
                Require(preview.QuestRocks.All(rock=>rock.Record.Role=="Small" && rock.Record.QuestRock &&
                    Math.Abs((rock.Result.Y-rock.NewY)-(rock.Record.Point.Y-rock.OldY))<.01f),
                    "Signed quest rock gap at "+id);
                if(id==503 || id==1802 || id==1704)Require(preview.QuestRocks.Length==(id==503?4:6),
                    "Quest rock records at "+id);
                Require(a.Physical.Count==5 && a.Scenery.Count==AreaFit.Followers(id).Length &&
                        a.Visual.Length>0 && a.Witnesses.Count==a.Items.Length,"fit endpoints "+id);
                Require(a.Ambient.Extended>0 && a.Ambient.Adjusted>0,"ambient extension "+id);
                if(a.Stage==5)TestMountFit(a,value);
                if(id==1702 || id==1802){
                    var wall=a.Physical["w00"];
                    Require(a.RetiredWalls==356 && wall.Faces.Length==235 && wall.Links==197 &&
                        Enumerable.Range(0,235).Count(i=>wall.Kind(i)==81)==122 &&
                        Enumerable.Range(0,235).Count(i=>wall.Kind(i)==126)==113,"Dune crest removal "+id);
                    Require(a.Physical["w00-shell"].Faces.Length==742 &&
                        a.Physical["g00"].Faces.Length==2487,"Dune shell and floor "+id);
                    Require(a.Floor.Faces.All(t=>t.Cross(a.Floor.Points).Unit.Y>.8661f),"Dune rim grade");
                    Require(a.Floor.Nodes.Count(i=>Math.Abs(a.Floor.Points[i].Y-a.Datum)<.01)>300,"Dune interior");
                }
                if(choice.Step){
                    var safe=id==201 || id==1501?new[]{new V(1932.72f,0,-513.44f)}:
                        id==206?new[]{new V(601.99f,0,82.35f),new V(913,0,169),new V(816,0,160)}:new V[0];
                    foreach(var marker in safe){
                        var mark=new V(marker.X,a.Datum,marker.Z);
                        Require(a.Jump.High.Min(h=>h.DistanceXZ(marker))>300 &&
                            Math.Abs(a.Final.At(mark).Y-a.Datum)<.05,"Hollow ledge and actor separation");
                    }
                    if(id!=409)Require(Math.Abs(a.Final.At(a.Reference).Y-a.Datum)<.05,"Level survey pin");
                    choice.Step=false;
                    var off=choice.Fit(s);
                    Require(off.Jump==null && off.Visual.Length<a.Visual.Length,"disabled ledge "+id);
                    choice.Step=true;
                }
                count++;
            }
            Console.WriteLine("OK   "+id+"   "+count+" height endpoints");
        }
    }
}
}
