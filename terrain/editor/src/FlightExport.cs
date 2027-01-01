using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// The regular terrain ZIP stays RomFS-only. A separate file is opt-in at
// installation time and contains only checked height words, never a code image.
sealed class FlightExport {
    internal string Instructions="";
    internal object Link;
    internal const string Revision="0.12.4";
    internal static string CheckOverlay(Profile profile,string romfs){
        var dir=new DirectoryInfo(romfs);
        Bin.Check(dir.Exists && dir.Name.Equals("romfs",StringComparison.OrdinalIgnoreCase) &&
            dir.Parent!=null && dir.Parent.Name.Equals(profile.Title,StringComparison.OrdinalIgnoreCase),
            "Select the matching title's RomFS overlay");
        var title=dir.Parent.FullName;
        foreach(var k in new[]{"exefs/code.ips","code.ips","exefs/code.bin","code.bin","exefs/.code","exefs/code.bps","code.bps"}){
            var path=Path.Combine(title,k);
            if(File.Exists(path) || Directory.Exists(path))return "Existing "+k+". Keep the map ZIP separate. Do not install the flight ZIP over it.";
        }
        return "No standard code patch detected here. The flight ZIP is optional.";
    }
    internal static string Notice(string folder){
        var dir=Path.Combine(folder,"Flight");
        if(!Directory.Exists(dir))return "";
        return Directory.GetFiles(dir,"*.zip").Length>0?
            "\n\nFlight heights are in the separate Flight folder. Use only the matching optional ZIP. Never overwrite an existing code.ips.":
            "\n\nFlight heights retained. No code.ips needed. See the Flight folder for details.";
    }
    internal static byte[] Encode(Source s,IEnumerable<FlightRoom> selected){
        Bin.Check(s.Verified && s.Flights!=null && s.Flights.Fingerprint==s.UpdateHash,"Missing original flight table");
        var changes=selected.Where(r=>r.Changed).OrderBy(r=>r.Word.Offset).ToArray();
        Bin.Check(changes.Length>0,"No flight changes");
        using(var m=new MemoryStream())
        using(var w=new BinaryWriter(m)){
            w.Write(Encoding.ASCII.GetBytes("PATCH"));
            int last=-4;
            foreach(var r in changes){
                var original=s.Flights.At(r.Code);
                int at=original.Offset;
                Bin.Check(r.Image==s.UpdateHash && original.Height==r.Word.Height && r.Word.Offset==at &&
                    at>=last+4 && at%4==0 && at+4<=s.Flights.Length && at<=0xfffffc && at!=0x454f46 &&
                    r.Code!=1506 && r.Height>=r.LowerBound && r.Height>0 &&
                    Math.Abs(r.Height-original.Height)<=FlightRoom.MaxChange &&
                    Math.Abs(r.Height-original.Height)>=FlightRoom.MinChange,"Invalid or overlapping flight height");
                w.Write((byte)(at>>16));w.Write((byte)(at>>8));w.Write((byte)at);
                w.Write((byte)0);w.Write((byte)4);w.Write((float)r.Height);
                last=at;
            }
            w.Write(Encoding.ASCII.GetBytes("EOF"));w.Flush();
            return m.ToArray();
        }
    }
    static void Verify(byte[] data,FlightRoom[] changes){
        Bin.Check(data.Length==8+9*changes.Length && Encoding.ASCII.GetString(data,0,5)=="PATCH" &&
            Encoding.ASCII.GetString(data,data.Length-3,3)=="EOF","Bad IPS layout");
        var expected=changes.ToDictionary(r=>r.Word.Offset,r=>r.Height);
        for(int p=5;p<data.Length-3;p+=9){
            int at=data[p]*65536+data[p+1]*256+data[p+2];
            int y;
            Bin.Check(data[p+3]==0 && data[p+4]==4 && expected.TryGetValue(at,out y) && Bin.F(data,p+5)==y,
                "Unexpected flight IPS record");
            expected.Remove(at);
        }
        Bin.Check(expected.Count==0,"Missing flight record");
    }
    internal static string Entry(Profile game,bool luma){
        return luma?"luma/titles/"+game.Title+"/code.ips":"load/mods/"+game.Title+"/exefs/code.ips";
    }
    static string Pack(string path,string entry,byte[] patch,FlightRoom[] changes){
        using(var zip=ZipFile.Open(path,ZipArchiveMode.Create)){
            var file=zip.CreateEntry(entry,CompressionLevel.NoCompression);
            file.LastWriteTime=new DateTimeOffset(2000,1,1,0,0,0,TimeSpan.Zero);
            using(var output=file.Open())output.Write(patch,0,patch.Length);
        }
        using(var zip=ZipFile.OpenRead(path)){
            var file=zip.Entries.Single();
            Bin.Check(file.FullName==entry && file.Length==patch.Length,"Flight archive path or length");
            using(var read=new BinaryReader(file.Open())){
                byte[] data=read.ReadBytes(patch.Length);
                Bin.Check(patch.SequenceEqual(data),"Flight archive read-back");
                Verify(data,changes);
            }
        }
        return Bin.Hash(File.ReadAllBytes(path));
    }
    internal static FlightExport Write(Source s,string root,bool luma,IEnumerable<FlightRoom> input){
        var receipt=new FlightExport();
        var rows=(input??Enumerable.Empty<FlightRoom>()).OrderBy(r=>r.Code).ToArray();
        if(rows.Length==0)return receipt;
        Bin.Check(rows.Select(r=>r.Code).Distinct().Count()==rows.Length && rows.All(r=>r.Image==s.Game.Code),
            "Duplicate rooms or inconsistent flight profile");
        var changes=rows.Where(r=>r.Changed).ToArray();
        var game=s.Game;
        var target=luma?"Luma3DS":"Azahar";
        string dir=Path.Combine(Path.GetDirectoryName(root),"Flight");
        Directory.CreateDirectory(dir);
        string entry=Entry(game,luma),report=game.Region+"-flight.json";
        string scope=Path.GetFileName(root).Substring(game.Region.Length+1);
        if(scope.StartsWith("Areas-",StringComparison.Ordinal))scope=scope.Substring(6);
        string file=game.Region+"-Flight-"+scope+".zip";
        string zipHash=null,ipsHash=null;
        if(changes.Length>0){
            var patch=Encode(s,rows);
            ipsHash=Bin.Hash(patch);
            zipHash=Pack(Path.Combine(dir,file),entry,patch,changes);
        }
        string terrain=Path.GetFileName(root)+".zip";
        string plan=Bin.Hash(File.ReadAllBytes(root+".zip"));
        var info=new{format="MH4T/flight/1",editor=Revision,region=game.Region,titleId=game.Title,update=game.Version,
            target=target,codeSha256=s.UpdateHash,terrain=terrain,terrainSha256=plan,changes=changes.Length,
            archive=zipHash==null?null:file,archiveSha256=zipHash,entry=zipHash==null?null:entry,ipsSha256=ipsHash,
            maxAdjustment=FlightRoom.MaxChange,reserve=FlightRoom.Reserve,tolerance=FlightRoom.Trigger,minWrite=FlightRoom.MinChange,
            evidence="Calculated from paired geometry. Shared transfer table. No in-game validation.",
            rooms=rows.Select(r=>r.Report()).ToArray()};
        var json=Path.Combine(dir,report);
        Bin.Check(!File.Exists(json),"Existing flight record");
        File.WriteAllText(json,Bin.Json(info));
        receipt.Link=new{report="Flight/"+report,sha256=Bin.Hash(File.ReadAllBytes(json)),
            archive=zipHash==null?null:"Flight/"+file,archiveSha256=zipHash,count=changes.Length};
        receipt.Instructions=changes.Length==0?"Shared flight heights retained. See Flight/"+report+".\r\n":
            "Optional flight heights in the adjacent Flight folder. Read "+game.Region+"-flight.txt first.\r\n"+
            "The map ZIP works alone. Never overwrite an existing code.ips.\r\n";
        var summary=new StringBuilder();
        summary.AppendLine(game.Label+" v"+game.Version+"    /    "+target+"    /    Shared flight heights");
        summary.AppendLine("Pair only with "+terrain).AppendLine("Terrain ZIP SHA-256    "+plan);
        summary.AppendLine("Original update SHA-256    "+s.UpdateHash);
        summary.AppendLine("Offline calculation. Validate in game. One height affects multiple monsters and both travel directions.");
        if(changes.Length>0){
            summary.AppendLine().AppendLine("Optional    "+file).AppendLine("Entry    "+entry)
                .AppendLine("IPS SHA-256    "+ipsHash).AppendLine("Flight ZIP SHA-256    "+zipHash)
                .AppendLine("Use only with the exact version and accompanying terrain, including its named map prerequisites.")
                .AppendLine("Close the game. Back up existing mods. If code.ips or a conflicting code replacement exists, stop.")
                .AppendLine("Do not overwrite, append, stack or combine these ZIPs from different terrain sets.")
                .AppendLine(luma?"With game patching enabled, extract the optional ZIP at the SD root.":"Extract the optional ZIP at the active Azahar user root.")
                .AppendLine("Start a fresh session. Check takeoff, arrival, normal exits, landing and return to the nest.")
                .AppendLine("To roll back, close the game and remove only the added code.ips after verifying its hash.")
                .AppendLine("A terrain change or removal also requires updating or removing its flight companion.");
        }else summary.AppendLine("All shared heights are unchanged. No patch is required for this selection.");
        summary.AppendLine().AppendLine("Room       Retail    Planned    Rule");
        foreach(var r in rows)summary.AppendFormat("{0,-10}{1,7}    {2,7}    {3}\r\n",r.Map,r.Word.Height,r.Height,r.Policy);
        File.WriteAllText(Path.Combine(dir,game.Region+"-flight.txt"),summary.ToString());
        return receipt;
    }
}
}
