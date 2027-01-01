using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class Output {
    sealed class SteppeBuild {
        public Source Source;
        public List<FlightRoom> Flights;
        public Payload[] Files;
        public object[] Areas;
        public string Conflict;
        public string FieldLabel;
        public bool MovedGates,ItemSync,Terraced,Enemy;
        public object Placements;
    }
    // The visual archives are independent. The collision archive is shared
    // by the whole stage. Remap each change by full member ID on one original
    // ARC before compression so that a later area cannot replace an earlier one.
    static SteppeBuild Combine(Source source,Project[] projects,Scene[] authors,bool luma,IProgress<string> progress) {
        var world=projects[0].Open(source);
        var original=world.Shared;
        var shared=new Dictionary<Entry,byte[]>();
        var files=new List<Payload>();
        var areas=new List<object>();
        for(int i=0;i<projects.Length;i++) {
            var project=projects[i];
            if(progress!=null)progress.Report(source.Game.Region+"   ·   Checking "+project.Id+"    "+(i+1)+" / "+projects.Length);
            var scene=i==0?world:project.Open(source);
            var plan=Prepare(scene,project,authors[i],true);
            Bin.Check(original.Sha==scene.Shared.Sha && scene.Area.Shared.Key==world.Area.Shared.Key,"Shared ARC mismatch");
            foreach(var entry in plan.Changes[0]) {
                var local=original.Entries.Single(e=>e.Id==entry.Key.Id);
                Bin.Check(local.Type==Entry.SBC && !shared.ContainsKey(local) &&
                    original.Raw(local).SequenceEqual(scene.Shared.Raw(entry.Key)),"Collision member mismatch in "+project.Id);
                shared.Add(local,entry.Value);
            }
            files.Add(new Payload{Input=scene.Area.Visual,Original=scene.Visual,Changed=plan.Changes[1],
                Bytes=plan.Archives[1],Combat=true,Model=scene.Surface});
            areas.Add(new {area=project.Id,originTitle=project.Title,geometrySha256=project.GeometrySha,editSha256=project.EditSha,
                lighting=scene.Surface.Lighting.Report(),checks=plan.Checks,metrics=FloorMetrics.Measure(scene)});
        }
        files.Insert(0,new Payload{Input=world.Area.Shared,Original=original,Changed=shared,Bytes=original.Write(shared),Combat=true});
        string overlay=Source.OverlayRoot(source.Game);
        string conflict=!luma && Directory.Exists(overlay)?Conflict(world,overlay,projects.Select(p=>p.Id).ToArray()):
            "No overlay inspected. Check all target paths manually.";
        return new SteppeBuild{Source=source,Files=files.ToArray(),Areas=areas.ToArray(),Conflict=conflict};
    }

    static object StageSteppe(SteppeBuild build,string parent,string target,bool luma) {
        var source=build.Source;
        var p=source.Game;
        string root=NewFolder(source,parent,p.Region+"-"+(build.FieldLabel??"Steppe")+"-"+target);
        string tree=(luma?"luma/titles/":"load/mods/")+p.Title+"/romfs/";
        var files=WriteFiles(root,tree,build.Files);
        WriteZip(root,tree,build.Files);
        var companion=FlightExport.Write(source,root,luma,build.Flights);
        string manifest=Path.Combine(root,"manifest.json");
        if(build.Placements!=null)File.WriteAllText(Path.Combine(root,"placements.json"),Bin.Json(build.Placements));
        File.WriteAllText(manifest,Bin.Json(new {format=1,stage="m01",target=target,game=p.Label,titleId=p.Title,update=p.Version,
            updateCodeSha256=source.UpdateHash,updateEvidence=source.Evidence,areas=build.Areas,files=files,overlayCheck=build.Conflict,
            monsterHeights=build.Placements==null?null:"placements.json",
            normalSeltasTargets=build.Enemy?new[]{8,9}:new int[0],
            unchanged=build.Terraced?new[]{"SIS peers, headings and horizontal positions","IPL","IPS choices and horizontal positions","MRL","TEX","SDL"}:
                build.FieldLabel==null?new[]{"w00","w00-shell","cam","SIS","MRL","TEX","scene placements","transitions"}:
                build.MovedGates?new[]{"SIS peers, headings and horizontal positions","IPL","IPS choices and horizontal positions","MRL","TEX","SDL","K00 and K01 resources"}:
                new[]{"SIS","MRL","TEX","scene placements","transitions","K00 and K01 resources"},
            status="Static offline candidate. Movement, climbing, rendering and hardware compatibility require manual trials."}));
        var guide="ANCESTRAL STEPPE   /   "+target+"   /   "+p.Label+" v"+p.Version+"   /   "+p.Title+"\r\n\r\n"+
            companion.Instructions+
            (build.FieldLabel==null?"":"Field layout    "+build.FieldLabel+"    /    Load the .mhfield project to change the selection.\r\n")+
            "Private local test. This folder is for one game revision. No game testing is implied.\r\n"+
            "Close the game and back up conflicting overlays outside the active profile before copying.\r\n"+
            "Every selected area uses the same m01.arc. Do not stack this with another m01 patch.\r\n\r\n"+
            string.Join("\r\n",build.Files.Select(f=>tree+f.Input.Key))+"\r\n\r\n"+build.Conflict+"\r\n\r\n"+
            "Inspect the paths again at install time. Do not overwrite any existing archive. Isolate other Steppe mods first.\r\n"+
            "Extract just this region's sibling ZIP under "+(luma?"the SD card root with game patching enabled.":"the active Azahar user directory with the mod enabled.")+
            " Keep the paths exactly as shown. Leave saves, updates, DLC and all unrelated files alone.\r\n\r\n"+
            "Compare stock, edited and restored terrain in the same quest. Check foot contact, edges, cameras and entrances.\r\n"+
            (build.Placements!=null?MonsterNote:build.Terraced?NoMonsters:"")+
            (build.Enemy?SeltasNote:"")+
            (build.MovedGates?"Check each entrance in both directions, arrival height, camera and terrain changes.\r\n":"")+
            (build.ItemSync?"Test fixed and random gathering sites. Check prompts, rewards and both platform states.\r\n":"")+
            "Test climbing, jumps and dynamic surfaces before longer play. Stop on a collision or loading issue.\r\n\r\n"+
            "Rollback with the game closed. Verify each installed file against patchSha256 in manifest.json. If any hash differs, stop and inspect it.\r\n"+
            "Remove only the matching test files above and restore the previous files from your backup. Preserve unrelated files.\r\n";
        File.WriteAllText(Path.Combine(root,"INSTALL.txt"),guide);
        return new {region=p.Region,title=p.Title,version=p.Version,archive=Path.GetFileName(root)+".zip",flight=companion.Link,
            sha256=Bin.Hash(File.ReadAllBytes(root+".zip")),manifest=Path.GetFileName(root)+"/manifest.json",
            manifestSha256=Bin.Hash(File.ReadAllBytes(manifest)),mainSha256=Bin.Hash(build.Files[0].Bytes)};
    }

    // A null selection means grade the original. A project is an explicit
    // snapshot. The caller's active scene is never modified by batch export.
    public static string Steppe(Source active,SourceLibrary library,IDictionary<string,Project> selected,string parent,
                                bool all,bool luma,IProgress<string> progress=null) {
        var ids=selected.Keys.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
        Bin.Check(ids.Length>0 && ids.All(id=>AreaRules.Combat.Any(r=>r.Id==id)),"Select at least one supported combat area.");
        var profiles=all?Profile.All:new[]{active.Game};
        var sources=library.Copy();
        sources.Remember(active);
        string target=luma?"Luma3DS":"Azahar";
        string final=UnusedPath(active,Path.GetFullPath(parent),"Steppe-"+target+"-"+(all?"all":active.Game.Region));
        sources.Protect(final);
        var inputs=new Dictionary<Profile,Source>();
        foreach(var p in profiles) {
            if(progress!=null)progress.Report("Reading original "+p.Label+" archives…");
            var known=sources.Known(p);
            var source=known==null?sources.Resolve(p):known.Reload();
            Bin.Check(source.Game==p && source.Verified,"Confirm the "+p.Label+" v"+p.Version+" update or export the active region only.");
            Guard(source,final);
            inputs.Add(p,source);
        }
        var authors=new List<Scene>();
        var projects=new List<Project>();
        var editInfo=new List<object>();
        foreach(string id in ids) {
            if(progress!=null)progress.Report("Preparing "+id+" from "+active.Game.Region+"…");
            var s=inputs[active.Game];
            var pick=selected[id];
            Scene w;
            if(pick==null) {
                var a=s.Areas.SingleOrDefault(x=>x.Id==id);
                Bin.Check(a!=null,"Missing input for "+id);
                w=new Scene(s,a);
                Bin.Check(w.Writable,id+"   "+w.Restriction);
                w.GradeFloor();
            } else {
                Bin.Check(pick.Id==id && pick.Schema>=2 && pick.Edits.Length!=0,"Choose a matching edited project for "+id);
                w=pick.Open(s);
            }
            authors.Add(w);
            projects.Add(Project.From(w));
        }
        var list=projects.ToArray();
        var canonical=authors.ToArray();
        var builds=profiles.Select(p=>Combine(inputs[p],list,canonical,luma,progress)).ToArray();
        // Complete every regional check before creating any staging directory.
        string temp=NewFolder(active,Path.GetDirectoryName(final),".building-"+Guid.NewGuid().ToString("N"));
        var regions=new List<object>();
        foreach(var b in builds) {
            if(progress!=null)progress.Report("Verifying the "+b.Source.Game.Region+" ZIP…");
            regions.Add(StageSteppe(b,temp,target,luma));
        }
        Directory.CreateDirectory(Path.Combine(temp,"projects"));
        foreach(var project in list) {
            string relative="projects/"+project.Id+".terrain";
            string file=Path.Combine(temp,relative);
            File.WriteAllText(file,Bin.Json(project));
            Bin.Check(Project.Read(file).EditSha==project.EditSha,"Project read-back failed for "+project.Id);
            editInfo.Add(new {area=project.Id,project=relative,sha256=Bin.Hash(File.ReadAllBytes(file)),originTitle=project.Title,
                geometrySha256=project.GeometrySha,editSha256=project.EditSha,source=selected[project.Id]==null?"Floor preset":"Selected edit"});
        }
        File.WriteAllText(Path.Combine(temp,"steppe.json"),Bin.Json(new {format=1,stage="m01",target=target,projects=editInfo,regions=regions,
            status="Offline candidate only. Staging performed no installation."}));
        File.WriteAllText(Path.Combine(temp,"README.txt"),
            "ANCESTRAL STEPPE    "+target+"\r\n\r\nIncluded areas    "+string.Join(", ",ids)+"\r\n"+
            "Each ZIP is a complete set for a single region. Use exactly one for your title and revision.\r\n"+
            "Read its sibling folder's INSTALL.txt. Back up overlays and keep manifest.json for rollback.\r\n"+
            "Combining single-area ZIPs would replace the shared collision archive. Use Steppe pack to merge edits.\r\n"+
            "Open the portable projects individually in Terrain Editor. Keep this game-derived folder private.\r\n\r\n"+
            string.Join("\r\n",profiles.Select(p=>p.Label+"    v"+p.Version+"    "+p.Title))+"\r\n");
        Directory.Move(temp,final);
        return final;
    }
}
}
