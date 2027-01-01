using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class SeawayRoom {
    public GatherSite[] Items {get;private set;}
    public readonly Dictionary<Landing,V> Routes=new Dictionary<Landing,V>();
    public const uint CameraData=0x6b41a2f9;
    public V Center {get;private set;}
    public V BaseCenter {get;private set;}
    public Entry Info {get{return World.Shared.Find(Entry.SIS,World.Area.Prefix+"-info");}}
    public Entry ItemSet {get{return World.Shared.Find(FieldGathering.SetType,"m04d");}}
    public Entry CameraZones {get{return World.Visual.Find(CameraData,"m04a03d-cam");}}

    float Carry(V p){
        float d=Bed(p,true)-Bed(p,false);
        return Math.Abs(d)<.001f?0:d;
    }
    void UpdatePlacements(){
        var sis=World.Shared.Raw(Info);
        BaseCenter=V.Read(sis,8);V center=BaseCenter;center.Y+=Carry(center);
        Center=center;
        foreach(var gate in Gates){
            V p=gate.Position;float dz;
            if(gate.Arrival)dz=Carry(p);
            else if(Drops.ContainsKey(gate.Peer))dz=Blend(0,Drops[gate.Peer],Percent);
            else dz=Carry(Paths[gate.Peer].Threshold);
            p.Y+=dz;
            Routes[gate]=p;
        }
        CheckRoutes();
        if(Items==null){
            var arc=World.Shared;
            Items=FieldGathering.Decode("m04d",arc.Raw(ItemSet)).Where(q=>q.Room==Number).ToArray();
            Bin.Check(Items.Length==(Number==3?9:7),"Unknown Frozen Seaway item set");
        }
        foreach(var site in Items){
            V p=site.Original;
            site.Before=Bed(p,false);site.After=Bed(p,true);
            site.Position=p;site.Position.Y+=Carry(p);site.Basis="Ground";
            Bin.Check(site.InRange(new V(p.X,site.After,p.Z),false),"Gathering range lost at "+site.Label);
        }
    }
    public byte[] AreaInfo(){
        var d=World.Shared.Raw(Info);
        Bin.Check(Bin.I(d,0)==0x534953 && Bin.I(d,4)==6,"Unexpected SIS revision");
        Bin.Set(d,12,Center.Y);
        int at=24,section=0;
        var seen=new HashSet<Landing>();
        foreach(int stride in new[]{28,28,20,24}){
            int count=Bin.I(d,at);at+=4;
            Bin.Check(count==(section==0?1:section==3?0:Number==9?2:section==1?5:4),"Unexpected SIS routes");
            for(int j=0;j<count;j++,at+=stride){
                if(section!=1 && section!=2)continue;
                var gate=Gates.Single(g=>g.Arrival==(section==2) && g.Peer==d[at+17] && g.Tag==d[at+16]);
                Bin.Check(seen.Add(gate) && V.Read(d,at+4).Equals(gate.Position),"Unmatched area route");
                Bin.Set(d,at+8,Routes[gate].Y);
            }
            section++;
        }
        Bin.Check(at==d.Length && seen.Count==Gates.Length,"Incomplete area routes");
        return d;
    }
    public void MergeSites(byte[] d){
        foreach(var site in Items){
            Bin.Check(V.Read(d,site.Offset-4).Equals(site.Original),"Unexpected site or overlapping item write");
            Bin.Set(d,site.Offset,site.Position.Y);
        }
    }
    public byte[] FallZones(){
        Bin.Check(Number==3 && CameraZones!=null,"No fall zones in this room");
        var d=World.Visual.Raw(CameraZones);
        // SCD v19 carries two rectangles around the two drop lips. Offset
        // both endpoints together. Trigger timing still needs a field test.
        Bin.Check(Bin.Hash(d)=="bf05563629cf939e873b3e4aa2436f9a6b5984c61bbca2e510f75f89399df739" &&
            Bin.I(d,0)==0x444353 && Bin.I(d,4)==19 && Bin.I(d,20)==2,"Unknown fall camera data");
        for(int i=0;i<2;i++){
            float dy=Blend(0,Drops[i+1],Percent);
            int at=72+40*i;
            Bin.Set(d,at,Bin.F(d,at)+dy);Bin.Set(d,at+4,Bin.F(d,at+4)+dy);
        }
        return d;
    }
    float? ShellAt(V p,bool edited){
        var skin=World.Shell;
        V w;int f=skin.Support(p,20000,out w);
        if(f<0)return null;
        return skin.Faces[f].Y(edited?skin.Points:skin.Original,w);
    }
    public MonsterPoint Place(MonsterRecord r) {
        Bin.Check(r.Area==Number,"Wrong room for actor");
        V p=r.Point;
        var a=new MonsterPoint{Record=r,Result=p,OldY=Bed(p,false),NewY=Bed(p,true),Surface="Frozen Seaway floor",
            OldShell=ShellAt(p,false),NewShell=ShellAt(p,true)};
        float dy=a.NewY-a.OldY,offset=p.Y-a.OldY;
        if(Percent==0 || Math.Abs(dy)<.001f)a.Method="Unchanged bed";
        else if(r.Target && p.Equals(new V()))a.Method="Retain zero vector";
        else if(r.Target && offset< -100){
            // Remote indexed points are not quest spawns. Keep the depth of
            // the authored point without promoting it to a standing target.
            a.Method="Retain remote depth";a.Result.Y=p.Y+dy;
        }else{
            a.Method=offset<0?"Seat on bed":"Retain clearance";
            a.Result.Y=a.NewY+Math.Max(0,offset);
        }
        return a;
    }
}
}
