using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Threading;

namespace Terrain {
static partial class Tests {
    static void TestTerraces(string root){
        var sync=SynchronizationContext.Current;
        try {
            SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
            var e=new Editor();e.Start(null);
            TestCrossing(e,root);
            TestVines(e,root);
            var ui=new FieldPanel(e,FieldProject.Terraces(4,6,7,8));
            var p=ui.Project;
            Require(p.Revision=="0.8.3" && p.LevelMask==63 && p.Areas.Count(a=>a.Include)==4 &&
                p.Areas.Count(a=>a.Terraced)==4 && p.Areas.Single(a=>a.Seltas).Area=="m01a07","Four-area terrace recipe");
            string file=Path.Combine(root,"four.mhfield");
            p.Save(ui.Source,file);var saved=FieldProject.Read(file);
            Require(saved.Digest()==p.Digest() && saved.LevelMask==63,"Terrace plan round trip");
            // Published field/1 byte order, checked independently of the CLR serializer.
            var one=FieldProject.Terraces(8);one.Revision="0.7.5";one.Validate();
            Require(one.Digest()=="c7c06cec6b75542b218388de16c9656d52f10c9a7481b83ba98c304edf16495a","Area 08 plan checksum");
            one.Areas[0].Marks.Add(new FieldMark{Face=3,Radius=411,Height=-42,Kind="Level"});
            one.Areas[0].Marks.Add(new FieldMark{Face=12,Radius=360,Height=70,Kind="Protect"});
            const string marked="4eb34ce264cbe364ae17f5bd68adbf223e4baab27cee6dfc7cc32f49c19e2779";
            var bridge=one.Copy();bridge.Revision="0.8.1";bridge.Validate();
            var upgrade=one.Copy();upgrade.UpgradeTerraces();
            var bank=one.Copy();bank.Revision="0.8.2";bank.Validate();
            var deck=one.Copy();deck.Revision="0.7.8";deck.Validate();
            var priorShade=one.Copy();priorShade.Revision="0.7.7";priorShade.Validate();
            var shortLips=one.Copy();shortLips.Revision="0.7.6";shortLips.Validate();
            Require(shortLips.Digest()=="47b38a2fa9d8752db8116cc97be6069b56741cdaa3fdc4074cc3c9b1a096bea7" &&
                    shortLips.Areas.Select(q=>q.ShapeKey()).SequenceEqual(priorShade.Areas.Select(q=>q.ShapeKey())),
                    "Unchanged 0.7.6 meadow plan and marks");
            Require(priorShade.Digest()=="2cf3d26806e54b95c91ad7b59eaed355b046726b39a25a3edc935455b83bb81a" &&
                    deck.Digest()=="8751a0f1d53dbf8987b13710416c1ade5bd2b6babd0c6a45ae66e722172841c7" &&
                    upgrade.Digest()=="5f33e7827ed6c7ee844eeba9c8f693399badb566d2c085e5fdd84264cb98c5ad" &&
                    bank.Digest()=="c758ec309cb6186413cbaafb28283d6813370654a6b4b0cb4cc80774387f4d05" &&
                    bridge.Digest()=="5ed05c3ec4a4cec19c5342e05f5176debb5d8554c01031fd28f64d5ce8bc1f17" &&
                    priorShade.Areas.Single(q=>q.Trail).ShapeKey()!=upgrade.Areas.Single(q=>q.Trail).ShapeKey() &&
                    !one.Areas.Any(q=>q.Trail) && upgrade.Areas.Single(v=>v.Trail).Area=="m01a08","Marked plan upgrade");
            var culture=Thread.CurrentThread.CurrentCulture;
            try {
                var custom=(System.Globalization.CultureInfo)culture.Clone();
                custom.NumberFormat.NegativeSign="minus";
                Thread.CurrentThread.CurrentCulture=custom;
                var path=Path.Combine(root,"marked.mhfield");
                one.Save(ui.Source,path);
                Require(one.Digest()==marked && FieldProject.Read(path).Digest()==marked,"Invariant field and mark encoding");
                var text=File.ReadAllText(path);
                Require(text.Contains("\"Height\":-42") && text==FieldJson.Document(one),"Stable signed coordinates");
                File.WriteAllText(path,text.Replace("-42","-43"));
                Fails(()=>FieldProject.Read(path),"Reject changed marker coordinate");
            } finally { Thread.CurrentThread.CurrentCulture=culture; }
            var bad=saved.Copy();bad.LevelMask=29;Fails(()=>bad.Validate(),"No Seltas change without the shelf");
            bad.LevelMask=128;Fails(()=>bad.Validate(),"Unknown terrace option");
            bad.LevelMask=15;File.WriteAllText(file,Bin.Json(bad));
            Fails(()=>FieldProject.Read(file),"Unsigned change to enemy option");
            Fails(()=>p.ChooseLevel(p.Areas[2],true),"No terrace in 02");
            FieldSize(ui,1260,780);ui.LoadArea(true);DrainField(ui);FieldSize(ui,1260,780);
            Require(ui.Get<TextBlock>("PackLabel").Text.Contains("em_data.arc"),"Warn about shared enemy data");
            Control(ui,"Rest");
            Require(ui.Project.LevelMask==47 && ui.Get<TextBlock>("PackLabel").Text.Contains("quest00"),"Keep other monster locations");
            Control(ui,"Monsters");
            Require(ui.Project.LevelMask==15 && !ui.Get<TextBlock>("PackLabel").Text.Contains("em_data.arc"),"Omit enemy archive");
            Control(ui,"Undo");Require(ui.Project.LevelMask==47 && ui.Choice.Monsters,"Restore placement option");
            Control(ui,"Redo");Require(ui.Project.LevelMask==15 && !ui.Choice.Monsters,"Redo placement toggle");Control(ui,"Undo");
            Control(ui,"Undo");Require(ui.Project.Digest()==saved.Digest(),"Restore Seltas option");
            Control(ui,"Only");
            Require(!ui.Get<CheckBox>("Rest").IsEnabled && ui.Get<TextBlock>("PackLabel").Text.Contains("em_data.arc"),
                    "No effect for excluded 07");
            Control(ui,"Undo");
            Control(ui,"Terraces");
            Require(!ui.Layout.Level.Terraced && ui.Project.Revision=="0.6.0" && ui.Layout.Gathering.Changed==12,
                    "Historical geometry");
            Control(ui,"Undo");
            Require(ui.Project.Digest()==saved.Digest() && ui.Layout.Level.Terraced,"Undo design change");
            int doors=0,sites=0;
            foreach(int row in new[]{0,1,4,5}){
                if(row!=0)FieldScene(ui,row);
                var l=ui.Layout;var level=l.Level;
                Require(level!=null && level.Terraced && l.Gathering!=null && level.Physical.Count==5 &&
                    l.Gathering.Changed==(l.Number==7?14:13),"Terrace streams");
                Require(level.PoolFit==(l.Number==6),"Pool refinement scope");
                Require(level.BridgeAndShade==(l.Number!=6),"Deck and ground colour scope");
                if(l.Number==7 || l.Number==8){
                    var source=l.World.Surface;
                    var parts=Enumerable.Range(0,source.Groups.Length).Where(j=>LevelDesign.SoilPart(l.Number,j)).ToArray();
                    Require(parts.Length==(l.Number==7?9:15),"Receiver group count");
                    foreach(int j in parts){
                        var tex=source.Groups[j].Texture;
                        Require(tex!=null && tex.Pixels.Length>0,"Base texture for ground "+l.Number+" group "+j);
                        var mean=tex.Pixels.Average(c=>((c>>16&255)+2*(c>>8&255)+(c&255))/4);
                        Require((int)Math.Round(mean)==LevelDesign.SoilMean(l.Number,j),"Ground texture mean "+l.Number+" group "+j+" measured "+mean);
                    }
                    var unlit=saved.Copy();unlit.Revision="0.7.7";unlit.Validate();
                    var oldLight=FieldLayout.Open(ui.Source,unlit.Areas.Single(a=>a.Area==ui.Choice.Area)).Level;
                    Require(!oldLight.BridgeAndShade && oldLight.Info.SequenceEqual(level.Info) &&
                            oldLight.Physical.All(q=>q.Value.Bytes.SequenceEqual(level.Physical[q.Key].Bytes)),
                            "Shading keeps the entrance and collision streams");
                    Require(oldLight.Models.Count==level.Models.Count && oldLight.Models.All(q=>
                        q.Value.Bytes.SequenceEqual(level.Models[q.Key].Bytes)==(q.Key!=source.Member.Id)),
                        "Only the ground MOD changes in the shaded areas");
                }
                Require((ui.Get<CheckBox>("RampLayer").Visibility==Visibility.Visible)==(l.Number!=6),
                    "Offer the ramp layer only on the three ledge designs");
                if(l.Number!=6){
                    var bed=level.Physical["g00"];
                    var rampIds=Enumerable.Range(0,bed.Faces.Length).Where(level.IsRamp).ToArray();
                    Require(rampIds.Length==(l.Number==4?50:l.Number==7?60:27) &&
                        rampIds.All(i=>bed.Bytes[FieldLayout.Attribute(bed,i)]==123 && ui.Preview.Omit(bed,i)),
                        "Hide only the added ledge path");
                    var before=Enumerable.Range(0,bed.Faces.Length).Select(i=>ui.Preview.Omit(bed,i)).ToArray();
                    string stamp=ui.Project.Digest();
                    Control(ui,"RampLayer");ui.Paint();
                    Require(ui.Preview.RampLayer && rampIds.All(i=>!ui.Preview.Omit(bed,i)) &&
                        Enumerable.Range(0,bed.Faces.Length).All(i=>level.IsRamp(i) || before[i]==ui.Preview.Omit(bed,i)),
                        "Native paths and the original surface stay inspectable");
                    Control(ui,"RampLayer");ui.Paint();
                    Require(!ui.Preview.RampLayer && ui.Project.Digest()==stamp,"Ramps are a view option");
                }
                if(l.Number==6){
                    var current=level.Physical["g00-shell"];
                    Require(current.Faces.Length==311 && current.Original.Length==204 && current.Bytes.Length==50922,
                            "Six conforming splits at the pool");
                    Require(current.Original.Take(198).SequenceEqual(l.Shell.Mesh.Points),"Preserve prior shell vertices");
                    var legacy=saved.Copy();legacy.Revision="0.7.1";legacy.Validate();
                    var choice=legacy.Areas.Single(a=>a.Area=="m01a06");
                    Require(choice.Monsters && !choice.PoolFit && choice.ShapeKey()!=ui.Choice.ShapeKey(),
                            "Keep 0.7.1 actor sync separate from the new shell");
                    var prior=FieldLayout.Open(ui.Source,choice).Level;
                    Require(prior.Physical["g00-shell"].Faces.Length==299 &&
                            prior.Info.SequenceEqual(level.Info) && prior.Physical.Where(v=>v.Key!="g00-shell")
                              .All(v=>v.Value.Bytes.SequenceEqual(level.Physical[v.Key].Bytes)),"Only the alternate floor changes");
                    var oldPanel=new FieldPanel(e,legacy.Copy());
                    oldPanel.Choice=oldPanel.Project.Areas.Single(a=>a.Area==choice.Area);
                    oldPanel.LoadArea(true);DrainField(oldPanel);FieldSize(oldPanel,1150,730);
                    Require(oldPanel.Get<Button>("UpgradeTerraces").Visibility==Visibility.Visible &&
                            oldPanel.Get<TextBlock>("ActorSummary").Text.Contains("heights   /   13"),"Known shell range cases");
                    Control(oldPanel,"UpgradeTerraces");
                    Require(oldPanel.Project.Digest()==saved.Digest() && oldPanel.Layout.Level.PoolFit &&
                            oldPanel.Get<Button>("UpgradeTerraces").Visibility==Visibility.Collapsed &&
                            oldPanel.Get<TextBlock>("ActorSummary").Text.Contains("heights   /   2"),"Upgrade in the active pool view");
                    Control(oldPanel,"Undo");
                    Require(oldPanel.Project.Digest()==legacy.Digest() && !oldPanel.Layout.Level.PoolFit &&
                            oldPanel.Get<Button>("UpgradeTerraces").Visibility==Visibility.Visible,"Recover older shell");
                    Control(oldPanel,"Redo");
                    Require(oldPanel.Project.Digest()==saved.Digest() && oldPanel.Layout.Level.PoolFit,"Redo shell upgrade");
                    legacy.UpgradeTerraces();
                    Require(legacy.Digest()==saved.Digest(),"Upgrade 0.7.1 while retaining choices");
                }
                Require(level.Refined==(l.Number!=6) && ui.Preview.NewFloor==(l.Number!=6),"Cut floors");
                Require(level.MeadowFit==(l.Number==8),"Meadow focus");
                if(l.Number!=6){
                    var archive=saved.Copy();archive.Revision="0.7.3";archive.Validate();
                    var parent=archive.Areas.Single(a=>a.Area==ui.Choice.Area);
                    Require(!parent.Refined && parent.ShapeKey()!=ui.Choice.ShapeKey(),"Distinct 0.7.3 terrain");
                    archive.UpgradeTerraces();
                    Require(archive.Digest()==saved.Digest(),"Upgrade 0.7.3 without resetting choices");
                    var floor=ui.Preview.CollisionLayer("g00",false);
                    Require(floor.Faces.Length==(l.Number==4?2377:l.Number==7?1324:983) &&
                            floor.Points.SequenceEqual(level.Physical["g00"].Original),"Complete recut floor in preview");
                    if(l.Number==4)Require(ui.Preview.Surface(false).Points.Length==12030 &&
                            ui.Preview.Surface(false).Faces.Length==9449,"Ford and bank steps in preview");
                }
                if(l.Number==7){
                    var control=saved.Copy();control.Revision="0.7.6";control.Validate();
                    var previous=FieldLayout.Open(ui.Source,control.Areas.Single(a=>a.Area=="m01a07")).Level;
                    Require(level.AlignBanks && !previous.AlignBanks && previous.Trail,"Distinct rear-row recipes");
                    foreach(string key in new[]{"g00-shell","cam"}){
                        var a=previous.Physical[key];var b=level.Physical[key];
                        Require(a.Faces.Length==474 && b.Faces.Length==506 && b.Points.Length-a.Points.Length==16,
                            "Dense approach at both banks "+key);
                    }
                    foreach(string key in new[]{"g00","w00","w00-shell"})
                        Require(previous.Physical[key].Bytes.SequenceEqual(level.Physical[key].Bytes),"Keep prior contact "+key);
                    Require(previous.Info.SequenceEqual(level.Info),"Keep 07 entrances");
                }
                if(l.Number==8){
                    var visual=ui.Preview.Surface(false);
                    var raw=level.Models[l.World.Surface.Member.Id];
                    Require(ui.Preview.Surface(true)==l.World.Surface && visual!=raw &&
                            visual.Points.SequenceEqual(raw.Original) && visual.Faces.SequenceEqual(raw.Faces) &&
                            raw.Points.Length==13883 && raw.Faces.Length==10590,"Meadow preview follows the exact MOD");
                    Require(raw.Points[6387].Equals(level.Physical["g00"].Original[262]) &&
                        Math.Abs(visual.Original[6387].Y-1362.4)<.2,"Meadow contact and original interpolation");
                    var earlier=saved.Copy();earlier.Revision="0.7.2";earlier.Validate();
                    var choice=earlier.Areas.Single(a=>a.Area=="m01a08");
                    Require(earlier.Areas.Single(a=>a.Area=="m01a06").PoolFit && !choice.MeadowFit &&
                        choice.ShapeKey()!=ui.Choice.ShapeKey(),"Keep 0.7.2 geometry");
                    var other=new FieldPanel(e,earlier.Copy());
                    other.Choice=other.Project.Areas.Single(a=>a.Area==choice.Area);
                    other.LoadArea(true);DrainField(other);
                    var prev=other.Layout.Level;
                    var apron=saved.Copy();apron.Revision="0.7.3";apron.Validate();
                    var prior=FieldLayout.Open(ui.Source,apron.Areas.Single(a=>a.Area==choice.Area)).Level;
                    Require(prev.Physical.All(v=>v.Value.Bytes.SequenceEqual(prior.Physical[v.Key].Bytes)) &&
                        prev.Info.SequenceEqual(prior.Info) && other.Preview.Surface(false).Faces.Length==10544 &&
                        prior.Models[l.World.Surface.Member.Id].Faces.Length==10548,"Historical meadow stream identity");
                    Require(prior.Physical.All(v=>!v.Value.Bytes.SequenceEqual(level.Physical[v.Key].Bytes)),
                        "Five new meadow collision layers");
                    Control(other,"UpgradeTerraces");
                    Require(other.Project.Digest()==saved.Digest() && other.Preview.Meadow!=null,"Upgrade 0.7.2 in the meadow");
                    Control(other,"Undo");
                    Require(other.Project.Digest()==earlier.Digest() && other.Preview.Meadow==null,"Undo meadow fit");
                    Control(other,"Redo");
                    Require(other.Preview.Surface(false).Points.SequenceEqual(raw.Original),"Restore meadow fit");
                }
                Require((l.Number==4 || l.Number==7?3:1)==level.OutputModels.Count,"Model companions");
                Require(ui.Get<StackPanel>("ActorTools").Visibility==Visibility.Visible && ui.Choice.Monsters,"Placement panel");
                var filter=ui.Get<ComboBox>("ActorFilter");var list=ui.Get<ComboBox>("ActorList");
                Require(filter.SelectedIndex==(l.Number==7?3:0),"Default location category");
                Control(ui,"Split");Control(ui,"NextActor");FieldSize(ui,1240,780);
                Require(ui.Get<TextBlock>("ActorDetail").Text.Contains("EM ") &&
                    ui.Get<TextBlock>("ActorDetail").Text.Contains("Shell Y") && list.SelectedIndex==0 &&
                    ui.Get<CheckBox>("ActorPins").IsChecked==true,"Select a monster");
                var editCam=ui.Edited.Cam;var oldCam=ui.OriginalView.Cam;
                Require(Math.Abs(editCam.Project(editCam.Pivot).X/editCam.W-.75)<.0001 &&
                        Math.Abs(oldCam.Project(oldCam.Pivot).X/oldCam.W-.25)<.0001 &&
                        (oldCam.Ray(.25f*oldCam.W,.5f*oldCam.H)-oldCam.Forward).Length<.0001,"Off-axis projection and ray");
                var box=ui.Get<Grid>("CanvasHost");
                Require(ui.PickActor(new Point(box.ActualWidth*.25,box.ActualHeight*.5),true) &&
                    ui.PickActor(new Point(box.ActualWidth*.75,box.ActualHeight*.5),false),"Both placement markers are clickable");
                if(l.Number==7){
                    Require(list.Items.Count==2 && ui.Get<TextBlock>("ActorDetail").Text.Contains("8609") &&
                        (ui.Edited.Cam.Pivot-ui.OriginalView.Cam.Pivot-Output.RestShift).Length<.01,"Wall camera follows translated anchor");
                    Control(ui,"PrevActor");
                    Require(list.SelectedIndex==1 && ui.Get<TextBlock>("ActorDetail").Text.Contains("8534"),"Second wall anchor");
                    filter.SelectedIndex=0;
                    Require(!ui.Get<Button>("NextActor").IsEnabled && list.Items.Count==0,"No large quest spawn in Area 07");
                }
                if(l.Number==4){
                    int index=Enumerable.Range(0,list.Items.Count).First(i=>list.Items[i].ToString().StartsWith("Rathalos "));
                    list.SelectedIndex=index;FieldSize(ui,1170,766);
                    Require(Math.Abs(ui.Edited.Cam.Pivot.Y+200.638947)<.02 && Math.Abs(ui.OriginalView.Cam.Pivot.Y+1453)<.01,
                        "Rathalos coordinate comparison");
                }
                if(l.Number==4){
                    filter.SelectedIndex=3;Control(ui,"NextActor");
                    Require(list.Items.Count==6 && ui.Get<TextBlock>("ActorDetail").Text.Contains("in both versions"),
                        "Distinguish inherited shell range cases");
                }
                if(l.Number==6){
                    filter.SelectedIndex=3;Control(ui,"NextActor");
                    Require(list.Items.Count==2 && ui.Get<TextBlock>("ActorDetail").Text.Contains("Ground above Y + 100 in both versions"),
                        "Two highlighted source Jaggi-family targets");
                }
                if(l.Number==8){
                    filter.SelectedItem="Quest rocks";
                    int index=Enumerable.Range(0,list.Items.Count).Single(i=>list.Items[i].ToString().Contains("m00206"));
                    list.SelectedIndex=index;
                    string readout=ui.Get<TextBlock>("ActorDetail").Text;
                    Require(readout.Contains("Rock offset") && readout.Contains("m00206") &&
                        readout.Contains("849.8"),"Gargwa phase rock selection");
                }
                foreach(int kind in new[]{1,2}){
                    filter.SelectedIndex=kind;Control(ui,"NextActor");
                    Require(list.Items.Count>0 && list.SelectedIndex==0,"Spawn and EMD selection");
                }
                Control(ui,"ActorPins");Control(ui,"Split");
                Control(ui,"Reset");FieldSize(ui,1160,740);
                var cam=ui.Edited.Cam;
                ui.Inspect(cam.W/2,cam.H/2,false,false);
                string msg=ui.Get<TextBlock>("Selection").Text;
                Require(msg.Contains(l.Number==7?"Shelf ground":l.Number==4?"Crossing":l.Number==8?"Meadow ground":"Native face") && !ui.Get<Button>("Level").IsEnabled,
                        "Pick in "+l.Number+"  "+msg);
                Control(ui,"Hotspot");Control(ui,"Split");FieldSize(ui,1280,740);
                Require(!ui.OriginalView.Pixels.SequenceEqual(ui.Edited.Pixels),"Different field preview");
                var views=FieldDetail.For(l.Number,level.RaisedBridge,level.OpenFord);
                var buttons=ui.Get<WrapPanel>("Details").Children;
                Require(buttons.Count==views.Length && buttons.Count==(l.Number==4?12:l.Number==7?7:l.Number==8?5:0),
                        "Area-specific views");
                for(int j=0;j<views.Length;j++){
                    var button=(Button)buttons[j];
                    Control(ui,button);
                    Require((ui.Edited.Cam.Eye-views[j].Eye).Length<.01 &&
                            Math.Abs(ui.OriginalView.Cam.Eye.Y-views[j].Eye.Y-views[j].ReferenceY)<.01 &&
                            ui.Edited.Depth.Count(v=>v>0)>ui.Edited.Pixels.Length*.36 &&
                            (string)button.Content==views[j].Name,"Detail camera "+button.Content);
                }
                Control(ui,"Outward");
                var gates=ui.Get<WrapPanel>("Gates").Children;
                foreach(Button button in gates){
                    int peer=int.Parse(button.Content.ToString().Substring(3));
                    var a=l.Gates.Single(g=>g.Arrival && g.Peer==peer);
                    Control(ui,button);
                    var before=FieldPanel.PortalCamera(l,a,true);
                    var after=FieldPanel.PortalCamera(l,a,false);
                    Require((ui.OriginalView.Cam.Pivot-before.Pivot).Length<.01 && (ui.Edited.Cam.Pivot-after.Pivot).Length<.01 &&
                        Math.Abs(ui.Edited.Cam.Yaw-before.Yaw)<.001 && ui.Get<CheckBox>("Cutaway").IsChecked==false,"Paired exit viewpoints");
                    Require(ui.Edited.Depth.Count(v=>v>0)>ui.Edited.Pixels.Length*.3,"Entrance visible");
                    doors++;
                }
                Control(ui,"Outward");
                foreach(Button b in ui.Get<WrapPanel>("Gates").Children){
                    Control(ui,b);
                    int peer=int.Parse(b.Content.ToString().Substring(5));
                    var a=l.Gates.Single(g=>g.Arrival && g.Peer==peer);
                    Require((ui.Edited.Cam.Pivot-level.Position(a)).Length<.01 &&
                            (ui.OriginalView.Cam.Pivot-a.Position).Length<.01,"Paired arrivals");
                }
                Control(ui,"Split");Control(ui,"Reset");
                for(int i=0;i<l.Gathering.Sites.Count;i++){
                    Control(ui,"NextSite");
                    var site=l.Gathering.Sites.OrderByDescending(s=>s.Changed).ElementAt(i);
                    Require(ui.Get<TextBlock>("SiteDetail").Text.StartsWith(site.Label+" ") &&
                        site.InRange(new V(site.Position.X,site.After,site.Position.Z),false),"Gathering selection");
                    sites++;
                }
                Control(ui,"ItemPins");
                Console.WriteLine("Area {0:00}   {1}   {2} sites   {3} gate pairs",l.Number,level.Name,l.Gathering.Sites.Count,gates.Count);
                Control(ui,"LevelRoom");
                Require(ui.Layout.Level==null && !ui.Choice.Terraced && ui.Layout.Gathering!=null,"Return to grading");
                if(l.Number==7)Require(!ui.Choice.Seltas && (ui.Project.LevelMask&16)==0,"No orphan wall targets");
                Control(ui,"Undo");
                Require(ui.Choice.Terraced && ui.Layout.Level.Info.SequenceEqual(level.Info) &&
                    ui.Project.Digest()==saved.Digest(),"Restore exact design");
            }
            Require(doors==14 && sites==59,"Full terrace coverage");
            string mock=Path.Combine(root,"test-overlay","romfs");
            string data=Directory.CreateDirectory(Path.Combine(mock,"data")).FullName;
            string enemy=Path.Combine(data,"em_data.arc");
            byte[] marker={5,8,9,10};File.WriteAllBytes(enemy,marker);
            var ids=saved.Areas.Where(a=>a.Include).Select(a=>a.Area).ToArray();
            var world=ui.Layout.World;
            Require(!Output.Conflict(world,mock,ids).Contains("em_data.arc") &&
                Output.Conflict(world,mock,ids,true).Contains("em_data.arc"),"Enemy conflict scoped to opt-in");
            string dest=Output.Backup(world,mock,root,ids,true);
            Require(File.ReadAllBytes(Path.Combine(dest,"previous","data","em_data.arc")).SequenceEqual(marker)
                && File.ReadAllBytes(enemy).SequenceEqual(marker),"Optional enemy backup");
            Fails(()=>Output.Backup(world,mock,data,ids,true),"Backup stays outside source");
            File.WriteAllBytes(Path.Combine(data,"quest00.arc"),marker);
            string snapshot=Output.Backup(world,mock,root,ids,false,true);
            Require(File.ReadAllBytes(Path.Combine(snapshot,"previous","data","quest00.arc")).SequenceEqual(marker) &&
                File.ReadAllText(Path.Combine(snapshot,"backup.json")).Contains("quest01.arc") &&
                Output.Conflict(world,mock,ids,false,true).Contains("quest00.arc"),"Monster backup includes absent archives");
            var old=saved.Copy();old.Revision="0.7.0";old.LevelMask=31;old.Validate();
            Require(!old.Areas.Any(a=>a.Monsters || a.Clearance) && old.Areas[1].Seltas,"0.7.0 remains a wall-only option");
            old.SyncMonsters(true);Require(old.Digest()==saved.Digest(),"Upgrade 0.7.0");
            foreach(var profile in Profile.All){
                var source=Source.Default(profile);
                var book=new MonsterBook(source);
                Require(book.Records.Count==1997 && book.Records.Count(p0=>p0.Target)==1087,"All stock quest/EMD candidates");
                source.QuestData[0]=source.QuestData[1];Fails(()=>new MonsterBook(source),"Reject cross-wired quest pair");
                source.QuestData[0]=null;Fails(()=>new MonsterBook(source),"Reject missing quest");
            }
        }finally{SynchronizationContext.SetSynchronizationContext(sync);}
    }
}
}
