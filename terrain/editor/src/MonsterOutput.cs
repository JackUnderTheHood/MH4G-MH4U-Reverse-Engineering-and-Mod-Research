using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed class MonsterBook {
    public readonly Resource[] Sources=new Resource[3];
    public readonly Arc[] Contents=new Arc[3];
    public readonly List<MonsterRecord> Records=new List<MonsterRecord>();
    public MonsterBook(Source s){
        for(int n=0;n<3;n++){
            Contents[n]=MonsterTables.Open(s,n,out Sources[n]);
            Records.AddRange(MonsterTables.Read(Contents[n],n));
        }
    }
    public MonsterPoint[] Resolve(FieldLayout plan,bool rest){
        return new MonsterSupport(plan).Solve(Records,rest);
    }
}
static partial class Output {
    internal const string MonsterNote=
        "Includes em_data.arc and quest00.arc / quest01.arc from this version. Check all three for conflicts.\r\n"+
        "Terrace placements cover stock Steppe quests and the selected EMD tables. Custom and downloaded quests,\r\n"+
        "event scripts and actual movement still need separate checks. Confirm spawns, invaders, visits and retreats in game.\r\n";
    internal const string NoMonsters=
        "WARNING    Monster heights are not synchronized. Actors may start below or above the new ground.\r\n";
    static object AddPlacements(List<Payload> payload,MonsterBook book,List<MonsterPoint> records){
        // An ARC is indivisible in an overlay. Combine wall, route and
        // spawn edits before writing a single copy of each original.
        foreach(int i in new[]{2,0,1}){
            var arc=book.Contents[i];
            var changes=new Dictionary<Entry,byte[]>();
            foreach(var group in records.Where(p=>p.Changed && p.Record.Archive==i).GroupBy(p=>p.Record.File)){
                var data=arc.Raw(group.Key);
                foreach(var point in group){
                    var r=point.Record;
                    int offset=r.Offset;
                    Bin.Check(V.Read(data,offset).Equals(r.Point),"Stale actor coordinate");
                    if(point.Method=="Wall translation"){
                        Bin.Check(r.Wall && (r.Point+RestShift).Equals(point.Result),"Unknown wall change");
                        Bin.Set(data,offset+8,point.Result.Z);
                    }
                    Bin.Set(data,offset+4,point.Result.Y);
                    Bin.Check(V.Read(data,offset).Equals(point.Result),"Placement read-back mismatch");
                }
                changes.Add(group.Key,data);
            }
            Bin.Check(changes.Count!=0,"No monster placement changes in "+book.Sources[i].Key);
            payload.Add(new Payload{Input=book.Sources[i],Original=arc,Changed=changes,Bytes=arc.Write(changes)});
        }
        return new {format=1,archives=book.Sources.Select(r=>r.Key).ToArray(),selected=records.Count,
            adjusted=records.Count(p=>p.Changed),
            records=records.OrderBy(p=>p.Record.Area).ThenBy(p=>p.Record.Archive).Select(p=>p.Audit()).ToArray()};
    }
}
}
