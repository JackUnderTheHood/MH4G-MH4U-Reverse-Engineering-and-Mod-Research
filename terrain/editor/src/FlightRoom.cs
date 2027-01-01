using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// A high transfer shares a single Y across species, scripts, directions and
// different entrances. Use one vote per paired footprint, not one per quest.
sealed class FlightRoom {
    internal const int MaxChange=2000,Reserve=1000,Trigger=100,MinChange=16;
    // A direct route with a compatible 05 pair but no EMD default uses
    // local XZ (0,0). The offline native roster check verifies this set.
    static readonly int[] OriginRooms={201,204,206,1702,1703,1704,1705,1710,1802,1803,1804,1805,1807,1810};
    internal readonly int Code;
    internal readonly FlightTable.Word Word;
    internal readonly string Image;
    internal readonly string Map;
    internal int Height,Proposed,LowerBound;
    internal float PhysicalMax,ActorMax;
    internal double Median,MedianFloor;
    internal string Policy;
    internal bool Changed {get{return Height!=Word.Height;}}
    // Only the observed Steppe 07 <-> 08 em025 route uses this preview.
    // The ground under the actual actor can differ from the last EMD point.
    internal float? LaunchGround;
    internal int LaunchSlot;
    internal float? SeltasHover {
        get{return LaunchGround.HasValue?(float?)Math.Max(Height-1000f,LaunchGround.Value+2000f):null;}
    }
    internal string Caption {
        get{return "Flight Y    "+Word.Height+(Changed?"   →   "+Height:"    ·    retained")+"\n"+Policy+
            (SeltasHover.HasValue?"\nSeltas hover estimate    "+SeltasHover.Value.ToString("0"):"");}
    }
    internal string TransferTip {
        get{
            string tip="Shared transfer height in the separate optional Flight ZIP.";
            if(!SeltasHover.HasValue)return tip;
            return tip+"\nSteppe "+(Code==107?"07 → 08":"08 → 07")+"   ·   Seltas   ·   Mode 9"+
                "\nOutbound target Y    "+(Height+2000)+
                "\nHover Y at slot "+LaunchSlot+"    "+SeltasHover.Value.ToString("0.0")+
                "\nIncoming Y here    "+Height+"\nDescent here    local floor + 300"+
                "\nThe launch floor and queued action can change these estimates.";
        }
    }
    internal sealed class Sample {
        public float[] Before,After;
        public int[] Species;
        public bool Origin;
        public float? OldY,NewY;
        public bool Paired {get{return OldY.HasValue && NewY.HasValue;}}
        public double? Delta {get{return Paired?(double?)NewY.Value-OldY.Value:null;}}
    }
    internal readonly List<Sample> Samples=new List<Sample>();
    FlightRoom(Source source,int code){
        Bin.Check(source.Verified && source.Flights!=null && source.Flights.Fingerprint==source.Game.Code,
            "Confirm the original update before calculating flight heights");
        Code=code;Word=source.Flights.At(code);Image=source.Game.Code;
        Map=AreaCatalog.Name(code/100,code%100);
        Height=Proposed=Word.Height;
    }
    // Cast from above, on the original and final forward-facing G00 triangles.
    // A layer can be reindexed or extended. Never pair faces by their indices.
    static float? Top(Collision mesh,V[] points,V p){
        float best=float.NegativeInfinity;
        foreach(var t in mesh.Faces){
            V w;
            if(t.Project(points,p,out w))best=Math.Max(best,t.Y(points,w));
        }
        if(float.IsNegativeInfinity(best))return null;
        Bin.Check(Math.Abs(best)<100000,"Invalid flight reference");
        return best;
    }
    static double Middle(IEnumerable<double> values){
        double[] a=values.OrderBy(v=>v).ToArray();
        return (a[(a.Length-1)/2]+a[a.Length/2])/2;
    }
    internal static FlightRoom Measure(Source src,int code,Scene scene,Dictionary<string,Collision> final,
        IEnumerable<MonsterPoint> actors){
        var result=new FlightRoom(src,code);
        Bin.Check(scene.Area.Id==result.Map && scene.Source.Game==src.Game,"Flight room mismatch");
        string[] layers={"g00","w00","g00-shell","w00-shell"};
        Bin.Check(layers.All(k=>final.ContainsKey(k)),"Incomplete flight collision envelope");
        var stock=Collision.InspectField(scene.Shared.Raw(scene.Ground.Member),scene.Ground.Member);
        var active=final["g00"];
        var rows=actors.ToArray();
        Bin.Check(rows.All(p=>p.Record.Stage*100+p.Record.Area==code),"Unrelated actor in flight plan");
        result.PhysicalMax=layers.Max(k=>final[k].Points.Max(p=>p.Y));
        result.ActorMax=rows.Select(p=>p.Result.Y).DefaultIfEmpty(0).Max();
        Bin.Check(Math.Abs(result.PhysicalMax)<100000 && Math.Abs(result.ActorMax)<100000,"Invalid transfer envelope");
        result.LowerBound=(int)Math.Ceiling(Math.Max(result.PhysicalMax,result.ActorMax)+Reserve);
        var points=rows.Where(p=>p.Record.Target && p.Record.ArrivalDefault && !p.Record.Point.Equals(new V()));
        foreach(var group in points.GroupBy(p=>new{p.Record.Point.X,p.Record.Point.Z,nx=p.Result.X,nz=p.Result.Z})
            .OrderBy(g=>g.Key.X).ThenBy(g=>g.Key.Z).ThenBy(g=>g.Key.nx).ThenBy(g=>g.Key.nz)){
            var first=group.First();var old=first.Record.Point;var next=first.Result;
            result.Samples.Add(new Sample{Before=new[]{old.X,old.Z},After=new[]{next.X,next.Z},
                Species=group.Select(a=>a.Record.Species).Distinct().OrderBy(n=>n).ToArray(),
                OldY=Top(stock,stock.Original,old),NewY=Top(active,active.Points,next)});
        }
        if(OriginRooms.Contains(code)){
            var p=new V();
            result.Samples.Add(new Sample{Before=new float[2],After=new float[2],Origin=true,Species=new int[0],
                OldY=Top(stock,stock.Original,p),NewY=Top(active,active.Points,p)});
        }
        if(code==107 || code==108){
            result.LaunchSlot=code==107?12:1;
            var launch=rows.SingleOrDefault(p=>p.Record.Target && p.Record.Species==25 &&
                p.Record.Index==result.LaunchSlot);
            if(launch!=null)result.LaunchGround=Top(active,active.Points,launch.Result);
        }
        result.Decide();
        return result;
    }
    void Decide(){
        var pairs=Samples.Where(x=>x.Paired).ToArray();
        if(Code==1506){Policy="Lighting only";return;}
        if(pairs.Length==0 || pairs.Length*2<Samples.Count){Policy="Insufficient paired supports";return;}
        var defaults=pairs.Where(x=>!x.Origin).ToArray();
        if(defaults.Length==0){Policy="No supported default";return;}
        Median=Middle(defaults.Select(x=>x.Delta.Value));
        MedianFloor=Middle(defaults.Select(x=>(double)x.NewY.Value));
        int change=(int)Math.Round(Median,MidpointRounding.AwayFromZero);
        bool prioritize=false;
        Policy="Median ground shift";
        // The rebuilt Steppe 07 plateau has a high native plane already.
        // Avoid adding the rise again. This is a bounded artistic choice for
        // that plateau, not a native movement threshold or a species override.
        if(Code==107 && Median>MaxChange && Math.Abs(MedianFloor-8000)<=250){
            change=Math.Min(0,(int)Math.Round(MedianFloor)+10000-Word.Height);
            Policy="Raised Steppe plateau";
        }
        // Follow the reported 07 -> 08 arrival when its ground delta agrees
        // with the room median. Other species still use this one room word.
        if(Code==108 && Median<=-Trigger){
            var arrival=defaults.FirstOrDefault(x=>x.Species.Contains(25));
            if(arrival!=null && Math.Abs(arrival.Delta.Value-Median)<Trigger){
                change=(int)Math.Round(arrival.Delta.Value,MidpointRounding.AwayFromZero);
                Policy="Seltas arrival support";
                prioritize=true;
            }
        }
        Proposed=Word.Height+change;
        if(Math.Abs(change)<Trigger){Policy="Within tolerance";return;}
        if(Samples.Any(x=>x.Origin && !x.Paired) || pairs.Any(x=>x.Delta.Value*Math.Sign(Median)<1)){
            Policy="Conflicting or stationary supports";return;
        }
        if(LowerBound>=Word.Height){Policy="High obstacle or actor";return;}
        // For same-sign ground shift d and room adjustment c, the old gap
        // error |d| shrinks if |c| < 2|d|. Leave one unit for rounding.
        // The reported 08 arrival can spend up to 100 units on other anchors.
        // The plateau intentionally reduces the existing air gap.
        int limit=MaxChange;
        if(Math.Sign(change)==Math.Sign(Median))
            limit=Math.Min(limit,(int)Math.Floor(2*pairs.Min(x=>Math.Abs(x.Delta.Value))+(prioritize?Trigger:-1)));
        int limited=Math.Max(-limit,Math.Min(limit,change));
        if(limited!=change)Policy+=" / capped";
        Height=Word.Height+limited;
        if(Height<LowerBound){Height=LowerBound;Policy+=" / clearance";}
        if(Math.Abs(Height-Word.Height)<MinChange){Height=Word.Height;Policy="Clearance limit";}
    }
    internal object Report(){
        return new{room=Map,offset=Word.Offset,stock=Word.Height,proposed=Proposed,adapted=Height,change=Height-Word.Height,
            policy=Policy,paired=Samples.Count(p=>p.Paired),medianDelta=Median,medianNewFloor=MedianFloor,
            maxCollisionY=PhysicalMax,maxActorY=ActorMax,minimumY=LowerBound,footprints=Samples,
            seltasEstimate=SeltasHover.HasValue?new{mode=9,source=Code%100,destination=Code==107?8:7,
                launchSlot=LaunchSlot,groundAtSlot=LaunchGround.Value,commandY=Height+2000,
                hoverY=SeltasHover.Value,inboundYHere=Height,descentFloorOffset=300}:null};
    }
}
}
