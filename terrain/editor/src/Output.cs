using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace Terrain {
static partial class Output {
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern SafeFileHandle CreateFile(string path,uint access,uint share,IntPtr security,uint mode,uint flags,IntPtr template);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern uint GetFinalPathNameByHandle(SafeFileHandle file,StringBuilder text,uint length,uint flags);
    static string ResolvePath(string path) {
        path=Path.GetFullPath(path);
        var pending=new Stack<string>();
        while(!Directory.Exists(path) && !File.Exists(path)) {
            pending.Push(Path.GetFileName(path));path=Path.GetDirectoryName(path);
            Bin.Check(!string.IsNullOrEmpty(path),"Output volume unavailable");
        }
        using(var h=CreateFile(path,0,7,IntPtr.Zero,3,0x02000000,IntPtr.Zero)) {
            var value=new StringBuilder(32768);
            uint n=GetFinalPathNameByHandle(h,value,(uint)value.Capacity,0);
            Bin.Check(n>0 && n<value.Capacity,"Cannot verify destination path");
            path=value.ToString();
        }
        while(pending.Count>0)path=Path.Combine(path,pending.Pop());
        return path;
    }
    static IEnumerable<string> ReferenceFolders() {
        // Account for the development host, dist and versioned dist subfolders.
        var directory=new DirectoryInfo(AppDomain.CurrentDomain.BaseDirectory);
        for(int i=0;i<=3 && directory!=null && directory.Parent!=null;i++,directory=directory.Parent)
            yield return Path.Combine(directory.FullName,"reference");
    }
    public static void Guard(Source source,string file) {
        string path=ResolvePath(file);
        string lower=path.ToLowerInvariant()+"\\";
        foreach(var prefix in new[]{source.Root,source.UpdateRoot,source.UpdateFolder,Source.Dump,Source.Titles,Environment.GetEnvironmentVariable("MH4T_AZAHAR_MODS"),Environment.GetEnvironmentVariable("MH4T_JPN_SOURCE"),Environment.GetEnvironmentVariable("MH4T_USA_SOURCE"),Environment.GetEnvironmentVariable("MH4T_EUR_SOURCE")}.Concat(ReferenceFolders())) {
            if(!Directory.Exists(prefix))continue;
            string root=ResolvePath(prefix).TrimEnd('\\')+"\\";
            Bin.Check(!lower.StartsWith(root,StringComparison.OrdinalIgnoreCase),"Choose a staging folder outside the game and reference directories.");
        }
        foreach(string forbidden in new[]{@"\load\mods\",@"\luma\titles\",@"\nintendo 3ds\",@"\romfs\",@"\sdmc\",@"\extdata\"})
            Bin.Check(!lower.Contains(forbidden),"Live deployment paths are read only. Choose a separate staging directory.");
    }
    public static string NewFolder(Source s,string parent,string label) {
        string path=UnusedPath(s,parent,label);
        Directory.CreateDirectory(path);return path;
    }
    static string UnusedPath(Source s,string parent,string label) {
        string path=Path.Combine(parent,label);
        for(int j=2;Directory.Exists(path)||File.Exists(path)||File.Exists(path+".zip");j++)path=Path.Combine(parent,label+"-"+j);
        Guard(s,path);return path;
    }
    static string[] OverlayPaths(Scene w,string[] areas,bool enemy=false,bool actors=false) {
        if(areas==null)return new[]{w.Area.Shared,w.Area.Visual}.Where(r=>r!=null).Select(r=>r.Key).Distinct().ToArray();
        var prefix=w.Source.Game.Region=="JPN"?"data/":"loc/data/";
        Bin.Check(areas.Length>0 && areas.Distinct().Count()==areas.Length && areas.All(id=>AreaRules.Get(id)!=null),"Invalid area selection");
        return new[]{"m01"}.Concat(areas).Select(id=>prefix+id+".arc").Concat(enemy || actors?new[]{"data/em_data.arc"}:new string[0])
            .Concat(actors?new[]{prefix+"quest00.arc",prefix+"quest01.arc"}:new string[0]).ToArray();
    }
    public static string Conflict(Scene w,string romfs,string[] areas=null,bool enemy=false,bool actors=false) {
        var hits=new List<string>();
        foreach(string key in OverlayPaths(w,areas,enemy,actors)) {
            string file=Path.Combine(romfs,key);
            if(File.Exists(file))hits.Add(key+"  "+Bin.Hash(Bin.Read(file,0,new FileInfo(file).Length)));
        }
        return hits.Count==0?"No target ARC conflicts in the checked folder.":string.Join("\n",hits);
    }
    public static string Backup(Scene w,string romfs,string parent,string[] areas=null,bool enemy=false,bool actors=false) {
        Bin.Check((w.Writable || areas!=null) && Directory.Exists(romfs),"Select the existing overlay's RomFS folder.");
        string label=areas==null?w.Area.Id:"Steppe";
        return BackupFiles(w.Source,label,OverlayPaths(w,areas,enemy,actors),romfs,parent);
    }
    static string BackupFiles(Source source,string label,string[] paths,string romfs,string parent) {
        string overlay=ResolvePath(romfs).TrimEnd('\\')+"\\";
        Bin.Check(!(ResolvePath(parent).TrimEnd('\\')+"\\").StartsWith(overlay,StringComparison.OrdinalIgnoreCase),
            "Choose a backup folder outside the overlay being read.");
        string output=NewFolder(source,parent,source.Game.Region+"-"+label+"-overlay-backup");
        var rows=new List<object>();
        foreach(string key in paths) {
            string src=Path.Combine(romfs,key);
            if(!File.Exists(src)) {
                rows.Add(new {path=key,existed=false});
                continue;
            }
            string dest=Path.Combine(output,"previous",key);
            Directory.CreateDirectory(Path.GetDirectoryName(dest));
            File.Copy(src,dest,false);
            string hash=Bin.Hash(Bin.Read(src,0,new FileInfo(src).Length));
            Bin.Check(hash==Bin.Hash(File.ReadAllBytes(dest)),"Overlay changed during backup");
            rows.Add(new {path=key,existed=true,sha256=hash});
        }
        File.WriteAllText(Path.Combine(output,"backup.json"),Bin.Json(new {title=source.Game.Title,folder=romfs,files=rows}));
        File.WriteAllText(Path.Combine(output,"RESTORE.txt"),
            "Close the game. Confirm the profile, paths and patch hashes against manifest.json.\r\n"+
            "Remove only matching test ARC files. For each existed=true path in backup.json, restore the file from previous/ under the selected overlay root.\r\n"+
            "Leave existed=false paths absent. If a current hash has changed, stop and inspect the conflict. Leave all other overlays intact.");
        return output;
    }
    public static string Patch(Scene w,string parent,bool luma) {
        var project=Project.From(w);
        Bin.Check(w.Source.Verified,"Update unconfirmed for "+w.Source.Game.Region);
        var copy=project.Open(w.Source.Reload());
        return Stage(Prepare(copy,project,w),parent,luma);
    }
    sealed class Plan {
        public Scene World;
        public Project Project;
        public CheckResult Checks;
        public byte[][] Archives;
        public Dictionary<Entry,byte[]>[] Changes;
    }
    static Plan Prepare(Scene w,Project project,Scene author,bool combine=false) {
        Bin.Check(w.Ground.Points.SequenceEqual(author.Ground.Points) && w.Shell.Points.SequenceEqual(author.Shell.Points)
            && w.Surface.Points.SequenceEqual(author.Surface.Points) && w.Mask.SequenceEqual(author.Mask) &&
            w.Surface.Lighting.Digest()==author.Surface.Lighting.Digest(),
            "Rebuilt terrain differs from the active project");
        var checks=CheckResult.Run(w);
        Bin.Check(checks.Ok,checks.Message);
        byte[] ground=w.Ground.Encode(),shell=w.Shell.Encode(),model=w.Surface.Encode();
        var sharedChanges=new Dictionary<Entry,byte[]>{{w.Ground.Member,ground}};
        if(w.Shell.Changes>0)sharedChanges.Add(w.Shell.Member,shell);
        var visualChanges=new Dictionary<Entry,byte[]>{{w.Surface.Member,model}};
        var changed=new[]{sharedChanges,visualChanges};
        var originals=new[]{w.Shared,w.Visual};
        var inputs=new[]{w.Area.Shared,w.Area.Visual};
        var bytes=new[]{combine?null:w.Shared.Write(sharedChanges),w.Visual.Write(visualChanges)};
        for(int i=0;i<2;i++)
            Bin.Check(Bin.Hash(inputs[i].Read())==originals[i].Sha,"Input changed since opening. Reload the source.");
        return new Plan{World=w,Project=project,Checks=checks,Archives=bytes,Changes=changed};
    }
    sealed class Payload {
        public Resource Input;
        public Arc Original;
        public byte[] Bytes;
        public Dictionary<Entry,byte[]> Changed;
        public bool Combat;
        public Model Model;
        public Dictionary<string,Model> FieldModels;
    }
    static List<object> WriteFiles(string root,string tree,Payload[] payload) {
        var files=new List<object>();
        foreach(var item in payload) {
            string relative=tree+item.Input.Key,file=Path.Combine(root,relative);
            Directory.CreateDirectory(Path.GetDirectoryName(file));
            using(var fs=new FileStream(file,FileMode.CreateNew))fs.Write(item.Bytes,0,item.Bytes.Length);
            var reread=new Arc(File.ReadAllBytes(file));
            Bin.Check(reread.Sha==Bin.Hash(item.Bytes),"Staging read-back mismatch");
            var diff=new List<object>();
            foreach(var pair in item.Changed) {
                var e=reread.Entries.Single(x=>x.Id==pair.Key.Id);
                byte[] raw=reread.Raw(e);
                Bin.Check(pair.Value.SequenceEqual(raw),"Staged member mismatch");
                if(e.Type==Entry.SBC){var c=new Collision(raw,e){SteppeLayout=item.Combat};c.CheckIndex();c.CheckEdges(null);}
                if(e.Type==Entry.MOD) {
                    Model expected=item.FieldModels==null?item.Model:item.FieldModels[e.Id];
                    var model=new Model(raw,e);
                    Bin.Check(model.Original.SequenceEqual(expected.Points) && model.Faces.SequenceEqual(expected.Faces),"Staged MOD mismatch");
                }
                diff.Add(new {member=e.Id,original=Bin.Hash(item.Original.Raw(pair.Key)),edited=Bin.Hash(raw),length=raw.Length});
            }
            files.Add(new {path=relative,sourceLayer=item.Input.Layer,sourceSha256=item.Original.Sha,patchSha256=reread.Sha,
                changed=diff,unchangedCompressedMembers=reread.Entries.Count-diff.Count});
        }
        return files;
    }
    static void WriteZip(string root,string tree,Payload[] payload) {
        string archive=root+".zip";
        using(var zip=ZipFile.Open(archive,ZipArchiveMode.Create))
            foreach(var item in payload)zip.CreateEntryFromFile(Path.Combine(root,tree+item.Input.Key),tree+item.Input.Key,CompressionLevel.NoCompression);
        using(var zip=ZipFile.OpenRead(archive)) {
            Bin.Check(zip.Entries.Count==payload.Length,"Unexpected ZIP contents");
            foreach(var item in payload) {
                var e=zip.GetEntry(tree+item.Input.Key);
                Bin.Check(e!=null && e.Length==item.Bytes.Length,"Unexpected ZIP entry");
                using(var reader=new BinaryReader(e.Open()))
                    Bin.Check(reader.ReadBytes(item.Bytes.Length).SequenceEqual(item.Bytes),"ZIP read-back mismatch");
            }
        }
    }
    static string Stage(Plan plan,string parent,bool luma) {
        var w=plan.World;
        var profile=w.Source.Game;
        var bytes=plan.Archives;
        var changed=plan.Changes;
        var originals=new[]{w.Shared,w.Visual};
        var inputs=new[]{w.Area.Shared,w.Area.Visual};
        string label=profile.Region+"-"+w.Area.Id+"-"+(luma?"Luma3DS":"Azahar");
        string root=NewFolder(w.Source,parent,label);
        string tree=(luma?"luma/titles/":"load/mods/")+profile.Title+"/romfs/";
        var payload=Enumerable.Range(0,2).Select(i=>new Payload{Input=inputs[i],Original=originals[i],
            Bytes=bytes[i],Changed=changed[i],Combat=!w.Rules.Reference,Model=w.Surface}).ToArray();
        var files=WriteFiles(root,tree,payload);
        var g=w.Ground;
        var metrics=Enumerable.Range(0,g.Points.Length).Where(i=>g.Points[i].Y!=g.Original[i].Y || i==w.Site || i==0)
            .Select(i=>new {vertex=i,x=g.Points[i].X,z=g.Points[i].Z,oldY=g.Original[i].Y,newY=g.Points[i].Y}).ToArray();
        string defaultRomfs=Source.OverlayRoot(profile);
        string conflict=!luma && Directory.Exists(defaultRomfs)?Conflict(w,defaultRomfs):"Installation not inspected. Check both target files manually.";
        var manifest=new {format=2,status="Offline candidate. No game or hardware verification.",game=profile.Label,
            titleId=profile.Title,update=profile.Version,updateCodeSha256=w.Source.UpdateHash,updateEvidence=w.Source.Evidence,
            originTitle=plan.Project.Title,geometrySha256=plan.Project.GeometrySha,editSha256=plan.Project.EditSha,
            target=luma?"Luma3DS":"Azahar",area=w.Area.Id,files=files,checks=plan.Checks,groundMeasurements=metrics,
            lighting=w.Surface.Lighting.Report(),
            overlayCheck=conflict,unchanged=new[]{"w00","w00-shell","cam","SIS","MRL","TEX","scene placements","transitions"}};
        File.WriteAllText(Path.Combine(root,"manifest.json"),Bin.Json(manifest));
        File.WriteAllText(Path.Combine(root,"edit.terrain"),Bin.Json(plan.Project));
        string guide="LOCAL OFFLINE TEST ONLY\r\n"+profile.Label+" v"+profile.Version+" / "+profile.Title+
            "\r\nKeep a backup. Close the game. Check both relative paths below before copying.\r\n"+
            string.Join("\r\n",inputs.Select(r=>tree+r.Key))+
            "\r\n\r\nThis is a single-area pair. Every Steppe area shares m01.arc. Never stack it with another Steppe overlay."+
            "\r\n\r\n"+conflict+"\r\n\r\nDo not overwrite an existing ARC. Back up any conflicting files outside the active tree and isolate the test first."+
            "\r\nCopy only the two ARC files from this folder to the same relative paths under "+
            (luma?"the SD card root with game patching enabled.":"the active Azahar user directory with the mod enabled.")+
            "\r\nDo not copy the manifest, this guide or the project into RomFS. Preserve other mods and translation files."+
            "\r\nRestart for each trial. Compare unmodified, edited and restored conditions in the same quest."+
            "\r\nRollback with the game closed. Remove only these two files if their SHA-256 values still match manifest.json."+
            " Restore any pre-existing files from the backup. If hashes differ, stop and inspect the conflict.\r\n";
        File.WriteAllText(Path.Combine(root,"INSTALL.txt"),guide);
        WriteZip(root,tree,payload);
        return root;
    }
}
}
