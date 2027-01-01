using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
static partial class Output {
    internal static Dictionary<Entry,byte[]> AreaChanges(Arc arc,int index,List<MonsterPoint> actors,out int isolated){
        var changes=new Dictionary<Entry,byte[]>();
        isolated=0;
        foreach(var group in actors.Where(p=>p.Changed && p.Record.Archive==index).GroupBy(p=>p.Record.File)){
            byte[] data=arc.Raw(group.Key);
            if(index==2){
                int count;
                data=AreaTargets.Encode(data,group,out count);
                isolated+=count;
            }else foreach(var pt in group){
                int at=pt.Record.Offset;
                Bin.Check(!pt.Record.Target && V.Read(data,at).Equals(pt.Record.Point),"Overlapping spawn edits");
                if(pt.Record.QuestRock)Bin.Check(pt.Result.X==pt.Record.Point.X &&
                    (pt.Record.Stage==5 || pt.Result.Z==pt.Record.Point.Z) &&
                    Math.Abs((pt.Result.Y-pt.NewY)-(pt.Record.Point.Y-pt.OldY))<.01f,
                    "Quest rock lost its original ground offset");
                if(pt.Record.Stage==5)AreaFit.WriteMountDepth(data,at,pt);
                if(pt.Method=="Follow shelf"){
                    Bin.Check((pt.Record.Stage==17 || pt.Record.Stage==18) && pt.Record.Area==10 &&
                        pt.Result.Y==pt.Record.Point.Y && Math.Abs(pt.Result.X-pt.Record.Point.X)<1650,"Unexpected spawn shift");
                    Bin.Set(data,at,pt.Result.X);
                }
                Bin.Set(data,at+4,pt.Result.Y);
                Bin.Check(V.Read(data,at).Equals(pt.Result),"Unexpected spawn edit");
            }
            changes.Add(group.Key,data);
        }
        return changes;
    }
}
}
