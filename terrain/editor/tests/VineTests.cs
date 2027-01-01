using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;

namespace Terrain {
static partial class Tests {
    static void TestVines(Editor editor,string root){
        // Exercise the published base plan independently of the new lighting defaults.
        var ui=new FieldPanel(editor,FieldProject.Terraces(4,6,7,8,9));
        var p=ui.Project;
        Require(p.Revision=="0.8.3" && p.LevelMask==127 && p.Areas.Count(a=>a.Include && a.Terraced && a.Monsters)==5 &&
            p.Areas.Count(a=>a.Seltas)==1,"Five legacy rooms with independent actor controls");
        string file=Path.Combine(root,"five.mhfield");
        p.Save(ui.Source,file);var saved=FieldProject.Read(file);
        var bank=saved.Copy();bank.Revision="0.8.2";bank.Validate();
        var deck=saved.Copy();deck.Revision="0.7.8";deck.Validate();
        var bridge=saved.Copy();bridge.Revision="0.8.1";bridge.Validate();
        Require(deck.Digest()=="d37377db8a098c3fc0392b501abaa4c99971c5888c2e039bf54ad673bb944cc8" &&
            bridge.Digest()=="3f49ae8b2cbd7f4fc7c1fe1a98ce22748e95c65c7cf3a068f57286b400974811" &&
            saved.Checksum=="53d26597ea3c61518e6b535f42ec562880f466421ef868d83e545f4c493f1489" &&
            bank.Digest()=="6cd6419743a7a33e508bd3c2273513a25d887e05be5aa4c624a11dc966d96bd6","Five-room round trip");
        var aligned=saved.Copy();aligned.Revision="0.7.7";aligned.Validate();
        Require(aligned.Digest()=="7fd9d77d9f6b7b01f281ca276e221dd8323258b189cd4988d53f63fa56e04533" &&
            aligned.Areas.All(a=>!a.BridgeAndShade) && saved.Areas.Where(a=>a.BridgeAndShade).Select(a=>a.Area)
            .SequenceEqual(new[]{"m01a04","m01a07","m01a08"}),"Scope of the new bridge and shading");
        Require(saved.Areas.All(a=>a.BridgeAndShade==(a.ShapeKey()!=aligned.Areas.Single(b=>b.Area==a.Area).ShapeKey())),
            "Invalidate only the three changed previews");
        aligned.UpgradeTerraces();
        Require(saved.Digest()==aligned.Digest(),"Upgrade 0.7.7 without discarding marks");
        aligned.Revision="0.7.7";aligned.Validate();
        var banks=saved.Copy();banks.Revision="0.7.6";banks.Validate();
        Require(banks.Digest()=="9f58b752a130e25a95093d628278ab5cf47301468f02466d8e7f2fbb754210dc" &&
            banks.Areas.Count(a=>a.Trail)==4 && banks.Areas.All(a=>!a.AlignBanks) &&
            saved.Areas.Single(a=>a.AlignBanks).Area=="m01a07","Keep the original curved banks");
        Require(aligned.Areas.Where(a=>a.ShapeKey()!=banks.Areas.Single(b=>b.Area==a.Area).ShapeKey())
            .Single().Area=="m01a07","Only 07 terrain needs a new preview key");
        banks.UpgradeTerraces();
        Require(saved.Digest()==banks.Digest(),"Upgrade 0.7.6 without losing the selection");
        var previous=saved.Copy();previous.Revision="0.7.5";previous.Validate();
        Require(previous.Digest()=="d7483b2cd8d335ea63cb89573cf3a6d7223cd8a3a9a39c7b469e192f7206611e" &&
            previous.Areas.All(a=>!a.Trail) && previous.Areas[6].ShapeKey().Contains("terrace075"),"Keep 0.7.5 geometry");
        var clone=previous.Copy();clone.UpgradeTerraces();
        Require(clone.Digest()==saved.Digest() && clone.Areas.Count(c=>c.Trail)==4 &&
            clone.Areas[4].ShapeKey()==previous.Areas[4].ShapeKey(),"Keep the pool and the selection");
        var bad=saved.Copy();bad.Revision="0.7.4";
        Fails(()=>bad.Validate(),"Reject lower floor flag in historical plan");
        var old=FieldProject.Terraces(8);old.Revision="0.7.4";old.Validate();
        Require(old.Digest()=="2b0e1ddf19e1d91ab195c0f22581e6315a47f4016315e20dcf5c597ac1bcc367","Published meadow checksum");
        var nine=old.Areas.Single(c=>c.Area=="m01a09");
        Fails(()=>old.ChooseLevel(nine,true),"Require explicit 0.7.4 upgrade");
        old.UpgradeTerraces();
        Require(old.LevelMask==40 && !nine.LevelRoom && !nine.Include,"Keep legacy choices");
        old.ChooseLevel(nine,true);
        Require(old.LevelMask==104 && nine.ShapeKey().Contains("terrace076"),"Select the new lower floor");
        FieldSize(ui,1240,780);ui.LoadArea(true);DrainField(ui);FieldSize(ui,1240,780);
        FieldScene(ui,6);FieldSize(ui,1240,780);
        var l=ui.Layout;var preview=ui.Preview;var level=l.Level;
        Require(l.Number==9 && ui.Choice.Refined && !preview.NewFloor && level.Physical.Count==5 &&
            level.OutputModels.Count==6 && level.Info.Length==156 && preview.Local.Pieces.Count==3,"Area 09 scene");
        var rootMesh=preview.Props.Single(m=>m.Member.Leaf=="m01a09d-c00");
        var trunk=preview.Prop(rootMesh,false);
        Require(rootMesh==preview.Prop(rootMesh,true) && rootMesh!=trunk && rootMesh.Original.Min(v=>v.Y)>-234 &&
            trunk.Points.Min(v=>v.Y)<-400 && trunk.Points.Where((v,i)=>rootMesh.Original[i].Y>=590 && !v.Equals(rootMesh.Original[i])).Count()==0,
            "The root contacts the bed and retains the top socket");
        var g=l.World.Ground;int bed=0,held=0,nest=0,joins=0;
        for(int i=0;i<g.Faces.Length;i++){
            int slot=FieldLayout.Slot(g,i);
            var tri=g.Faces[i];
            if(slot>=11 && slot<=23){
                if(new[]{11,12,14,16,20,21,22,23}.Contains(slot)){
                    nest++;Require(!tri.Changed(g.Original,g.Points),"Preserve all nest contacts");
                }else if(Enumerable.Range(0,3).All(j=>g.Points[tri[j]].Y==-344))bed++;
                else {
                    joins++;Require(tri.Cross(g.Points).Unit.Y>.983f,"Gentle approach to the rim");
                }
            }else if(slot!=34){
                Require(!tri.Changed(g.Original,g.Points),"Keep upper contacts");
                if(slot>0 && slot<=10)held++;
            }
        }
        Require(bed==461 && joins==43 && nest==296 && held==530 && ui.Get<TextBlock>("Stats").Text.Contains("530"),"Floor and web counts");
        Require(level.Info.Skip(16).SequenceEqual(l.World.Shared.Raw(level.InfoMember).Skip(16)),"Preserve the arrival and exit table");
        Require(preview.Surface(false).Bytes.SequenceEqual(level.Models[l.World.Surface.Member.Id].Bytes) &&
            preview.Surface(true)==l.World.Surface,"Staged texture coordinates and colors");
        Require(preview.Local.Pieces[0].Points.Min(v=>v.Y)<LevelDesign.VineBed-100 &&
            preview.Local.Pieces[0].Original.Min(v=>v.Y)>LevelDesign.VineBed+100,"Pillar foot seated");
        Control(ui,"Top");FieldSize(ui,1240,780);
        Require(preview.TerrainOnly && preview.Omit(g,40) && !preview.Omit(g,780),"Top view exposes the lower floor");
        var spots=ui.Get<WrapPanel>("Details");
        Require(spots.Children.Count==7,"Lower views");
        foreach(Button b in spots.Children){
            Control(ui,b);FieldSize(ui,1240,780);
            Require(!preview.TerrainOnly && !preview.Omit(g,40) && ui.Edited.Depth.Count(v=>v>0)>.84*ui.Edited.Depth.Length,
                "Full environment near "+b.Content);
        }
        // A projected corner of the floor at this drop is over 15,000
        // pixels off screen. Float edge products formerly lost 7, 33 and
        // 3 covered pixels at these resolutions.
        foreach(bool before in new[]{false,true})for(int scale=1;scale<=3;scale++){
            var cam=new Camera{Yaw=(float)(Math.PI/4),Pitch=.06f,Distance=1100};
            cam.Set(299*scale,132*scale);
            cam.Pivot=new V(3347,before?408.6f:-92,-2658)+cam.Forward*1100;
            var renderer=new Renderer{Field=preview,Cam=cam,Before=before,Visual=true,ShowGround=false,HideSelection=true};
            renderer.Render(l.World,cam.W,cam.H);
            Require(renderer.Depth.All(v=>v>0),"Complete floor coverage at the eastern drop");
        }
        var gates=ui.Get<WrapPanel>("Gates");
        for(int pass=0;pass<2;pass++){
            Require(gates.Children.Cast<Button>().Select(b=>b.Content.ToString()).Distinct().Count()==3,"Distinct drop tags");
            foreach(Button b in gates.Children){
                Control(ui,b);FieldSize(ui,1240,780);
                if(b.Content.ToString().Contains("05"))Require(ui.Edited.Cam.Pivot.Y<0,"Inspect the ground under the drop");
            }
            Control(ui,"Outward");
        }
        Require(l.Gathering.Sites.Count==15 && l.Gathering.Changed==1 && l.Gathering.Sites.Single(s=>s.Changed).Label=="F2","Keep the nest sites in place");
        var cap=l.Gathering.Sites.Single(s=>s.Label=="F1");
        Require(cap.Basis.StartsWith("K00 rim") && Math.Abs(cap.After-2291.423f)<.01f && !cap.Changed &&
            cap.InRange(new V(870,cap.After,-633),false),"Intact cap inside the F1 volume");
        var auxiliary=level.Physical["g00-shell"];
        Require(auxiliary.Faces.Length==774 && auxiliary.Original.Length==536 &&
            new[]{969,970,971,997,998}.All(i=>g.Points[i].Equals(g.Original[i])),"Nest support contour and apron");
        foreach(var s in l.Gathering.Sites.OrderByDescending(s=>s.Changed)){
            Control(ui,"NextSite");FieldSize(ui,1160,740);
            Require(ui.Get<TextBlock>("SiteDetail").Text.StartsWith(s.Label+" ") &&
                s.InRange(new V(s.Position.X,s.After,s.Position.Z),false) && preview.TerrainOnly==(s.After<0),"Item inspection "+s.Label);
        }
        var records=new MonsterBook(ui.Source).Resolve(l,false);
        Require(records.Length==438 && records.Count(v=>v.Changed)==209 &&
            records.Count(v=>!v.Record.Target && v.Changed)==133 &&
            records.Count(v=>!v.Record.Target && !v.ReviewGround && !v.Review)==152,
            "Area 09 spawn and target coverage");
        var filter=ui.Get<ComboBox>("ActorFilter");var list=ui.Get<ComboBox>("ActorList");
        Require(filter.SelectedIndex==1 && list.Items.Count==17,"Group repeated quest placements");
        Control(ui,"NextActor");FieldSize(ui,1160,740);
        Require(preview.TerrainOnly && ui.Get<TextBlock>("ActorDetail").Text.Contains("Small"),"Lower actor focus");
        filter.SelectedIndex=0;Require(list.Items.Count==0,"No built-in large initial placement here");
        filter.SelectedIndex=2;Require(list.Items.Count==286,"Inspect indexed targets separately");
        Control(ui,"LevelRoom");Require(ui.Layout.Level==null && ui.Project.LevelMask==63,"Return to grade solver");
        Control(ui,"Undo");Require(ui.Project.Digest()==saved.Digest() && ui.Layout.Level.Physical.All(c=>
            c.Value.Bytes.SequenceEqual(level.Physical[c.Key].Bytes)),"Restore lower floor exactly");
        Control(ui,"Only");
        Require(ui.Project.Areas.Count(c=>c.Include)==1 && ui.Choice.Area=="m01a09","Export only 09");
        Control(ui,"Monsters");Require(!ui.Choice.Monsters && ui.Choice.LevelRoom && ui.Layout.Gathering.Changed==1,"Independent item sync");
        Control(ui,"Undo");Control(ui,"Undo");
        Require(ui.Project.Digest()==saved.Digest(),"Restore the five-room selection");
        Console.WriteLine("Area 09   461 flat faces   43 transitions   296 nest faces   530 web faces   15 sites   3 arrivals   438 actor records");
    }
}
}
