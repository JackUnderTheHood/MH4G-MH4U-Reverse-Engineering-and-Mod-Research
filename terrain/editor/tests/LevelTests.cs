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
    static void CheckRimViews(FieldLayout layout) {
        // Orient probes at the former hole under the 08 arch and the western
        // wall of the detached platform. Exclude the open sky above 04.
        var view=new Renderer{Field=new FieldPreview(layout),ShowGround=false};
        view.Field.TerrainOnly=false;
        var cam=view.Cam;
        foreach(var station in new[]{
            new[]{2440f,8140,-310,1350,1.57f,.18f},
            new[]{-490f,8110,5180,1010,.43f,.16f},
            new[]{425f,8120,520,1190,-.13f,.27f},
            new[]{-1880f,8140,-690,1150,-1.44f,.26f},
            new[]{-1644f,8157,310,900,3.665f,.16f}}) {
            cam.Pivot=new V(station[0],station[1],station[2]);
            cam.Distance=station[3];cam.Yaw=station[4];cam.Pitch=station[5];
            view.Render(layout.World,640,360);
            int holes=view.Depth.Skip(72*640).Count(d=>d==0);
            Require(holes<35,"Arch or western wall aperture at "+cam.Pivot+"  "+holes);
        }
    }
    static Dictionary<string,Point> PinLayout(FieldPanel ui,bool split,bool all){
        var overlay=ui.Get<Canvas>("Overlay");
        var groups=overlay.Children.OfType<Canvas>().Where(c=>c.Tag is bool).ToList();
        var labels=new Dictionary<string,Point>();
        var boxes=new List<Rect>();
        var anchors=new List<Point>();
        foreach(var group in groups){
            bool before=(bool)group.Tag;
            Rect view=group.Clip.Bounds;
            foreach(var dot in group.Children.OfType<System.Windows.Shapes.Shape>()
                .Where(q=>!(q is System.Windows.Shapes.Line)))
                anchors.Add(new Point(Canvas.GetLeft(dot)+dot.Width/2,Canvas.GetTop(dot)+dot.Height/2));
            foreach(var badge in group.Children.OfType<Border>()){
                string name=((TextBlock)badge.Child).Text;
                var rect=new Rect(new Point(Canvas.GetLeft(badge),Canvas.GetTop(badge)),badge.DesiredSize);
                Require(view.Contains(rect) && !boxes.Any(b=>b.IntersectsWith(rect)),"Visible distinct label "+name);
                if(split)Require(before?rect.Right<=view.Right-16:rect.Left>=view.Left+16,"Keep drag strip clear");
                labels[(before?"stock/":"edit/")+name]=new Point(rect.X+rect.Width*.5,rect.Y+rect.Height*.5);
                boxes.Add(rect);
            }
        }
        Require(anchors.All(p=>boxes.All(b=>!b.Contains(p))),"No label covers an actual position");
        if(all)Require(labels.Count==17 && anchors.Count==17,
            "All top-view labels fit   "+ui.Choice.Area+"    "+String.Join(", ",labels.Keys));
        return labels;
    }
    static void ReadPins(FieldPanel ui,GatherSite target){
        foreach(var size in new[]{new[]{1440,932},new[]{1060,636}}){
            FieldSize(ui,size[0],size[1]);PinLayout(ui,false,true);
            Control(ui,"Split");FieldSize(ui,size[0],size[1]);
            Require(PinLayout(ui,true,false).Count>=12,"Readable split view");
            Control(ui,"Split");
        }
        Control(ui,"Original");FieldSize(ui,1200,780);
        var old=PinLayout(ui,false,false);
        Require(old.ContainsKey("stock/"+target.Label) && ui.PickSite(old["stock/"+target.Label],true) &&
            ui.Get<TextBlock>("SiteDetail").Text.StartsWith(target.Label+" "),"Pick original label");
        Control(ui,"Original");Control(ui,"Top");FieldSize(ui,1240,800);
        var edited=PinLayout(ui,false,true);
        Require(ui.PickSite(edited["edit/"+target.Label],false) &&
            ui.Get<TextBlock>("SiteDetail").Text.StartsWith(target.Label+" "),"Pick edited label");
        Control(ui,"Top");FieldSize(ui,1240,800);
        float distance=ui.Edited.Cam.Distance;
        foreach(float scale in new[]{1.5f,2f,.8f,.45f}){
            ui.Edited.Cam.Distance=distance*scale;
            FieldSize(ui,1060,636);PinLayout(ui,false,false);
        }
        Control(ui,"Top");FieldSize(ui,1240,800);
    }
    static void ItemControls(FieldPanel ui){
        var sites=ui.Layout.Gathering.Sites;
        var review=ui.Get<WrapPanel>("ReviewSites");
        bool flat=ui.Preview.Flat;
        Require(review.Children.Count==(flat?3:1),"Bridge, platform and lip shortcuts");
        if(ui.Get<CheckBox>("ItemPins").IsChecked==true)Control(ui,"ItemPins");
        Control(ui,"Top");FieldSize(ui,1240,800);
        Control(ui,"ItemPins");
        var g=ui.Get<Grid>("CanvasHost");
        var cam=ui.Edited.Cam;
        var target=sites.First(q=>q.Label==(flat?"G2.2":"G2.3"));
        ReadPins(ui,target);
        var projected=cam.Project(target.Position);
        var pos=new Point(projected.X*g.ActualWidth/cam.W,projected.Y*g.ActualHeight/cam.H);
        Require(ui.PickSite(pos,false) && ui.Get<TextBlock>("SiteDetail").Text.StartsWith(target.Label),
            "Click a visible gathering site");
        Require(cam.Pivot.Equals(target.Position),"Site camera pivot");
        var sample=new GatherSite{Position=new V(0,60,0),Original=new V(0,1500,0),Radius=100,HalfHeight=30};
        Require(sample.InRange(new V(60,30,80),false) && !sample.InRange(new V(60,90,80),false) &&
            !sample.InRange(new V(60,60,81),false) && !sample.InRange(new V(60,60,80),true) &&
            sample.InRange(new V(60,1500,80),true),"Half-open height and inclusive XZ radius");
        foreach(var s in sites){
            Require(s.Radius>=140 && s.HalfHeight>=50 && s.InRange(s.Original,true) &&
                s.InRange(s.Position,false) && s.InRange(new V(s.Position.X,s.After,s.Position.Z),false),
                "Selected support inside native range "+s.Label);
        }
        FieldSize(ui,1240,800);
        Require(ui.Get<TextBlock>("RangeDetail").Text.Contains("Radius"),"Native dimensions");
        Require(ui.Get<Canvas>("Overlay").Children.OfType<Canvas>().SelectMany(p=>p.Children.OfType<System.Windows.Shapes.Path>())
            .Count(p=>Equals(p.Tag,"ItemRange"))==2,"Both limits visible");
        Require(ui.ProbeSite(cam.W/2,cam.H/2,false),"Shift-click test");
        var range=ui.Get<TextBlock>("RangeDetail").Text;
        Require(range.Contains("Inside range") && range.Contains("Edited"),"Probe edited ground "+range);
        if(!flat){
            var low=cam.Project(new V(1235,-1084.25f,-566));
            Require(ui.ProbeSite(low.X,low.Y,false) &&
                ui.Get<TextBlock>("RangeDetail").Text.Contains("Inside range"),"Bridge sample on the lower floor");
        }
        if(flat){
            Require(target.Radius==200 && target.HalfHeight==50,"Area 07 K00 range");
            var far=cam.Project(target.Position+new V(440,0,0));
            Require(ui.ProbeSite(far.X,far.Y,false) && ui.Get<TextBlock>("RangeDetail").Text.Contains("Outside range"),
                "Range reject on the same plateau");
        }
        Control(ui,"Original");FieldSize(ui,1100,670);
        Require(ui.ProbeSite(cam.W/2,cam.H/2,true) && ui.Get<TextBlock>("RangeDetail").Text.Contains("Original"),
            "Use the stock floor for a reference query");
        Control(ui,"Original");
        Control(ui,"Split");FieldSize(ui,1100,670);
        Require(ui.Get<Canvas>("Overlay").Children.OfType<Canvas>().SelectMany(p=>p.Children.OfType<System.Windows.Shapes.Path>())
            .Count(p=>Equals(p.Tag,"ItemRange"))==4,"Both views in split mode");
        foreach(Button button in review.Children){
            Control(ui,button);
            var s=sites.Single(q=>button.Content.ToString().StartsWith(q.Label));
            Require(cam.Pivot.Equals(s.Position) && (ui.OriginalView.Cam.Pivot-s.Original).Length<.002 &&
                ui.Preview.ShowLower==(s.Basis=="K00 lowered hypothesis"),"Reference camera "+s.Label);
        }
        Control(ui,"Reset");FieldSize(ui,1060,630);
        var order=sites.OrderByDescending(s=>s.Changed).ToArray();
        foreach(var site in order){
            Control(ui,"NextSite");
            Require(ui.Get<TextBlock>("SiteDetail").Text.StartsWith(site.Label+" ") &&
                cam.Pivot.Equals(site.Position),"Inspect item "+site.Label);
        }
        Control(ui,"NextSite");Control(ui,"PrevSite");
        Require(cam.Pivot.Equals(order.Last().Position),"Site sequence wraps both ways");
        Control(ui,"ItemPins");Control(ui,"Split");
        Require(ui.Get<TextBlock>("SiteDetail").Text=="" && !ui.Preview.ShowLower &&
            ui.Get<TextBlock>("RangeDetail").Text=="" && !ui.ProbeSite(10,10,false),"Clear site focus");
    }
    static void TestLevels(string root) {
        var sync=SynchronizationContext.Current;
        try{
            SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
            var e=new Editor();e.Start(null);
            var ui=new FieldPanel(e,FieldProject.LevelPlan(4,7));var plan=ui.Project;
            string phase=Path.Combine(root,"levels");
            Directory.CreateDirectory(phase);
            string file=Path.Combine(phase,"pair.mhfield");
            var source=ui.Source;
            Require(plan.Revision=="0.6.0" && plan.LevelMask==3 && plan.Areas.Count(q=>q.Include)==2 &&
                plan.Areas.All(q=>q.SyncItems),"Historical pair reopens with its original mask");
            plan.Save(source,file);
            var copy=FieldProject.Read(file);
            Require(copy.Digest()==plan.Digest(),"Level plan round trip");
            copy.LevelMask=1;
            File.WriteAllText(file,Bin.Json(copy));
            Fails(()=>FieldProject.Read(file),"Tampered design mask");
            copy.LevelMask=4;Fails(()=>copy.Validate(),"Unknown recipe bit");
            copy=plan.Copy();copy.Revision="0.5.1";Fails(()=>copy.Validate(),"Masked old plan");
            Fails(()=>plan.ChooseLevel(plan.Areas[2],true),"Unqualified level area");
            var edited=new Dictionary<Entry,byte[]>();
            var cache=new Dictionary<string,FieldLayout>();
            for(int index=0;index<2;index++){
                if(index==0){FieldSize(ui,1120,680);ui.LoadArea(true);DrainField(ui);FieldSize(ui,1120,680);}
                else FieldScene(ui,index);
                bool flat=index==1;
                var l=ui.Layout;var level=l.Level;var gather=l.Gathering;
                Console.WriteLine("Area {0:00}    {1} candidate heights    {2} refinement passes",l.Number,gather.Changed,l.LevelPasses);
                Require(l.Number==(flat?7:4) && level.Single==flat && !l.Route && l.LevelResidual<.001 &&
                    ui.Get<CheckBox>("LevelRoom").IsChecked==true && ui.Get<StackPanel>("GradeBlock").Visibility==Visibility.Collapsed,
                    "Level controls and solver");
                Require(gather.Changed==(flat?14:12) && gather.Sites.Count==(flat?14:13) && gather.Sites.All(q=>
                    q.Original.X==q.Position.X && q.Original.Z==q.Position.Z &&
                    Math.Abs(q.Position.Y-q.After-(q.Original.Y-q.Before))<.003),"Maintain item clearance");
                var shared=l.World.Shared;var ips=shared.Find(FieldGathering.SetType,"m01d");
                var bytes=shared.Raw(ips);bytes[500]^=8;
                Fails(()=>FieldGathering.Decode("m01d",bytes).ToArray(),"Reject unknown set hashes");
                gather.Merge(shared,edited);
                Fails(()=>gather.Merge(shared,edited),"Refuse overlapping item edits");
                if(flat){
                    Require(l.Level.Floor.Points.Length==482 && l.Level.Floor.Faces.Length==860 &&
                        l.Level.Floor.InteriorEdges==1239 && l.Level.Floor.Points.All(q=>q.Y==8000),"Single plateau");
                    Require(l.Level.Physical["g00"].Faces.Length==1148 && l.Level.Physical["cam"].Faces.Length==246 &&
                        l.Level.Physical["g00-shell"].Faces.Length==386,"New collision streams");
                    CheckRimViews(l);
                }else{
                    Require(ui.Stats.After>41 && ui.Stats.South.After>48 &&
                        gather.Sites.Single(q=>!q.Changed).Label=="G2.3","Court and bridge");
                }
                Control(ui,"Hotspot");Control(ui,"Split");FieldSize(ui,1160,710);
                Require(!ui.OriginalView.Pixels.SequenceEqual(ui.Edited.Pixels) &&
                    ui.Edited.Cam.Pivot.Y>ui.OriginalView.Cam.Pivot.Y+1000,"Compare at matching eye heights");
                var gates=ui.Get<WrapPanel>("Gates").Children;
                Require(gates.Count==(flat?3:4),"All arrivals listed");
                foreach(Button button in gates){
                    Control(ui,button);
                    int number=int.Parse(button.Content.ToString().Substring(5));
                    var gate=l.Gates.Single(q=>q.Arrival && q.Peer==number);
                    Require(ui.Edited.Cam.Pivot.Equals(level.Position(gate)) &&
                        (ui.OriginalView.Cam.Pivot-gate.Position).Length<.002,"Arrival focus "+number);
                }
                Control(ui,"Split");
                ItemControls(ui);
                foreach(string id in new[]{"Slope","Floor","Walls","Shell","Camera","Wire","Tint"}){
                    Control(ui,id);Control(ui,id);
                }
                Control(ui,"Reset");FieldSize(ui,1230,780);
                var cam=ui.Edited.Cam;
                ui.Inspect(cam.W/2,cam.H/2,false,false);
                Require(ui.Get<TextBlock>("Selection").Text.Contains(flat?"Single floor":"Native face") &&
                    !ui.Get<Button>("Level").IsEnabled,"Pick the visible level surface");
                cache[ui.Choice.Area]=l;
            }
            var pair=ui.Project.Copy();
            var second=ui.Layout;
            Control(ui,"LevelRoom");
            Require(ui.Layout.Level==null && ui.Layout.Route && ui.Layout.Gathering!=null &&
                ui.Get<StackPanel>("GradeBlock").Visibility==Visibility.Visible,"Return to one climb");
            Control(ui,"Approach");ui.Get<Slider>("Strength").Value=0;
            Require(ui.Layout.Gathering.Changed==0 && !ui.Get<Button>("Export").IsEnabled,"No stale item shifts on stock geometry");
            Control(ui,"Undo");Control(ui,"Undo");Control(ui,"Undo");
            Require(ui.Layout.Level.Single && ui.Project.Digest()==pair.Digest(),"Undo grading switches and restore the same plateau");
            Control(ui,"Redo");Require(ui.Layout.Level==null && ui.Layout.Route,"Redo comparison");
            Control(ui,"Undo");
            Require(ui.Layout.Level.Info.SequenceEqual(second.Level.Info) &&
                ui.Layout.Level.Physical["g00"].Bytes.SequenceEqual(second.Level.Physical["g00"].Bytes),"Exact level replay");
            var legacy=new FieldPanel(e,FieldProject.New(4,7));
            FieldSize(legacy,1130,720);
            legacy.LoadArea(true);DrainField(legacy);
            var oldFour=legacy.Layout.World.Ground.Points.ToArray();
            Require(legacy.Layout.Gathering==null && legacy.Get<StackPanel>("LegacySites").Visibility==Visibility.Visible,
                "Offer item-only upgrade on old plans");
            Control(legacy,"SyncItems");
            Require(legacy.Project.Revision=="0.6.0" && legacy.Project.LevelMask==0 &&
                legacy.Layout.Gathering.Changed==11 && legacy.Layout.World.Ground.Points.SequenceEqual(oldFour),
                "Item-only upgrade preserves the 0.5.1 terrain");
            Control(legacy,"Undo");
            Require(legacy.Project.Revision=="0.5.1" && legacy.Layout.Gathering==null,"Undo height synchronization");
            Control(legacy,"Redo");
            FieldScene(legacy,1);
            Require(legacy.Layout.Gathering.Changed==14 && legacy.Layout.Route,"Item-only bank remains a bank");
            var oldName=Path.Combine(phase,"approach-items.mhfield");
            legacy.Project.Save(source,oldName);
            Require(FieldProject.Read(oldName).LevelMask==0,"Reopen item-only upgrade");
            var folder=Output.Fields(source,e.FieldSources(),pair,phase,false,false,null,cache);
            Require(FieldProject.Read(Path.Combine(folder,"Steppe.mhfield")).Digest()==pair.Digest(),"Staged level plan");
            using(var zip=ZipFile.OpenRead(Directory.GetFiles(folder,"*.zip").Single()))
                Require(zip.Entries.Count==3 && zip.Entries.All(f=>f.FullName.StartsWith("load/mods/"+source.Game.Title+"/romfs/data/")),
                    "JPN single-profile ZIP paths");
            Console.WriteLine("PASS   New plans, both focus areas, item markers, comparison, undo and paired export");
        }finally{SynchronizationContext.SetSynchronizationContext(sync);}
    }
}
}
