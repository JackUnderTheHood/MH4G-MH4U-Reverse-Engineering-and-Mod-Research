using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class FieldLayout {
    public LevelDesign Level;
    public V LandingPosition(Landing gate,bool before) {
        return before || Level==null?gate.Position:Level.Position(gate);
    }
}
// A level recipe has a separate, deterministic authoring path. The legacy
// solver still enforces fixed landings for arbitrary grading and brush work.
// These two known rooms have explicit correspondence for each moved gate.
sealed partial class LevelDesign {
    public const float BasinY=-200;
    public readonly FieldLayout Plan;
    public readonly Dictionary<string,Collision> Physical=new Dictionary<string,Collision>();
    public readonly Dictionary<string,Model> Models=new Dictionary<string,Model>();
    public readonly Dictionary<Entry,byte[]> OutputModels=new Dictionary<Entry,byte[]>();
    public readonly LevelFloor Floor;
    public readonly byte[] Info;
    public readonly Entry InfoMember;
    public Model DrawFloor;
    public readonly bool Terraced,Clearance,PoolFit,MeadowFit,Refined,Trail,AlignBanks,BridgeAndShade,RaisedBridge;
    internal readonly bool RestoreWestBank,OpenFord;
    internal bool LevelRoad {get{return OpenFord || RaisedBridge;}}
    public bool Single {get{return Plan.Number==7;}}
    public float Height {get{return Single?LevelFloor.Y:Plan.Number==9?VineBed:Plan.Number==8?LowEight:Plan.Number==6?0:BasinY;}}
    public bool Moves(int peer){return Plan.Number==9?false:Terraced?Single || (Plan.Number==6?peer!=10:Plan.Number==8 || LevelRoad || peer!=2):Single || peer==9;}
    public V Position(Landing gate){
        V p=gate.Position;
        if(Terraced && Moves(gate.Peer))p.Y=GateHeight(gate);
        else if(Moves(gate.Peer))p.Y=Height;
        return p;
    }
    public LevelDesign(FieldLayout plan,bool terraces=false,bool clearance=false,bool poolFit=false,bool meadowFit=false,bool refined=false,bool trail=false,bool alignBanks=false,bool bridgeAndShade=false,bool raisedBridge=false,bool restoreWestBank=false,bool openFord=false){
        Plan=plan;Terraced=terraces;Clearance=clearance;PoolFit=poolFit;MeadowFit=meadowFit;Refined=refined;Trail=trail;AlignBanks=alignBanks;BridgeAndShade=bridgeAndShade;RaisedBridge=raisedBridge;
        RestoreWestBank=restoreWestBank;OpenFord=openFord;
        Bin.Check(!OpenFord || (RestoreWestBank && !RaisedBridge),"Conflicting river crossing profiles");
        Bin.Check(!RestoreWestBank || LevelRoad,"The west bank requires a level road");
        Bin.Check(!LevelRoad || (BridgeAndShade && plan.Number==4),"Unexpected bridge profile");
        Bin.Check(!BridgeAndShade || (Trail && (plan.Number==4 || plan.Number==8 || AlignBanks)),
            "Unexpected bridge and shade profile");
        Bin.Check(!AlignBanks || (Trail && plan.Number==7),"Unexpected aligned approach");
        Bin.Check(!Trail || Refined,"Invalid ledge profile");
        Bin.Check(!Refined || (terraces && clearance && (Plan.Number==4 || Plan.Number==7 || Plan.Number==9 || meadowFit)),"Invalid field refinement");
        Bin.Check(!MeadowFit || (Plan.Number==8 && terraces && clearance),"Invalid meadow upgrade");
        Bin.Check(!PoolFit || (Plan.Number==6 && terraces && clearance),"Invalid pool upgrade");
        if(terraces){
            Bin.Check(FieldChoice.Bit(plan.World.Area.Id)!=0,"Unexpected terrace");
            plan.Route=false;plan.Strength=100;
            if(plan.Number==9){
                Bin.Check(Refined && Clearance,"Area 09 needs the current field profile");
                BuildUnderstory();
                InfoMember=plan.World.Shared.Find(Entry.SIS,plan.World.Area.Prefix+"-info");
                Info=UnderstoryInfo(plan.World.Shared.Raw(InfoMember));
                return;
            }
            Entrances();
            if(Single)Floor=CreateTerraces();
            BuildTerraces();
            InfoMember=plan.World.Shared.Find(Entry.SIS,plan.World.Area.Prefix+"-info");
            Info=TerraceInfo(plan.World.Shared.Raw(InfoMember));
            return;
        }
        Bin.Check(plan.Number==4 || Single,"Unsupported room design");
        plan.Route=false;plan.Strength=100;
        if(Single){
            Floor=new LevelFloor();
            ShapeSeven();
        }else ShapeFour();
        foreach(var l in plan.Layers){
            var key=l.Mesh.Member;
            var c=l.Mesh as Collision;
            if(c!=null){
                byte[] d;
                if(Single && (l==plan.Ground || l==plan.Shell || l==plan.Camera)) {
                    var sheet=l==plan.Ground?Floor:l==plan.Shell?new LevelFloor(5,2):new LevelFloor(3,2);
                    d=c.LevelSeven(sheet);
                }else d=c.EncodeField(false,true);
                Physical.Add(l.Name,Collision.InspectField(d,key));
            }else if(l.Mesh.Changes>0 || (Single && l==plan.Surface)){
                var m=(Model)l.Mesh;
                var d=FieldStreams.EncodeModel(m,true);
                if(l==plan.Surface && Single)d=EarthworkModel.Append(new Model(d,key),Floor);
                var decoded=new Model(d,key);
                OutputModels.Add(key,d);Models.Add(key.Id,decoded);
                if(l==plan.Surface && Single) {
                    // Only render the added strip here. Original groups are already
                    // drawn by the editor with their updated native positions.
                    int first=m.Groups[Causeway.Host].Start+m.Groups[Causeway.Host].Count;
                    DrawFloor=new Model(d,key);
                    DrawFloor.Groups=m.Groups;
                    DrawFloor.Original=Floor.Points;DrawFloor.Points=Floor.Points;
                    DrawFloor.Faces=Floor.Faces;
                    DrawFloor.UV=decoded.UV.Skip(first).Take(Floor.Points.Length).ToArray();
                    DrawFloor.Offset=decoded.Offset.Skip(first).Take(Floor.Points.Length).ToArray();
                    DrawFloor.Normals=decoded.Normals.Skip(first).Take(Floor.Points.Length).ToArray();
                    Bin.Check(decoded.Original.Skip(first).Take(Floor.Points.Length).SequenceEqual(Floor.Points),
                        "Ground and model strip disagree");
                }
            }
        }
        InfoMember=plan.World.Shared.Find(Entry.SIS,plan.World.Area.Prefix+"-info");
        Info=MoveGateHeights(plan.World.Shared.Raw(InfoMember));
    }
    static float Support(Collision ground,V p) {
        V w;int j=ground.Support(p,20000,out w);
        Bin.Check(j>=0,"Missing floor at "+p);
        return ground.Faces[j].Y(ground.Original,w);
    }
    byte[] MoveGateHeights(byte[] source) {
        Bin.Check(source.Length==(Single?212:260) && Bin.I(source,0)==0x534953 && Bin.I(source,4)==6,
            "Unexpected SIS record");
        var d=(byte[])source.Clone();
        int at=24,section=0,count=0;
        var peers=Single?new[]{4,5,8}:new[]{2,7,9,8};
        foreach(int stride in new[]{28,28,20,24}){
            int rows=Bin.I(d,at);at+=4;
            Bin.Check(rows==(section==0?1:section==3?0:peers.Length),"Unexpected SIS table");
            for(int i=0;i<rows;i++,at+=stride){
                if(section!=1 && section!=2)continue;
                int peer=peers[i];
                var gate=Plan.Gates.Single(g=>g.Peer==peer && g.Arrival==(section==2));
                V p=gate.Position;
                Bin.Check(d[at+16]==0 && d[at+17]==peer && V.Read(d,at+4).Equals(p),"SIS peer or position mismatch");
                V q=Position(gate);
                if(Moves(peer)){
                    Bin.Set(d,at+8,q.Y);count++;
                }
                if(!gate.Arrival)continue;
                float before=Support(Plan.World.Ground,p),after=Support(Physical["g00"],q);
                Bin.Check(Math.Abs(after-(Moves(peer)?Height:before))<.01,
                    "Check landing from "+peer+" in Area "+Plan.Number+" at "+after);
            }
            section++;
        }
        Bin.Check(at==d.Length && count==(Single?6:2),"SIS route counts");
        // The independent header coordinate lies on the old ground to
        // within 5 units in both originals. Keep its offset from support.
        // Its role in quest starts has not been established.
        V anchor=V.Read(d,8);
        float y=Support(Plan.World.Ground,anchor);
        Bin.Check(Math.Abs(anchor.Y-y)<5,"Changed SIS anchor");
        var next=anchor;
        next.Y=Height;
        Bin.Set(d,12,Support(Physical["g00"],next)+(anchor.Y-y));
        return d;
    }
}
}
