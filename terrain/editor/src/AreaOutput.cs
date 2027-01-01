using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace Terrain {
static partial class Output {
    static void AreaChange(Arc file,Dictionary<Entry,byte[]> edits,Entry member,byte[] data){
        Bin.Check(member!=null && data!=null,"Missing replacement data");
        var e=file.Entries.Single(t=>t.Id==member.Id);
        if(!file.Raw(e).SequenceEqual(data))edits.Add(e,data);
    }
    sealed class AreaGroup {
        public string Recipe;
        public readonly List<Payload> Files=new List<Payload>();
        public readonly List<object> Reports=new List<object>();
        public readonly List<string> Identities=new List<string>();
        public readonly List<MonsterPoint> Actors=new List<MonsterPoint>();
        public readonly List<FlightRoom> Flights=new List<FlightRoom>();
    }
    static MonsterRecord[] StageActors(MonsterBook book,int s){
        return Enumerable.Range(0,3).SelectMany(i=>MonsterTables.Read(book.Contents[i],i,s)).ToArray();
    }
    static AreaGroup BuildGroup(Source src,MonsterBook book,int stage,AreaChoice[] rooms,IProgress<string> progress){
        var group=new AreaGroup{Recipe=Bin.Json(rooms.Select(c=>c.Fields()).ToArray())};
        var rec=StageActors(book,stage);
        var edits=new Dictionary<Entry,byte[]>();
        var models=new Dictionary<string,Model>();
        Arc main=null;Resource input=null;Entry item=null;byte[] ips=null;
        foreach(var choice in rooms){
            if(progress!=null)progress.Report(src.Game.Region+"   /   "+AreaCatalog.Stage(stage)+"   /   Area "+(choice.Code%100).ToString("00"));
            var a=choice.Fit(src);var w=a.World;
            if(main==null){
                main=w.Shared;input=w.Area.Shared;item=a.ItemSet;ips=main.Raw(item);
            }
            Bin.Check(a.Stage==stage && main.Sha==w.Shared.Sha && a.ItemSet.Id==item.Id,"Source changed during export");
            foreach(var layer in a.Physical.Values)AreaChange(main,edits,layer.Member,layer.Bytes);
            foreach(var t in a.SharedTracks)AreaChange(main,edits,t.Key,t.Value);
            AreaChange(main,edits,a.Info,a.AreaInfo());
            if(choice.Still)AreaChange(main,edits,a.FlowTable,a.StillSand());
            a.MergeSites(ips);

            var visual=new Dictionary<Entry,byte[]>();
            var final=new Model(a.Visual,a.Model.Member);
            var roomModels=new Dictionary<string,Model>{{final.Member.Id,final}};
            if(a.Pillar!=null){
                var post=a.Pillar;
                var local=w.Visual.Find(Entry.MOD,post.Member.Leaf);
                AreaChange(main,edits,post.Member,post.Bytes);
                AreaChange(w.Visual,visual,local,post.Bytes);
                models.Add(post.Member.Id,post);
                roomModels.Add(local.Id,post);
            }
            foreach(var side in a.Scenery){
                AreaChange(w.Visual,visual,side.Member,side.Bytes);
                roomModels.Add(side.Member.Id,side);
            }
            AreaChange(w.Visual,visual,a.Model.Member,a.Visual);
            foreach(var t in a.RoomTracks)AreaChange(w.Visual,visual,t.Key,t.Value);
            byte[] camera=a.CameraInfo();
            if(camera!=null)AreaChange(w.Visual,visual,a.CameraZones,camera);
            Bin.Check(visual.Count>0 || a.Code==1506,"No visual edits for "+a.Name);
            if(visual.Count>0)group.Files.Add(new Payload{Input=w.Area.Visual,Original=w.Visual,FieldModels=roomModels,Combat=true,
                Changed=visual,Bytes=w.Visual.WriteAreas(visual)});
            var actors=rec.Where(r=>r.Area==a.Number).Select(a.Place).ToArray();
            group.Actors.AddRange(actors);
            group.Flights.Add(FlightRoom.Measure(src,a.Code,w,a.Physical,actors));
            group.Identities.Add(AreaIdentity(a,final));
            group.Reports.Add(AreaReport(a,choice,final));
        }
        AreaChange(main,edits,item,ips);
        if(stage==17){
            var other=main.Find(FieldGathering.SetType,"m17d_q60141");
            Bin.Check(other!=null && main.Raw(other).SequenceEqual(main.Raw(item)) &&
                !edits.Keys.Any(e=>e.Leaf.StartsWith("m17a07")),"Unexpected daytime room or quest data");
            AreaChange(main,edits,other,ips);
        }
        if(edits.Count>0)group.Files.Insert(0,new Payload{Input=input,Original=main,FieldModels=models,Combat=true,Changed=edits,Bytes=main.WriteAreas(edits)});
        return group;
    }

    static string HashList(IEnumerable<string> hashes){
        return Bin.Hash(Encoding.ASCII.GetBytes(String.Join("\n",hashes)));
    }
    static readonly string[,] IceActors={
        {"70a83b5825ea7d00d34857083cdcac0556f599e89e9daa1b02f8d02ebc923c2e",
         "05dc7ce727bec391753e004e71b436dacbf5cc82acc4da701e788521bcb5eebf"},
        {"5e0eda62ec90266bbd2ccd583e3542bdbc7e25e5390d73553c34266bca04b3ed",
         "246a28bbdd866df998a22ab6fee0fa3ed597496c6f50c0458ac783cfb31ed0a5"}};
    sealed class AreaBuild {
        public Source Input;
        public MonsterBook Book;
        public List<MonsterPoint> Steppe,Ice;
        public readonly List<FlightRoom> SteppeHeights=new List<FlightRoom>(),IceHeights=new List<FlightRoom>();
        public Dictionary<int,AreaGroup> Stages=new Dictionary<int,AreaGroup>();
        public AreaGroup[] Groups(AreaPlan p){
            return p.Rooms.Where(c=>c.Include).GroupBy(c=>c.Code/100).Select(g=>{
                AreaGroup result;
                Bin.Check(Stages.TryGetValue(g.Key,out result) && result.Recipe==Bin.Json(g.Select(c=>c.Fields()).ToArray()),
                    "Room selection or settings changed since preparation");
                return result;
            }).ToArray();
        }
        public List<MonsterPoint> Carry(AreaPlan p,IProgress<string> progress){
            var points=new List<MonsterPoint>();
            if(p.Selected().SequenceEqual(new[]{1506}))return points;
            if(p.KeepSteppe){
                if(Steppe==null)Steppe=CarrySteppe(Input,Book,progress,SteppeHeights);
                points.AddRange(Steppe);
            }
            if(p.KeepIce){
                if(Ice==null){
                    Ice=new List<MonsterPoint>();var rows=StageActors(Book,4);
                    foreach(int n in SeawayPlan.Numbers){
                        if(progress!=null)progress.Report(Input.Game.Region+"   /   Checking Seaway 0.9.0   /   Area 0"+n);
                        var room=new SeawayRoom(Input,n);
                        var positions=rows.Where(r=>r.Area==n).Select(room.Place).ToArray();
                        Ice.AddRange(positions);
                        IceHeights.Add(FlightRoom.Measure(Input,400+n,room.World,room.World.Layers,positions));
                    }
                }
                points.AddRange(Ice);
                var old=new List<Payload>();AddPlacements(old,Book,points);
                Bin.Check(HashList(old.Select(f=>Bin.Hash(f.Bytes)))==IceActors[Input.Game.Region=="JPN"?0:1,p.KeepSteppe?1:0],
                    "Unable to reproduce the previous Seaway placements");
            }
            return points;
        }
    }

    sealed class AreaPack {
        public Source Input;
        public FlightRoom[] Flights;
        public Payload[] Files;
        public object[] Reports;
        public object Placements;
        public string[] Identities;
    }
    static AreaPack Assemble(AreaBuild build,AreaPlan plan,IProgress<string> progress){
        var groups=build.Groups(plan);
        var payload=groups.SelectMany(g=>g.Files).ToList();
        var carry=build.Carry(plan,progress);
        var flights=groups.SelectMany(g=>g.Flights).ToList();
        if(!plan.Selected().SequenceEqual(new[]{1506})){
            if(plan.KeepSteppe)flights.AddRange(build.SteppeHeights);
            if(plan.KeepIce)flights.AddRange(build.IceHeights);
        }
        var selected=groups.SelectMany(g=>g.Actors).ToList();
        var actors=carry.Concat(selected).ToList();var book=build.Book;
        int isolated=0;
        foreach(int i in new[]{2,0,1}){
            var arc=book.Contents[i];int count;
            var edits=AreaChanges(arc,i,actors,out count);isolated+=count;
            if(edits.Count>0)payload.Add(new Payload{Input=book.Sources[i],Original=arc,Changed=edits,Bytes=arc.WriteAreas(edits)});
        }
        Bin.Check(payload.Count>0,"No changes to export. Enable lighting for Volcanic 06 or select another room.");
        Bin.Check(payload.Select(e=>e.Input.Key).Distinct().Count()==payload.Count,"Conflicting output paths");
        return new AreaPack{Input=build.Input,Flights=flights.ToArray(),Reports=groups.SelectMany(g=>g.Reports).ToArray(),Files=payload.ToArray(),
            Identities=groups.SelectMany(g=>g.Identities).ToArray(),Placements=new{format=2,
            archives=book.Sources.Select(r=>r.Key).ToArray(),selected=selected.Count,adjusted=selected.Count(p=>p.Changed),
            carried=carry.Count(p=>p.Changed),privateArrays=isolated,records=actors.Select(p=>new{stage=p.Record.Stage,
                carried=p.Record.Stage==1 || p.Record.Stage==4 && plan.KeepIce,data=p.Audit()}).ToArray()}};
    }

    static object WriteAreaPack(AreaPack pack,string parent,bool luma,AreaPlan plan){
        var s=pack.Input;var game=s.Game;
        string target=luma?"Luma3DS":"Azahar";
        string root=NewFolder(s,parent,game.Region+"-Areas-"+plan.SetName()+"-"+plan.BaseName()+"-"+target);
        string tree=(luma?"luma/titles/":"load/mods/")+game.Title+"/romfs/";
        var files=WriteFiles(root,tree,pack.Files);
        WriteZip(root,tree,pack.Files);
        var companion=FlightExport.Write(s,root,luma,pack.Flights);
        string manifest=Path.Combine(root,"manifest.json");
        string positions=Path.Combine(root,"placements.json");
        File.WriteAllText(positions,Bin.Json(pack.Placements));
        File.WriteAllText(manifest,Bin.Json(new{format=1,revision=AreaPlan.Version,titleId=game.Title,game=game.Label,
            update=game.Version,target=target,plan=plan.Digest(),actorBase=plan.BaseName(),areas=pack.Reports,files=files,
            positionsSha256=Bin.Hash(File.ReadAllBytes(positions)),geometry=pack.Identities,
            verification="Archive read-back and editor geometry. No emulator or hardware run."}));
        bool lightOnly=plan.Selected().SequenceEqual(new[]{1506});
        bool hasVolcanic06=pack.Files.Any(x=>x.Input.Key==s.StagePrefix+"m15a06.arc");
        File.WriteAllText(Path.Combine(root,"INSTALL.txt"),
            "TERRAIN SET    /    "+game.Label+" v"+game.Version+"    /    "+target+"\r\n\r\n"+
            String.Join("\r\n",plan.Selected().Where(i=>i!=1506 || hasVolcanic06).GroupBy(i=>i/100).Select(g=>AreaCatalog.Stage(g.Key)+"    "+
                String.Join(", ",g.Select(i=>(i%100).ToString("00")))))+"\r\n\r\n"+
            (lightOnly?"Volcanic Hollow 06 lighting only. Keep the original room geometry and the matching shared archives.\r\n":
            (plan.KeepSteppe?"Keep the five-room Steppe 0.8.1 or 0.8.2 Actors + Seltas maps in place.\r\n":"Requires original Steppe placements.\r\n")+
            (plan.KeepIce?"Keep the two 0.9.0 Seaway rooms and their shared map in place.\r\n":"")+
            "One complete private test overlay. Other edited rooms must be in this set or named above.\r\n"+
            "Do not stack packs. Quest and enemy files replace whole archives. Never overwrite custom quests.\r\n")+
            companion.Instructions+
            "Close the game first. Check the overlay and back up all paths below, including a record of missing files.\r\n"+
            "Check your title and target and unpack just one matching ZIP at "+
            (luma?"the SD root with game patching enabled.":"the selected Azahar user root.")+"\r\n"+
            "Keep the listed path prefix. Leave saves, updates, the original game and DLC untouched.\r\n\r\n"+
            String.Join("\r\n",pack.Files.Select(f=>tree+f.Input.Key))+"\r\n\r\n"+
            "Verify against manifest.json. Test entrances, falls, lighting, surfaces, gathering, spawns and retreats in game.\r\n"+
            "To undo, close the game. Stop on any unexpected hash. Restore only the backed-up files and remove\r\n"+
            "only matching files previously absent. Do not remove other overlays. No emulator or hardware run.\r\n");
        return new {region=game.Region,archive=Path.GetFileName(root)+".zip",sha256=Bin.Hash(File.ReadAllBytes(root+".zip")),flight=companion.Link,
            manifest=Path.GetFileName(root)+"/manifest.json",manifestSha256=Bin.Hash(File.ReadAllBytes(manifest))};
    }
    // Cache only complete stage groups during one export. All variants must
    // use the exact same settings for the included rooms. Shared actor files
    // are rebuilt for each selection, including the requested companions.
    internal sealed class AreaSession {
        readonly List<AreaBuild> builds=new List<AreaBuild>();
        readonly Source active;
        readonly SourceLibrary sources;
        readonly IProgress<string> progress;
        readonly string parent;
        readonly bool all;
        internal AreaSession(Source input,SourceLibrary library,AreaPlan settings,string directory,bool regions,IProgress<string> log=null){
            active=input;all=regions;progress=log;
            parent=Path.GetFullPath(directory);
            var plan=settings.Copy();
            AreaPaths(active,plan);
            sources=library.Copy();sources.Remember(active);sources.Protect(parent);
            foreach(var p in all?Profile.All:new[]{active.Game}){
                if(progress!=null)progress.Report("Checking "+p.Label+" v"+p.Version);
                var s=sources.Known(p)==null?sources.Resolve(p):sources.Known(p).Reload();
                Bin.Check(s.Game==p && s.Verified,"Confirm the original "+p.Label+" v"+p.Version+" update");
                Guard(s,parent);sources.Remember(s);
                var build=new AreaBuild{Input=s,Book=new MonsterBook(s)};
                foreach(var rows in plan.Rooms.Where(c=>c.Include).GroupBy(c=>c.Code/100)){
                    var group=BuildGroup(s,build.Book,rows.Key,rows.ToArray(),progress);
                    if(builds.Count>0)Bin.Check(group.Identities.SequenceEqual(builds[0].Stages[rows.Key].Identities),
                        "Regional geometry mismatch in "+AreaCatalog.Stage(rows.Key));
                    build.Stages.Add(rows.Key,group);
                }
                builds.Add(build);
            }
        }
        internal string Export(AreaPlan settings,bool luma,bool grouped=false){
            var plan=settings.Copy();
            Bin.Check(plan.Selected().Length>0,"Select a room to export");
            string target=luma?"Luma3DS":"Azahar";
            string name=target+"-"+plan.BaseName()+(all?"":"-"+active.Game.Region);
            string folder=grouped?Path.Combine(parent,plan.SetName()):parent;
            if(!grouped)name=plan.SetName()+"-"+name;
            string final=UnusedPath(active,folder,name);
            sources.Protect(final);
            foreach(var b in builds)Guard(b.Input,final);
            string temp=NewFolder(active,folder,".checking-"+Guid.NewGuid().ToString("N"));
            var packs=new List<object>();string[] geometry=null;
            foreach(var build in builds){
                if(progress!=null)progress.Report("Rebuilding placements for "+build.Input.Game.Region);
                var pack=Assemble(build,plan,progress);
                if(progress!=null)progress.Report("Reopening the "+build.Input.Game.Region+" archives and ZIP");
                packs.Add(WriteAreaPack(pack,temp,luma,plan));geometry=pack.Identities;
            }
            plan.Save(active,Path.Combine(temp,"Terrain.mhset"));
            File.WriteAllText(Path.Combine(temp,"set.json"),Bin.Json(new{format=1,revision=AreaPlan.Version,editor=FlightExport.Revision,target=target,
                plan=plan.Digest(),selected=plan.Selected(),actorBase=plan.BaseName(),regions=packs,geometry=geometry}));
            Directory.Move(temp,final);
            return final;
        }
    }
}
}
