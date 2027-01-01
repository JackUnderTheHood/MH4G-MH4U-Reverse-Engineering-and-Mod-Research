using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    public const float LowEight=1030;
    public string Name {get{return OpenFord?"Open ford":Title(Plan.Number);}}
    public static string Title(int n){
        return n==4?"Stone crossing":n==6?"Pool approaches":n==7?"North shelf":n==9?"Nest and clearing":"Low meadow";
    }
    public float ArrivalSupport(Landing gate){
        var p=gate.Position;
        // Select the new sheet explicitly in a multilayer room.
        if(Single)p.Y=gate.Peer==5?Crest:LevelFloor.Y;
        else if(Plan.Number==4 && (LevelRoad || gate.Peer!=2))p.Y=BasinY;
        else if(Plan.Number==8 && gate.Peer!=7)p.Y=LowEight;
        else if(Plan.Number==6)p.Y=PoolY(p);
        return Support(Physical["g00"],p);
    }
    float GateHeight(Landing gate){
        var matching=gate.Arrival?gate:Plan.Gates.Single(g=>g.Arrival && g.Peer==gate.Peer);
        float floor=ArrivalSupport(matching);
        if(gate.Arrival)return floor;
        // Keep each exit at its native offset from the arrival's floor.
        return gate.Position.Y+floor-frames.Single(f=>f.Peer==gate.Peer).Old;
    }
    public float ItemSupport(V p,float target){
        if(Single){
            p.Y=p.Z< -4950?Crest:LevelFloor.Y;
            return Support(Physical["g00"],p);
        }
        var ground=Physical["g00"];
        if(Plan.Number==9)return target;
        if(Refined && Plan.Number==8 && p.X> -465 && p.X<775 && p.Z> -1 && p.Z<1062){
            p.Y=LowEight;
            return Support(ground,p);
        }
        if(Plan.Number==4){
            // A source attachment may have ridden either panel. Acquire the
            // permanent floor in the new crossing instead of following it.
            if(OpenFord && Span.WithinFord(p))target=BasinY;
            if(Refined){
                p.Y=target;
                target=Support(ground,p);
            }
            // A former underpass has become a shallow, traversable crown.
            // Use the upper support in the filled channel when present.
            foreach(var t in ground.Faces){
                V weights;
                if(t.Part==1 || !t.Project(ground.Original,p,out weights))continue;
                float y=t.Y(ground.Original,weights);
                if(y>target && y-target<85)target=y;
            }
        }
        p.Y=target;
        Bin.Check((!OpenFord || target> -5000) && Math.Abs(Support(ground,p)-target)<.01f,"Gathering support changed during write");
        return target;
    }
    byte[] TerraceInfo(byte[] d){
        int n=Plan.Number;
        Bin.Check(d.Length==(n==4?260:n==7?212:308) && Bin.I(d,0)==0x534953 && Bin.I(d,4)==6,
            "Unexpected SIS format");
        var info=(byte[])d.Clone();
        int at=24,section=0;
        var touched=new HashSet<int>();
        foreach(int stride in new[]{28,28,20,24}){
            int count=Bin.I(d,at);at+=4;
            Bin.Check(count==(section==0?1:section==3?(n==6?4:n==8?2:0):n==6 || n==7?3:4),"SIS count");
            for(int i=0;i<count;i++,at+=stride){
                if(section!=1 && section!=2)continue;
                int peer=d[at+17];
                var gate=Plan.Gates.Single(g=>g.Peer==peer && g.Arrival==(section==2));
                Bin.Check(d[at+16]==0 && gate.Position.Equals(V.Read(d,at+4)) && touched.Add(section*256+peer),"SIS pair");
                if(Moves(peer))Bin.Set(info,at+8,GateHeight(gate));
                else if(gate.Arrival)Bin.Check(Math.Abs(ArrivalSupport(gate)-Support(Plan.World.Ground,gate.Position))<.01f,"Protected landing");
            }
            section++;
        }
        Bin.Check(at==d.Length && touched.Count==Plan.Gates.Length,"Incomplete SIS pairing");
        V a=V.Read(d,8),q=a;
        float source=Support(Plan.World.Ground,a);
        Bin.Check(Math.Abs(a.Y-source)<60,"Unexpected header position");
        q.Y=Single?LevelFloor.Y:n==4?BasinY:n==6?PoolY(a):Meadow(a);
        Bin.Set(info,12,Support(Physical["g00"],q)+(a.Y-source));
        return info;
    }
    void StoreModel(Model m,byte[] d){
        var e=m.Member;
        var decoded=new Model(d,e);
        if(BridgeAndShade && (Single || Plan.Number==8) && m==Plan.World.Surface)
            BalanceGround(decoded);
        OutputModels.Add(e,d);Models.Add(e.Id,decoded);
        if(Single && m==Plan.World.Surface){
            int first=m.Groups[Causeway.Host].Start+m.Groups[Causeway.Host].Count;
            DrawFloor=new Model(d,e);
            DrawFloor.Groups=m.Groups;
            DrawFloor.Original=DrawFloor.Points=PaintPoints;DrawFloor.Faces=PaintFaces;
            DrawFloor.UV=decoded.UV.Skip(first).Take(PaintPoints.Length).ToArray();
            DrawFloor.Offset=decoded.Offset.Skip(first).Take(PaintPoints.Length).ToArray();
            DrawFloor.Normals=decoded.Normals.Skip(first).Take(PaintPoints.Length).ToArray();
            Bin.Check(decoded.Original.Skip(first).Take(PaintPoints.Length).SequenceEqual(PaintPoints),
                 "Inserted shelf coordinate mismatch");
        }
    }
    int firstRamp;
    public int RampCount {get;private set;}
    public bool IsRamp(int face){return face>=firstRamp && face<firstRamp+RampCount;}
    public BridgeProfile Span {get;private set;}
    void BuildTerraces(){
        if(LevelRoad)Span=new BridgeProfile(Plan.World.Ground,OpenFord);
        if(Single)ShapeShelves();else ShapeValley();
        var step=Refined && Plan.Number==8?new LowStep(Plan,Trail):null;
        var crossing=Refined && Plan.Number==4?LowStep.Crossing(Trail,BridgeAndShade):null;
        var deck=crossing!=null && Trail?new BridgeDeck(BridgeAndShade,Span):null;
        var ledges=Trail?new LedgeGround():null;
        if(Trail){
            if(step!=null)step.Contacts(ledges);
            if(deck!=null)deck.Contacts(ledges);
            if(crossing!=null)foreach(var bank in crossing)bank.Contacts(ledges);
            if(Single)foreach(var edge in sides.Where(s=>!s.Climb)){
                ledges.Add(edge.A,edge.D);ledges.Add(edge.B,edge.C);
            }
        }
        foreach(var l in Plan.Layers){
            var c=l.Mesh as Collision;
            if(c!=null){
                if(Span!=null)Span.MoveParts(c);
                var raw=Single?EncodeShelf(l,c):PoolFit && l==Plan.Shell?
                    c.PoolShell(Plan.World.Ground):c.EncodeField(false,true,true,RaisedBridge && l==Plan.Camera);
                if(step!=null)raw=step.CollisionLayer(Collision.InspectField(raw,c.Member));
                if(crossing!=null)raw=LowStep.CrossingLayer(Collision.InspectField(raw,c.Member),crossing,deck);
                if(Trail && (l==Plan.Ground || l==Plan.Shell)){
                    raw=ledges.Fit(Collision.InspectField(raw,c.Member),l==Plan.Shell);
                    if(l==Plan.Ground){firstRamp=ledges.FirstRamp;RampCount=ledges.RampCount;}
                }
                if(OpenFord){
                    int shift;
                    raw=Collision.InspectField(raw,c.Member).RemoveSpans(out shift);
                    if(l==Plan.Ground)firstRamp+=shift;
                }
                Physical.Add(l.Name,Collision.InspectField(raw,c.Member));
                continue;
            }
            var m=(Model)l.Mesh;
            if(m.Changes==0 && !(Single && l==Plan.Surface))continue;
            var d=FieldStreams.EncodeModel(m,true,true);
            if(Refined && Plan.Number==8 && l==Plan.Surface)FitMoss(m,d);
            if(MeadowFit && l==Plan.Surface)d=MeadowApron.Encode(m,d,Plan.World.Ground);
            else if(Single && l==Plan.Surface)d=PaintShelf(m,d);
            else if(Plan.Number==4)EarthColors.Stone(m,d,new V(),Exposure);
            if(step!=null && l==Plan.Surface)d=step.ModelLayer(new Model(d,m.Member));
            if(Refined && Single && m.Member.Leaf=="m01a07d-nolight")d=SevenCliffs(m,d);
            if(crossing!=null && l==Plan.Surface)d=LowStep.PaintCrossing(new Model(d,m.Member),crossing,deck);
            StoreModel(m,d);
        }
        if(Plan.Number==4)Bridge();
    }
    void Bridge(){
        var arc=Plan.World.Visual;
        foreach(string id in new[]{"k00m00","k01m00"}){
            bool a=id=="k00m00";
            var sdl=arc.Find(0x4c0db839,a?"m01a04d-k00":"m01a04d-k01");
            var center=V.Read(arc.Raw(sdl),a?1504:1472);
            Bin.Check(center.Equals(a?new V(2000,-600,-1500):new V(600,-800,-200)),"Unexpected bridge placement");
            var e=arc.Find(Entry.MOD,id);
            var m=new Model(arc.Raw(e),e);
            if(Span!=null){
                if(OpenFord){
                    Span.Retire(m,sdl,arc,a,center);
                    StoreModel(m,m.Bytes);
                    continue;
                }
                Span.FitModel(m,sdl,arc.Raw(sdl),a,center);
                center=Span.Origins[id];
                KeepFacing(m);
            }else if(Trail)BridgeDeck.Seat(m,center,a,BridgeAndShade);
            else for(int i=0;i<m.Points.Length;i++)m.Points[i].Y=Deck(m.Original[i].Y+center.Y)-center.Y;
            var d=FieldStreams.EncodeModel(m,true,true);
            EarthColors.Stone(m,d,center);
            StoreModel(m,d);
        }
    }
}
}
