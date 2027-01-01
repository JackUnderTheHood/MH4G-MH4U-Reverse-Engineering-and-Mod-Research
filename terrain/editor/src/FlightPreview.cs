using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;

namespace Terrain {
// Cache only original records during interactive preview. A new export
// reopens the sources and recomputes both placements and heights.
sealed class FlightPreview {
    readonly Dictionary<int,MonsterRecord[]> stages=new Dictionary<int,MonsterRecord[]>();
    MonsterBook book;
    internal MonsterPoint[] QuestRocks {get;private set;}
    internal const string Missing="Flight preview needs the original update and actor files.";
    internal string Inspect(Source s,int code,Scene scene,Dictionary<string,Collision> layers,
        Func<MonsterRecord,MonsterPoint> place){
        QuestRocks=new MonsterPoint[0];
        if(!s.Verified)return Missing;
        try{
            if(book==null)book=new MonsterBook(s);
            int stage=code/100;
            MonsterRecord[] records;
            if(!stages.TryGetValue(stage,out records)){
                records=Enumerable.Range(0,3).SelectMany(i=>MonsterTables.Read(book.Contents[i],i,stage)).ToArray();
                stages.Add(stage,records);
            }
            var actors=records.Where(r=>r.Area==code%100).Select(place).ToArray();
            QuestRocks=actors.Where(p=>p.Record.QuestRock).ToArray();
            if(s.Flights==null)return Missing;
            return FlightRoom.Measure(s,code,scene,layers,actors).Caption;
        }catch(IOException){return Missing;}
        catch(InvalidDataException){return Missing;}
    }
}
}
