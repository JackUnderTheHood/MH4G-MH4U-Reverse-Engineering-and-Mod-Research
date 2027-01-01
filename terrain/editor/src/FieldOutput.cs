using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class Output {
    public static string FieldConflict(Scene w,string romfs,string[] areas,bool enemy=false,bool actors=false) {
        var rows=new List<string>{Conflict(w,romfs,areas,enemy,actors)};
        string folder=Path.Combine(romfs,w.Source.Game.Region=="JPN"?"data":"loc/data");
        // A prior isolated patch can leave a visual model behind when a
        // different selection takes over the common collision archive.
        if(Directory.Exists(folder)){
            var extras=Directory.GetFiles(folder,"m01a*.arc").Select(Path.GetFileNameWithoutExtension)
                .Where(v=>!areas.Contains(v,StringComparer.OrdinalIgnoreCase)).OrderBy(v=>v).ToArray();
            if(extras.Length>0)rows.Add("Other area overlays outside this selection    "+String.Join(", ",extras)+
                ". Check their matching collision archive. Back them up separately before changing the selection.");
        }
        return String.Join("\r\n",rows);
    }
    static float[] Coordinates(V p){return new[]{p.X,p.Y,p.Z};}
    static SteppeBuild CombineFields(Source s,FieldChoice[] selection,FieldLayout[] authors,string label,bool luma,IProgress<string> progress) {
        var payload=new List<Payload>();
        var shared=new Dictionary<Entry,byte[]>();var info=new List<object>();
        var sharedModels=new Dictionary<string,Model>();
        var actors=selection.Any(a=>a.Monsters)?new MonsterBook(s):null;
        var placements=new List<MonsterPoint>();
        var flights=new List<FlightRoom>();
        Scene first=null;
        for(int i=0;i<selection.Length;i++) {
            var a=selection[i];
            if(progress!=null)progress.Report("Rebuilding "+s.Game.Region+"  /  "+a.Area+"    ·    "+(i+1)+" of "+selection.Length);
            var layout=FieldLayout.Open(s,a,authors[i]);
            if(a.Monsters){
                var positions=actors.Resolve(layout,a.Seltas).ToArray();
                placements.AddRange(positions);
                flights.Add(FlightRoom.Measure(s,100+layout.Number,layout.World,layout.Level.Physical,positions));
            }
            var scene=layout.World;
            var design=layout.Level;
            var light=layout.Lighting;
            if(light!=null)Bin.Check(authors[i].Lighting!=null && light.Digest()==authors[i].Lighting.Digest(),
                "Different regional lighting for "+a.Area);
            if(design==null)LayoutSolver.CheckFolds(layout,FloorFold.Build(scene,true));
            if(first==null)first=scene;
            Bin.Check(first.Shared.Sha==scene.Shared.Sha && first.Area.Shared.Key==scene.Area.Shared.Key,"Different shared stages");
            var visual=new Dictionary<Entry,byte[]>();
            var models=new Dictionary<string,Model>();var physical=new Dictionary<string,Collision>();
            if(design!=null) {
                visual=design.OutputModels;models=design.Models;physical=design.Physical;
                if(light!=null && light.Changed>0){
                    var main=scene.Surface.Member;
                    visual=new Dictionary<Entry,byte[]>(visual);
                    visual[main]=light.Colors;
                    models=new Dictionary<string,Model>(models);
                    models[main.Id]=new Model(visual[main],main);
                }
                foreach(var layer in layout.Layers.Where(l=>l.Mesh is Collision)){
                    var member=first.Shared.Entries.Single(e=>e.Id==layer.Mesh.Member.Id);
                    Bin.Check(member.Type==Entry.SBC && !shared.ContainsKey(member) &&
                        first.Shared.Raw(member).SequenceEqual(layer.Mesh.Bytes),"Mismatched room collision member");
                    var next=physical[layer.Name].Bytes;
                    if(!next.SequenceEqual(layer.Mesh.Bytes))shared.Add(member,next);
                }
                // Both archive paths contain the bridge and the pillar.
                // Match complete IDs. The two rooms reuse the leaf k00m00.
                if(layout.Number==9 || (layout.Number==4 && design.Trail)){
                    var copies=layout.Number==9?new[]{"k00m00"}:new[]{"k00m00","k01m00"};
                    if(design.OpenFord)visual=new Dictionary<Entry,byte[]>(visual);
                    foreach(var name in copies){
                        var piece=visual.Single(kv=>kv.Key.Leaf==name);
                        var e=first.Shared.Entries.Single(x=>x.Id==piece.Key.Id);
                        Bin.Check(e.Type==Entry.MOD && first.Shared.Raw(e).SequenceEqual(scene.Visual.Raw(piece.Key)),
                            "Different shared and area originals for "+e.Id);
                        if(design.OpenFord){
                            // The ford retires these props through their placement tracks.
                            // Keep the original compressed model members in both archives.
                            Bin.Check(first.Shared.Raw(e).SequenceEqual(piece.Value),"Unexpected ford prop edit");
                            visual.Remove(piece.Key);
                            continue;
                        }
                        shared.Add(e,piece.Value);sharedModels.Add(e.Id,models[e.Id]);
                    }
                }
                if(design.Span!=null){
                    visual=new Dictionary<Entry,byte[]>(visual);
                    foreach(var edit in design.Span.LocalScripts)visual.Add(edit.Key,edit.Value);
                    foreach(var edit in design.Span.Scripts){
                        var copy=first.Shared.Entries.Single(e=>e.Id==edit.Key.Id);
                        Bin.Check(copy.Type==0x4c0db839 && first.Shared.Raw(copy).SequenceEqual(scene.Visual.Raw(edit.Key)),
                            "Inconsistent bridge placement "+copy.Id);
                        shared.Add(copy,edit.Value);visual.Add(edit.Key,edit.Value);
                    }
                }
                var sis=first.Shared.Entries.Single(e=>e.Id==design.InfoMember.Id);
                Bin.Check(sis.Type==Entry.SIS && first.Shared.Raw(sis).SequenceEqual(scene.Shared.Raw(design.InfoMember)),"Mismatched SIS");
                shared.Add(sis,design.Info);
            }else foreach(var layer in layout.Layers) {
                var mesh=layer.Mesh;
                var key=mesh.Member;
                bool extend=layout.Route && (layer==layout.Ground || layer==layout.Shell || layer==layout.Camera || layer==layout.Surface);
                if(mesh is Model) {
                    if(mesh.Changes==0 && !extend)continue;
                    var m=(Model)mesh;
                    var d=FieldStreams.EncodeModel(m);
                    if(layer==layout.Surface && light!=null)light.Write(d);
                    if(extend) {
                        d=EarthworkModel.Append(new Model(d,key),layout.Bank);
                        models[key.Id]=new Model(d,key);
                    }else models[key.Id]=m;
                    visual.Add(key,d);
                }else{
                    var c=(Collision)mesh;
                    var member=first.Shared.Entries.Single(e=>e.Id==key.Id);
                    Bin.Check(member.Type==Entry.SBC && !shared.ContainsKey(member) &&
                        first.Shared.Raw(member).SequenceEqual(c.Bytes),"Mismatched shared collision member");
                    var d=c.EncodeField(layout.Route);
                    if(extend)d=Collision.InspectField(d,key).AddCauseway(layout.Bank);
                    physical.Add(layer.Name,Collision.InspectField(d,key));
                    if(!c.Bytes.SequenceEqual(d))shared.Add(member,d);
                }
            }
            Bin.Check(visual.ContainsKey(scene.Surface.Member) && shared.Keys.Any(e=>e.Id==scene.Ground.Member.Id),
                "No coordinated terrain edit in "+a.Area+". Clear its export checkbox or raise its strength.");
            var gathering=layout.Gathering;
            if(gathering!=null)gathering.Merge(first.Shared,shared);
            var landings=new List<object>();
            foreach(var gate in layout.Gates.Where(t=>t.Arrival)){
                V before,after;
                int b=scene.Ground.Support(gate.Position,10000,out before);
                var ground=physical["g00"];
                var adjusted=layout.LandingPosition(gate,false);
                int r=ground.Support(adjusted,10000,out after);
                Bin.Check(b>=0 && r>=0,"Unresolved landing");
                float old=scene.Ground.Faces[b].Y(scene.Ground.Original,before);
                float next=ground.Faces[r].Y(ground.Original,after);
                float expected=design!=null && (design.Moves(gate.Peer) || layout.Number==9)?(design.Terraced?design.ArrivalSupport(gate):design.Height):old;
                Bin.Check(Math.Abs(expected-next)<(design==null?.002:.01),"Unexpected landing height in "+a.Area);
                landings.Add(new {from=gate.Peer,tag=gate.Tag,originalFace=b,outputFace=r,x=gate.Position.X,z=gate.Position.Z,oldY=old,newY=next,oldSisY=gate.Position.Y,newSisY=adjusted.Y});
            }
            object approach=null;
            if(layout.Route) {
                var walk=FieldWalk.Check(physical["g00"],physical["w00"],physical["w00-shell"],new FieldScenery(layout));
                approach=new {newVertices=layout.Bank.Points.Length,newFaces=layout.Bank.Faces.Length,walkSamples=walk.Samples,
                    steepestAlongLine=walk.Steepest,steepestSupportFace=walk.FaceGrade,retainedRise=walk.Rise,
                    note="Host section test with a 74 x 220 clearance gauge. The climb between the two sections needs a game trial."};
            }
            info.Add(new{area=a.Area,lighting=light==null?null:light.Report(),originTitle=authors[i].World.Source.Game.Title,geometrySha256=a.Geometry,
                strength=design==null?a.Strength:100,marks=design==null?a.Marks.Count:0,approach=approach,landings=landings,
                design=design==null?null:new {name=design.Terraced?design.Name:design.Single?"Single floor":"Raised basin",height=design.Height,
                    refinementPasses=layout.LevelPasses,refinementResidual=layout.LevelResidual,
                    floorFaces=design.Single?design.Floor.Faces.Length:layout.Number==9?461:0,matchedEdges=design.Single?design.Floor.InteriorEdges:0,
                    sis=design.InfoMember.Id,anchorBefore=Coordinates(V.Read(scene.Shared.Raw(design.InfoMember),8)),anchorAfter=Coordinates(V.Read(design.Info,8)),
                    movedGatePeers=layout.Gates.Where(g=>g.Arrival && design.Moves(g.Peer)).Select(g=>g.Peer).ToArray()},
                gathering=gathering==null?null:new {candidates=gathering.Sites.Count,adjusted=gathering.Changed,
                    sites=gathering.Sites.Select(r=>new {set=r.File,label=r.Label,yOffset=r.Offset,source=r.Basis,
                        radiusXZ=r.Radius,halfHeight=r.HalfHeight,
                        before=Coordinates(r.Original),after=Coordinates(r.Position),oldSupport=r.Before,newSupport=r.After}).ToArray()},
                nativeFloorBeforeExtension=FieldStats.Measure(layout),sweeps=layout.Iterations,residual=layout.Residual});
            payload.Add(new Payload{Input=scene.Area.Visual,Original=scene.Visual,Changed=visual,FieldModels=models,
                Bytes=scene.Visual.WriteField(visual,layout.Route || (design!=null && (design.Single || design.MeadowFit || design.Refined))),Combat=true});
        }
        payload.Insert(0,new Payload{Input=first.Area.Shared,Original=first.Shared,Changed=shared,FieldModels=sharedModels,
            Bytes=first.Shared.WriteField(shared,selection.Any(q=>q.WithRoute || q.PoolFit || q.Refined || (q.LevelRoom && q.Area=="m01a07"))),Combat=true});
        bool enemy=selection.Any(a=>a.Seltas);
        object log=null;
        if(actors!=null)log=AddPlacements(payload,actors,placements);
        else if(enemy)payload.Add(SeltasArchive(s));
        string overlay=Source.OverlayRoot(s.Game);
        string conflict=!luma && Directory.Exists(overlay)?FieldConflict(first,overlay,selection.Select(q=>q.Area).ToArray(),enemy,actors!=null):
            "No installed overlay inspected. Check for conflicts before installation.";
        return new SteppeBuild{Source=s,Flights=flights,Files=payload.ToArray(),Areas=info.ToArray(),FieldLabel=label,Conflict=conflict,
            Terraced=selection.Any(q=>q.Terraced),Enemy=enemy,Placements=log,MovedGates=selection.Any(q=>q.LevelRoom),ItemSync=selection.Any(q=>q.SyncItems)};
    }
    public static string Fields(Source active,SourceLibrary library,FieldProject project,string parent,bool all,bool luma,
            IProgress<string> progress=null,IDictionary<string,FieldLayout> cache=null) {
        project.Validate();
        var selection=project.Areas.Where(a=>a.Include).OrderBy(a=>a.Area,StringComparer.Ordinal).ToArray();
        Bin.Check(selection.Length>0,"Select an area to export.");
        var profiles=all?Profile.All:new[]{active.Game};
        var lib=library.Copy();lib.Remember(active);
        string target=luma?"Luma3DS":"Azahar";
        string label="Fields-"+(selection.Length==7?"All":String.Join("-",selection.Select(a=>a.Area.Substring(4))))+
            (selection.Any(q=>q.LevelRoom)?(selection.Any(q=>(q.Area=="m01a04" || q.Area=="m01a07") && !q.LevelRoom)?
                "-Level"+String.Join("-",selection.Where(q=>q.LevelRoom).Select(q=>q.Area.Substring(4))):"-Level"):
                selection.Any(q=>q.WithRoute)?"-Approach":"-Grade");
        if(selection.Any(q=>q.Terraced)){
            label="Fields-"+String.Join("-",selection.Select(a=>a.Area.Substring(4)))+"-Terraces";
            if(selection.Any(q=>!q.Terraced))label+="-"+String.Join("-",selection.Where(q=>q.Terraced).Select(a=>a.Area.Substring(4)));
            if(selection.Any(q=>q.Monsters))label+="-Actors";
            if(selection.Any(q=>q.Seltas))label+="-Seltas";
        }
        if(selection.All(q=>!q.LevelRoom && q.SyncItems))label+="-Items";
        if(selection.Any(q=>q.RaisedBridge))label+="-Native04";
        if(selection.Any(q=>q.OpenFord))label+="-Ford04";
        else if(selection.Any(q=>q.RestoreWestBank))label+="-Bank";
        if(selection.Any(q=>q.Light.Enabled)){
            label+="-Lit";
            if(selection.Any(q=>(q.RaisedBridge || q.OpenFord) && q.Light.Enabled) && selection.Length>1 &&
                selection.All(q=>q.RaisedBridge || q.OpenFord || !q.Light.Enabled))label+="04";
        }
        string final=UnusedPath(active,Path.GetFullPath(parent),label+"-"+target+"-"+(all?"all":active.Game.Region));
        lib.Protect(final);
        var sources=new Dictionary<Profile,Source>();
        foreach(var p in profiles){
            if(progress!=null)progress.Report("Verifying original archives    ·    "+p.Label);
            var known=lib.Known(p);
            var src=known==null?lib.Resolve(p):known.Reload();
            Bin.Check(src.Game==p && src.Verified,"Confirm the "+p.Label+" update or export just the active region.");
            Guard(src,final);sources.Add(p,src);
        }
        var authors=new List<FieldLayout>();
        foreach(var a in selection) {
            if(progress!=null)progress.Report("Grading "+a.Area+"    ·    "+active.Game.Label);
            FieldLayout prior=null;
            if(cache!=null)cache.TryGetValue(a.Area,out prior);
            var layout=FieldLayout.Open(sources[active.Game],a,prior);
            authors.Add(layout);
            if(cache!=null)cache[a.Area]=layout;
        }
        var builds=profiles.Select(p=>CombineFields(sources[p],selection,authors.ToArray(),label,luma,progress)).ToArray();
        var temp=NewFolder(active,Path.GetDirectoryName(final),".checking-"+Guid.NewGuid().ToString("N"));
        var regions=new List<object>();
        foreach(var build in builds) {
            if(progress!=null)progress.Report("Reading back "+build.Source.Game.Region+"    ·    "+target);
            regions.Add(StageSteppe(build,temp,target,luma));
        }
        var path=Path.Combine(temp,"Steppe.mhfield");project.Save(active,path);
        File.WriteAllText(Path.Combine(temp,"fields.json"),Bin.Json(new {format=1,stage="m01",target=target,selection=selection,revision=project.Revision,levelMask=project.LevelMask,
            projectSha256=Bin.Hash(File.ReadAllBytes(path)),regions=regions,validation="Offline only. No game or hardware run."}));
        File.WriteAllText(Path.Combine(temp,"README.txt"),
            "ANCESTRAL STEPPE    /    "+target+"\r\n\r\n"+
            "Plan    "+project.Revision+"\r\nSelection    "+String.Join(", ",selection.Select(a=>a.Area))+"\r\n"+
            "Open Steppe.mhfield in Field layout to adjust the grading or change the selection.\r\n"+
            (selection.Any(q=>q.Terraced)?String.Join("",selection.Where(q=>q.Terraced).Select(q=>"Area "+q.Area.Substring(4)+"    "+LevelDesign.Title(int.Parse(q.Area.Substring(4)))+". Check both directions at every entrance.\r\n")):"")+
            (selection.Any(q=>q.Area=="m01a09" && q.Terraced)?"Area 09 keeps the upper web and three arrival records. The native nest, water and steps are protected. Check the pillar, vine climbs, drops and the F2 item site.\r\n":"")+
            (selection.Any(q=>q.Monsters)?MonsterNote:selection.Any(q=>q.Terraced)?NoMonsters:"")+
            (selection.Any(q=>q.Seltas)?SeltasNote:"")+
            (selection.Any(q=>q.LevelRoom && !q.Terraced && q.Area=="m01a04")?"Area 04 raises the western basin and the 09 entrance to Y -200.\r\n":"")+
            (selection.Any(q=>q.LevelRoom && !q.Terraced && q.Area=="m01a07")?"Area 07 has one floor at Y 8000 and three paired gate updates.\r\n":"")+
            (selection.Any(q=>q.SyncItems)?"IPS positions follow their support. Verify gathering prompts, random sites and both platform states.\r\n":"")+
            (selection.Any(q=>q.WithRoute)?"Area 07 includes an experimental permanent bank. Test each entrance and both platform states.\r\n":"")+
            "Pick a single region ZIP. All Steppe patches share m01.arc and cannot be stacked.\r\n"+
            "Read the matching INSTALL.txt and retain its manifest.json for rollback. Keep all archives private.\r\n");
        Directory.Move(temp,final);return final;
    }
}
}
