using System;
using System.Linq;
using System.IO;
using System.IO.Compression;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;

namespace Terrain {
static partial class Tests {
    static void TestMountRecipe(string root,Source s){
        var old=@"exports\Areas-v0.10.3\Combined\Azahar-Steppe081\Terrain.mhset";
        var migrated=AreaPlan.Read(old);
        Require(migrated.Migrated && migrated.Selected().Length==30 && !migrated.Selected().Any(k=>k/100==5) &&
            migrated.KeepSteppe && Output.AreaPaths(s,migrated).Length==38,"0.10.x retains original scope");
        var path=Path.Combine(root,"migrated.mhset");
        File.WriteAllText(path,File.ReadAllText(old).Replace("\"Code\":208","\"Code\":503"));
        Fails(()=>AreaPlan.Read(path),"reject altered v2 room signature");
        migrated.Select(5);migrated.Choice(505).Trim=-25;
        migrated.Save(s,path);
        var next=AreaPlan.Read(path);
        Require(next.Selected().SequenceEqual(new[]{503,505}) && next.SetName()=="Mount" &&
            next.Digest()==migrated.Digest() && !next.Migrated && next.Choice(505).Trim==-25 &&
            Output.AreaPaths(s,next).Length==6,"two-room plan round trip");
        File.WriteAllText(path,File.ReadAllText(path).Replace("\"Code\":505","\"Code\":504"));
        Fails(()=>AreaPlan.Read(path),"reject altered Mount room");
    }
    static void TestMountPanel(string root,AreaPanel panel){
        panel.Find<Button>("Mount").RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));WaitAreas(panel);
        Require(panel.Plan.SetName()=="Mount" && panel.Code==503,"Mount preset");
        foreach(int id in new[]{503,505}){
            panel.Select(id);WaitAreas(panel);
            panel.Frame(false);AreaSnapshot(panel,root,1410,890);
            Require(panel.Current.OldFaces.Count(x=>x)==panel.Current.Fit.Floor.Faces.Length &&
                panel.Current.OldFaces.Length==panel.Current.Before.Ground.Faces.Length &&
                panel.Find<Border>("MountStats").Visibility==Visibility.Visible &&
                Math.Abs(panel.Find<ProgressBar>("Share").Value-50)<.02,"footprint and original mask");
            var first=panel.Plan.Digest();
            panel.Find<ToggleButton>("Split").IsChecked=true;panel.Display("Split");
            foreach(var key in new[]{"Low","High","Wall","Wall","Pin","Gate","Item","Ledge"}){
                panel.Visit(key);panel.Render(680,430);
                Require(panel.Find<TextBlock>("Readout").Text.Contains("Y "),"Mount focus "+key);
                if(key=="Wall")Require(Math.Abs(panel.View.Cam.Pivot.Z-panel.StockView.Cam.Pivot.Z)>450,
                    "Inspect same ledge in original and moved rooms");
            }
            Require(panel.Find<Button>("Pass").Visibility==(id==503?Visibility.Visible:Visibility.Collapsed),
                "Pass shortcut is restricted to 03");
            if(id==503){
                for(int view=2;view<=MountLens.Vines.Length;view++){
                    panel.Visit("Wall");panel.Render(680,430);
                    Require((panel.View.Cam.Pivot-MountLens.Vines[view%MountLens.Vines.Length].Edited).Length<.01f,
                        "Vine tour and wrap");
                }
                panel.Find<Button>("Pass").RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                panel.Render(680,430);
                Require((panel.StockView.Cam.Pivot-MountLens.Pass.Stock).Length<.01f &&
                    (panel.View.Cam.Pivot-MountLens.Pass.Edited).Length<.01f,"Pass comparison");
            }
            panel.Edit("Trim",25);WaitAreas(panel);
            if(id==503){
                panel.Render(680,430);
                Require(Math.Abs(panel.View.Cam.Pivot.Y-4125)<.01f,"Pass follows trim");
            }
            Require(panel.Plan.Choice(id).Trim==25 && panel.Plan.Choice(1008-id).Trim==0,"separate Mount trim");
            panel.History(false);WaitAreas(panel);
            Require(first==panel.Plan.Digest(),"undo Mount trim");
            panel.Frame(true);panel.Render(620,442);
            Require(panel.StockView.GradeArea>0 && panel.View.GradeArea>0,"original and reduced Mount grade views");
            panel.Frame(false);
            panel.Find<CheckBox>("LightCompare").IsChecked=true;panel.Display("LightCompare");
            AreaSnapshot(panel,root,1024,640);
            Require(panel.StockView.Cam.Pivot.Equals(panel.View.Cam.Pivot) &&
                !panel.StockView.Pixels.SequenceEqual(panel.View.Pixels) &&
                panel.Current.Control.Surface.Points.SequenceEqual(panel.Current.After.Surface.Points) &&
                panel.Current.Control.Ground==panel.Current.After.Ground && first==panel.Plan.Digest(),
                "Mount shading only at fixed geometry");
            panel.Find<CheckBox>("LightCompare").IsChecked=false;panel.Display("LightCompare");
        }
    }
    // Recreate both private distribution shapes in a new test directory.
    // Never point an extraction or a mutation at an existing installation.
    static void TestMountOverlay(string root,Source src,bool carry){
        string sets=Environment.GetEnvironmentVariable("TERRAIN_MOUNT_PACKS") ?? "exports/Areas-v0.12.2";
        string group=carry?"Steppe081":"Stock",region=src.Game.Region;
        string prefix="load/mods/"+src.Game.Title+"/romfs/";
        foreach(string scope in new[]{"Mount","Combined"}){
            string path=Path.Combine(root,"mount-"+scope+"-"+group,src.Game.Title,"romfs");
            string dir=Path.Combine(sets,scope,"Azahar-"+group);
            var full=new AreaPlan();
            var plan=full.Copy();if(scope=="Mount")plan.Select(5);
            string[] paths=Output.AreaPaths(src,plan);
            Require(paths.Length==(scope=="Mount"?6:41),"Mount overlay path count");
            if(carry){
                string bank=Environment.GetEnvironmentVariable("TERRAIN_BANK_PACKS");
                string prior=bank==null?Directory.GetDirectories("exports/Steppe-Fields-v0.8.1","*-Seltas-Native04-Lit04-Azahar-all").Single():
                    Directory.GetDirectories(bank,"*-Native04-Bank-Lit04-Azahar-all").Single();
                using(var z=ZipFile.OpenRead(Directory.GetFiles(prior,region+"-*.zip").Single())){
                    foreach(var e in z.Entries){
                        Require(e.FullName.StartsWith(prefix) && !e.FullName.Contains("..") && !e.FullName.Contains("\\"),
                            "Mount companion layout");
                        string file=Path.Combine(path,e.FullName.Substring(prefix.Length));
                        Directory.CreateDirectory(Path.GetDirectoryName(file));e.ExtractToFile(file);
                    }
                }
            }
            using(var z=ZipFile.OpenRead(Directory.GetFiles(dir,region+"-*.zip").Single())){
                foreach(var e in z.Entries){
                    string rel=e.FullName.Substring(prefix.Length);
                    Require(e.FullName.StartsWith(prefix) && paths.Contains(rel),"Mount overlay path");
                    string file=Path.Combine(path,rel);
                    Directory.CreateDirectory(Path.GetDirectoryName(file));e.ExtractToFile(file,true);
                }
            }
            Require(Output.MatchAreas(src,plan,path).KeepSteppe==carry &&
                    Output.MatchAreas(src,full,path).KeepSteppe==carry,"recognize "+scope);
            plan.Choice(505).Include=false;
            Fails(()=>Output.MatchAreas(src,plan,path),"no partial Mount upgrade");
            File.WriteAllBytes(Path.Combine(path,src.StagePrefix+"m05a03.arc"),new byte[]{1,5});
            Fails(()=>Output.MatchAreas(src,full,path),"corrupt Mount room");
        }
    }
    static void TestMountControls(Source s){
        foreach(int id in new[]{503,505}){
            var c=AreaChoice.Default(id);
            var first=c.Fit(s,true);
            c.Light[1]=0;
            var unlit=c.Fit(s);
            Require(unlit.Visual.SequenceEqual(first.Control) && unlit.Painted==0 && first.Painted>2200,
                "Mount light off comparison");
            c.Light[1]=1;c.Detail=100;
            var strong=c.Fit(s);
            Require(!strong.Visual.SequenceEqual(first.Visual) && strong.Painted>2000,"Mount detail control");
            foreach(var room in new[]{strong,unlit})foreach(var layer in first.Physical)
                Require(room.Physical[layer.Key].Bytes.SequenceEqual(layer.Value.Bytes),"Light changed collision");
        }
    }
    static void TestVineLinks(Collision wall,bool shell){
        int faces=0,body=0,top=0,paired=-1;
        for(int j=0;j<wall.Links;j++){
            int pos=144+10*j,slot=Bin.H(wall.Bytes,pos+8);
            for(int k=0;k<2;k++){
                int face=Bin.H(wall.Bytes,pos+k*2);
                if(k==1 && face==65535)continue;
                if(slot!=FieldLayout.Slot(wall,face))throw new Exception("Wall contact and triangle disagree at link "+j);
                if(k==1)paired=face;
                if(shell?slot==3:slot==14 || slot==19)body++;
                if(slot==(shell?1:2))top++;
                faces++;
            }
        }
        Require(faces==wall.Faces.Length && body==(shell?30:68) && top==(shell?14:30),
            "Vine body and crest property references");
        var slots=Enumerable.Range(0,faces).Select(i=>FieldLayout.Slot(wall,i)).ToArray();
        Require(paired>=0 && wall.WithSurfaceSlots(slots,0).Bytes.SequenceEqual(wall.Bytes),
            "A consistent wall must round-trip unchanged");
        slots[paired]=slots[paired]==0?1:0;
        Fails(()=>wall.WithSurfaceSlots(slots,0),"reject inconsistent paired wall properties");
    }
    static void TestMountFit(AreaFit fit,int trim){
        bool three=fit.Number==3;var g=fit.Ground;var m=fit.Footprint;
        Require(fit.Datum==(three?2500:-340)+trim && fit.Routes.Count==(three?9:7) &&
            fit.Witnesses.Count==(three?14:7),"Mount scope");
        Require(fit.Banks().Count()==(three?18:44) && fit.RetiredWalls==(three?432:0),"Mount lip and wall counts");
        foreach(var pair in fit.Banks()){
            float rise=g.Points[pair[1]].Y-g.Points[pair[0]].Y;
            Require(Math.Abs(rise-(three?1400:g.Original[pair[1]].Y-g.Original[pair[0]].Y))<.002,"Mount lip height");
        }
        Require(Math.Abs((three?m.Lower/(m.Lower+m.Upper):m.Upper/m.OldUpper)-.5)<.00011,"Mount footprint");
        Require(fit.Gates.All(x=>fit.MountGatePoint(x).Y==fit.Routes[x].Y),"Mount route readback");
        if(three){
            var w=fit.Physical["w00"];
            TestVineLinks(w,false);
            TestVineLinks(fit.Physical["w00-shell"],true);
            var sh=fit.Physical["g00-shell"];
            Require(sh.Points.Length==187 && sh.Faces.Length==235,"Grade support near 08");
            var arms=Enumerable.Range(0,w.Faces.Length).Where(i=>FieldLayout.Slot(w,i)==19 ||
                FieldLayout.Slot(w,i)==14).SelectMany(i=>new[]{w.Faces[i].A,w.Faces[i].B,w.Faces[i].C})
                .Where(i=>w.Points[i].Y==fit.Datum).Select(i=>w.Points[i]).Distinct().ToList();
            Require(arms.Count==16,"Vine foot column count");
            foreach(var r in fit.Gates.Where(k=>k.Peer==8 && !k.Arrival))
                Require(Math.Abs(fit.Routes[r].Y-4125-trim)<.005f,"Exit height");
        }
        foreach(var v in fit.Witnesses)Require(v.Key.InRange(v.Value,false),"Mount collection witness");
        Require(fit.Floor.Faces.All(t=>t.Cross(g.Points).Y>0),"Mount support winding");
        Require(fit.Floor.Nodes.Count(i=>g.Points[i].Y==fit.Datum)>150,"flat Mount floor");
        if(!three)Require(fit.Floor.Faces.All(t=>t.Cross(g.Points).Unit.Y>.809017f),"05 terrace grade");
        else {
            var grade=fit.Floor.Faces.Where(t=>g.Points[t.A].Y<=7000 &&
                (g.Points[t.A].Y!=g.Points[t.B].Y || g.Points[t.A].Y!=g.Points[t.C].Y)).ToList();
            Require(grade.Count==36 && grade.All(t=>t.Cross(g.Points).Unit.Y>.892f &&
                new[]{t.A,t.B,t.C}.All(i=>g.Points[i].Y>fit.Datum+1360) &&
                new[]{t.A,t.B,t.C}.Any(i=>g.Original[i].Z< -6320)), "03 planes and original 08 approach");
        }
    }
}
}
