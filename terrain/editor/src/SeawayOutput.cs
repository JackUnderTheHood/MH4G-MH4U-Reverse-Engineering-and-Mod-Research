using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class Output {
    // Quest and enemy archives are shared by the entire game. A companion
    // rebuild carries the reviewed five-room offsets into the three archives.
    // It never reads an installed overlay or emits an m01 stage file.
    static readonly string[,] PriorActors={
        {"0c8f731e041d2179b9d9f51c180858c67ee5f4c8b74fa504d1439a08cff210d2",
         "6813a8bf1425307d87f527b16e6166c89dd5077021c71fe862ddd67880dc1c48"},
        {"d31c721460e7c004b89a2227c7c6fc17681cc534370f19b0203eac7734644d51",
         "9f040070bdc8aa577b2c13986f5a7ae2e2f32b8fe927614f3f908af849ed2109"}};
    static List<MonsterPoint> CarrySteppe(Source s,MonsterBook book,IProgress<string> progress,List<FlightRoom> heights) {
        var prior=FieldProject.Terraces(4,6,7,8,9);
        prior.Revision="0.8.1";prior.Validate();
        var points=new List<MonsterPoint>();
        foreach(var choice in prior.Areas.Where(a=>a.Include)){
            if(progress!=null)progress.Report(s.Game.Region+"   /   Checking the saved Steppe placements   ·   "+choice.Area);
            var room=FieldLayout.Open(s,choice);
            var actors=book.Resolve(room,choice.Seltas).ToArray();
            points.AddRange(actors);
            heights.Add(FlightRoom.Measure(s,100+room.Number,room.World,room.Level.Physical,actors));
        }
        var files=new List<Payload>();
        AddPlacements(files,book,points);
        for(int j=0;j<3;j++){
            var file=files.Single(f=>f.Input==book.Sources[j]);
            var key=PriorActorHash(s,j);
            Bin.Check(Bin.Hash(file.Bytes)==key,"Cannot reproduce the 0.8.1 companion positions for "+file.Input.Key);
        }
        return points;
    }

    static object SeawayReport(SeawayRoom room){
        var world=room.World;
        var gates=room.Gates.Select(g=>{
            V output=room.Routes[g];
            return new {peer=g.Peer,arrival=g.Arrival,tag=g.Tag,previous=Coordinates(g.Position),result=Coordinates(output),
                before=g.Arrival?(float?)room.Bed(g.Position,false):null,after=g.Arrival?(float?)room.Bed(g.Position,true):null,
                basis=g.Arrival?"Local support":room.Drops.ContainsKey(g.Peer)?"Local drop rim":"Exit threshold"};
        }).ToArray();
        var sites=room.Items.Select(g=>new {label=g.Label,offset=g.Offset,previous=Coordinates(g.Original),result=Coordinates(g.Position),
            before=g.Before,after=g.After,radius=g.Radius,halfHeight=g.HalfHeight}).ToArray();
        var g00=room.Ground;
        return new {area=room.Number,percent=room.Percent,referencePeer=room.Anchor,datum=room.Datum,
            center=Coordinates(room.Center),previousCenter=Coordinates(room.BaseCenter),routes=gates,
            exits=room.Paths.Values.OrderBy(r=>r.Exit.Peer).Select(r=>new {peer=r.Exit.Peer,radius=r.Exit.Radius,
                halfHeight=r.Exit.HalfHeight,drop=r.Drop,original=Coordinates(r.At(false)),threshold=Coordinates(r.At(true)),
                signedOffset=room.Routes[r.Exit].Y-r.At(true).Y}).ToArray(),sites=sites,
            anchors=room.Pairs.Select(ids=>new {lower=ids[0],upper=ids[1],
                before=g00.Original[ids[1]].Y-g00.Original[ids[0]].Y,after=g00.Points[ids[1]].Y-g00.Points[ids[0]].Y}).ToArray(),
            layers=SeawayRoom.LayerNames.Select(k=>new {name=k,moved=world.Layers[k].Changes,faces=world.Layers[k].Faces.Length}).ToArray(),
            modelVertices=room.Model.Changes,lighting=room.Model.Lighting.Report()};
    }
    sealed class IceBuild {
        public Source Input;
        public readonly List<FlightRoom> Flights=new List<FlightRoom>();
        public Payload[] Files;
        public object[] Areas;
        public object Placements;
        public List<string> Identities=new List<string>();
    }
    static IceBuild BuildSeaway(Source source,SeawayPlan plan,IProgress<string> progress) {
        var result=new IceBuild{Input=source};
        var book=new MonsterBook(source);
        var prior=plan.KeepSteppe?CarrySteppe(source,book,progress,result.Flights):new List<MonsterPoint>();
        var selected=new List<MonsterRecord>();
        for(int j=0;j<3;j++)selected.AddRange(MonsterTables.Read(book.Contents[j],j,4));
        var actor=new List<MonsterPoint>();
        var areas=new List<object>();
        var payload=new List<Payload>();
        Scene first=null;Entry item=null;byte[] ips=null;
        var shared=new Dictionary<Entry,byte[]>();
        foreach(int n in SeawayPlan.Numbers.Where(n=>plan.Amount(n)>0)){
            if(progress!=null)progress.Report(source.Game.Region+"   /   Fitting the floor and scenery   ·   Area 0"+n);
            var room=new SeawayRoom(source,n);plan.Apply(room);
            var world=room.World;
            if(first==null){
                first=world;item=room.ItemSet;ips=first.Shared.Raw(item);
            }
            Bin.Check(first.Shared.Sha==world.Shared.Sha,"Regional archive changed during export");
            foreach(string key in SeawayRoom.LayerNames){
                var c=world.Layers[key];
                var member=first.Shared.Entries.Single(e=>e.Id==c.Member.Id);
                var data=c.EncodeField(levelRoom:true,seaway:true);
                Bin.Check(c.Changes>0 && data.Length==member.Size,"Incomplete Seaway collision layer");
                shared.Add(member,data);
            }
            room.MergeSites(ips);
            shared.Add(first.Shared.Entries.Single(e=>e.Id==room.Info.Id),room.AreaInfo());
            var m=room.Model;
            var model=FieldStreams.EncodeModel(m,levelRoom:true,seaway:true);
            m.Lighting.Write(model);
            var changes=new Dictionary<Entry,byte[]>{{m.Member,model}};
            if(n==3)changes.Add(room.CameraZones,room.FallZones());
            payload.Add(new Payload{Input=world.Area.Visual,Original=world.Visual,Model=m,Combat=true,
                Changed=changes,Bytes=world.Visual.Write(changes)});
            var positions=selected.Where(r=>r.Area==n).Select(room.Place).ToArray();
            actor.AddRange(positions);
            result.Flights.Add(FlightRoom.Measure(source,400+n,world,world.Layers,positions));
            areas.Add(SeawayReport(room));
            // The entire regional file need not match. Compare the geometry
            // and reviewed colours, with no asset copied across titles.
            string identity=Bin.Json(new {ground=room.Ground.Points.Select(p=>p.Y).ToArray(),
                visible=m.Points.Select(p=>p.Y).ToArray(),lighting=m.Lighting.Digest(),sis=Bin.Hash(room.AreaInfo())});
            result.Identities.Add(Bin.Hash(System.Text.Encoding.UTF8.GetBytes(identity)));
        }
        Bin.Check(first!=null,"Raise the correction in at least one room to export");
        shared.Add(item,ips);
        payload.Insert(0,new Payload{Input=first.Area.Shared,Original=first.Shared,Combat=true,
            Changed=shared,Bytes=first.Shared.Write(shared)});
        var all=prior.Concat(actor).ToList();
        Bin.Check(all.GroupBy(p=>new{p.Record.Archive,p.Record.File,p.Record.Offset}).All(rows=>rows.Count()==1),
            "Overlapping actor changes in different stages");
        AddPlacements(payload,book,all);
        result.Placements=new {format=1,stage="m04",selected=actor.Count,adjusted=actor.Count(p=>p.Changed),
            carriedSteppeChanges=prior.Count(p=>p.Changed),records=actor.Select(p=>p.Audit()).ToArray()};
        result.Files=payload.ToArray();result.Areas=areas.ToArray();
        return result;
    }

    static object WriteSeaway(IceBuild build,string parent,bool luma,SeawayPlan plan) {
        var s=build.Input;var game=s.Game;
        string target=luma?"Luma3DS":"Azahar";
        string baseName=plan.KeepSteppe?"Steppe081":"Stock";
        string root=NewFolder(s,parent,game.Region+"-Seaway-"+baseName+"-"+target);
        string tree=(luma?"luma/titles/":"load/mods/")+game.Title+"/romfs/";
        var files=WriteFiles(root,tree,build.Files);
        WriteZip(root,tree,build.Files);
        var companion=FlightExport.Write(s,root,luma,build.Flights);
        string manifest=Path.Combine(root,"manifest.json");
        File.WriteAllText(Path.Combine(root,"placements.json"),Bin.Json(build.Placements));
        File.WriteAllText(manifest,Bin.Json(new {format=1,revision="0.9.0",stage="m04",titleId=game.Title,game=game.Label,
            update=game.Version,target=target,plan=plan.Digest(),actorBase=baseName,areas=build.Areas,files=files,
            verification="Archive read-back and editor geometry only. No emulator or hardware test."}));
        string list=String.Join("\r\n",build.Files.Select(file=>tree+file.Input.Key));
        File.WriteAllText(Path.Combine(root,"INSTALL.txt"),
            "FROZEN SEAWAY    /    "+game.Label+" v"+game.Version+"    /    "+target+"\r\n\r\n"+
            companion.Instructions+
            (plan.KeepSteppe?"For the five-room Steppe 0.8.1 or 0.8.2 Actors + Seltas build only. Its m01 archives remain in place.\r\n":
                "For stock position files. Do not install over a Steppe actor pack or custom quests.\r\n")+
            "Private test material. No emulator or hardware run. Exit the game before changing any overlay.\r\n"+
            "Back up every existing file below and note which paths were absent. Compare against manifest.json.\r\n"+
            "The three actor archives replace whole files. Check all conflicts before installing a single matching ZIP.\r\n\r\n"+
            list+"\r\n\r\n"+
            (luma?"Extract from the SD root with game patching enabled.":"Extract from the selected Azahar user directory.")+
            " Keep the path prefix shown above. Leave the original game, saves, updates and DLC untouched.\r\n"+
            "Check all entrances, both drops in 03, the ledges, camera, lighting, gathering, spawns and retreats.\r\n"+
            "To undo, close the game. Verify all staged hashes. If any differ, stop and inspect them. Restore each saved\r\n"+
            "overlay file and remove only matching test files that were absent before. Leave other overlays alone.\r\n");
        return new {region=game.Region,archive=Path.GetFileName(root)+".zip",sha256=Bin.Hash(File.ReadAllBytes(root+".zip")),flight=companion.Link,
            manifest=Path.GetFileName(root)+"/manifest.json",manifestSha256=Bin.Hash(File.ReadAllBytes(manifest))};
    }

    public static string Seaway(Source active,SourceLibrary library,SeawayPlan settings,string parent,
        bool luma,bool all,IProgress<string> progress=null){
        var plan=settings.Copy();
        Bin.Check(plan.Grade.Any(a=>a>0),"Raise the correction in at least one room to export");
        var profiles=all?Profile.All:new[]{active.Game};
        var sources=library.Copy();sources.Remember(active);
        string target=luma?"Luma3DS":"Azahar";
        string final=UnusedPath(active,Path.GetFullPath(parent),target+(plan.KeepSteppe?"-Steppe081":"-Stock")+(all?"":"-"+active.Game.Region));
        sources.Protect(final);
        var builds=new List<IceBuild>();
        foreach(var p in profiles){
            if(progress!=null)progress.Report("Checking original "+p.Label+" v"+p.Version+" files");
            var src=sources.Known(p)==null?sources.Resolve(p):sources.Known(p).Reload();
            Bin.Check(src.Game==p && src.Verified,"Confirm the original "+p.Label+" v"+p.Version+" update");
            Guard(src,final);
            var build=BuildSeaway(src,plan,progress);
            if(builds.Count>0)Bin.Check(builds[0].Identities.SequenceEqual(build.Identities),"Regional Seaway geometry mismatch");
            builds.Add(build);
        }
        string temp=NewFolder(active,Path.GetDirectoryName(final),".checking-"+Guid.NewGuid().ToString("N"));
        var packs=new List<object>();
        foreach(var build in builds){
            if(progress!=null)progress.Report("Verifying the "+build.Input.Game.Region+" archives and ZIP");
            packs.Add(WriteSeaway(build,temp,luma,plan));
        }
        plan.Save(active,Path.Combine(temp,"Seaway.mhice"));
        File.WriteAllText(Path.Combine(temp,"seaway.json"),Bin.Json(new{format=1,revision="0.9.0",target=target,stage="m04",
            plan=plan.Digest(),steppe081=plan.KeepSteppe,regions=packs,geometry=builds[0].Identities}));
        Directory.Move(temp,final);return final;
    }
}
}
