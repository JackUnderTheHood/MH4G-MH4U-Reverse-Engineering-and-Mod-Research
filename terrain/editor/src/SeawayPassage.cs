using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// Geometry of the SIS query with its slot enabled. This is an offline
// indicator, independent of quests, control state and transition timing.
sealed class SeawayPassage {
    public readonly Landing Entry,Exit;
    public readonly bool Drop;
    public readonly V Direction,Threshold;
    public readonly float Run;
    readonly SeawayRoom room;
    public SeawayPassage(SeawayRoom owner,Landing exit){
        room=owner;Exit=exit;
        Entry=owner.Gates.SingleOrDefault(g=>g.Arrival && g.Peer==exit.Peer);
        Drop=room.DropRims.ContainsKey(exit.Peer);
        Bin.Check(Exit.Radius>0 && Exit.HalfHeight>0 && (Drop || Entry!=null),"Invalid exit volume");
        if(Drop){
            Threshold=room.Ground.Original[room.DropRims[exit.Peer]];
            Direction=exit.Peer==1?new V(0,0,1):new V(1,0,0);
            Run=Entry==null?0:Threshold.DistanceXZ(Entry.Position);
            Bin.Check(Threshold.DistanceXZ(Exit.Position)<Exit.Radius,"Drop misses its exit");
        }else{
            // Walk from the arrival towards the exit axis. The first
            // horizontal contact with the cylinder is the mouth of the
            // gate, even if the axis itself is behind the scenery.
            V v=Exit.Position-Entry.Position;v.Y=0;
            Direction=v.Unit;Run=v.Length-Exit.Radius;
            Bin.Check(Run>1,"Arrival already inside an exit footprint");
            V p=Entry.Position+Direction*Run;p.Y=owner.Bed(p,false);
            Threshold=p;
        }
    }
    public V At(bool edited) {
        if(Drop){
            int i=room.DropRims[Exit.Peer];
            return edited?room.Ground.Points[i]:room.Ground.Original[i];
        }
        V p=Threshold;if(edited)p.Y=room.Bed(p,true);
        return p;
    }
    public bool Contains(V p,bool edited){
        V hub=edited?room.Routes[Exit]:Exit.Position;
        return p.Y>=hub.Y-Exit.HalfHeight && p.Y<hub.Y+Exit.HalfHeight && p.DistanceXZ(hub)<Exit.Radius;
    }
    public V Walk(float along,float across,bool edited){
        V p=Threshold+Direction*along+new V(-Direction.Z,0,Direction.X)*across;
        p.Y=room.Bed(p,edited);
        return p;
    }
}

sealed partial class SeawayRoom {
    public readonly Dictionary<int,SeawayPassage> Paths=new Dictionary<int,SeawayPassage>();
    void PrepareRoutes(){
        foreach(var gate in Gates.Where(g=>!g.Arrival))Paths.Add(gate.Peer,new SeawayPassage(this,gate));
    }
    void CheckRoutes(){
        foreach(var path in Paths.Values){
            V a=path.At(false),b=path.At(true);var hub=Routes[path.Exit];
            Bin.Check(Math.Abs((hub.Y-b.Y)-(path.Exit.Position.Y-a.Y))<.005,"Vertical exit clearance changed");
            if(path.Entry!=null){
                V entry=Routes[path.Entry];
                Bin.Check(!Paths.Values.Any(other=>other.Contains(entry,true)),"Arrival over an exit trigger");
                float before=path.Entry.Position.Y-Bed(path.Entry.Position,false);
                Bin.Check(before>=0 && Math.Abs(entry.Y-Bed(path.Entry.Position,true)-before)<.005,
                    "Lost arrival clearance");
            }
            if(path.Drop){
                Bin.Check(b.Y>hub.Y+path.Exit.HalfHeight && !path.Contains(b,true) &&
                    path.Contains(new V(b.X,hub.Y,b.Z),true),"Unreachable falling exit");
            }else{
                foreach(float x in new float[]{-100,0,100}){
                    var outside=path.Walk(-24,x,true);var inside=path.Walk(24,x,true);
                    Bin.Check(!Paths.Values.Any(other=>other.Contains(outside,true)) && path.Contains(inside,true) &&
                        !Paths.Values.Any(other=>other!=path && other.Contains(inside,true)),"Exit approach lost");
                }
            }
        }
    }
}
}
