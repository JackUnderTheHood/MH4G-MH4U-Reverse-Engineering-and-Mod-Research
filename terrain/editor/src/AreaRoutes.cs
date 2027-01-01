using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal readonly Dictionary<Landing,V> Routes=new Dictionary<Landing,V>();
    internal readonly Dictionary<int,V> Thresholds=new Dictionary<int,V>();
    internal readonly Dictionary<int,float> DropDelta=new Dictionary<int,float>();
    internal Entry Info {get{return World.Shared.Find(Entry.SIS,Name+"d-info");}}
    internal Entry CameraZones {get{return World.Visual.Find(SeawayRoom.CameraData,Name+"d-cam");}}
    internal Entry ItemSet {get{return World.Shared.Find(FieldGathering.SetType,AreaCatalog.Name(Stage,0)+"d");}}
    internal V Center;
    static float RoundShift(float y){return Math.Abs(y)<.001f?0:y;}
    internal static bool Independent(int code,V p) {
        int n=code%100;
        return (n==4 && p.Y>710 && code/100!=4) || (n==6 && p.Y>800 && p.X> -3850) ||
            (n==9 && code!=409 && p.Y>1580) || (n==3 && code!=403 && p.Y>930);
    }
    float BedDelta(V p){
        if(Stage!=4 && Independent(Code,p))return 0;
        return RoundShift(Floor.At(p).Delta);
    }
    V Threshold(Landing gate){
        var entry=Gates.SingleOrDefault(x=>x.Arrival && x.Peer==gate.Peer && x.Tag==gate.Tag);
        V p=gate.Position;
        if(entry!=null){
            V d=p-entry.Position;d.Y=0;
            p-=d.Unit*gate.Radius;
        }
        return p;
    }
    // A high crawl passage and a walkable approach can occupy one
    // column. Rigidly translate an elevated strip and its paired gate.
    int HighStrip(V p){
        if(Number==1)return p.X< -2500?(p.Z>2000?10:0):p.Z>1000?2:7;
        if(Number==8)return 6;
        if(Number==9)return 8;
        return -1;
    }
    float StripShift(int peer){
        if(Number==9)return 0;
        if(Number==1 && (peer==2 || peer==10)){
            V q=Threshold(Gates.Single(g=>g.Peer==peer && !g.Arrival));
            return Floor.At(q).Delta;
        }
        return Floor.At(Gates.Single(g=>g.Arrival && g.Peer==peer).Position).Delta;
    }
    bool Passage(int peer){
        return Number==1 && (peer==0 || peer==7 || peer==10 || peer==2) ||
            Number==8 && peer==6 || Number==9 && peer==8;
    }
    bool Falling(int peer) {
        return Number==7 && peer!=6 || Number==6 && peer==8 ||
            Number==4 && peer==2 || Code==1502 && peer==8;
    }
    V FindDrop(Landing gate,out float rise){
        var old=World.Layers["w00"];
        var ids=Enumerable.Range(0,old.Faces.Length).Where(i=>old.Kind(i)==125 && old.Role(old.Faces[i])==0)
            .SelectMany(i=>new[]{old.Faces[i].A,old.Faces[i].B,old.Faces[i].C}).Distinct()
            .Where(i=>Number==7?(old.Original[i].X<0)==(gate.Peer==1):Number!=4 || old.Original[i].Z>0).ToArray();
        Bin.Check(ids.Length>0,"Missing fall edge at "+Name);
        rise=RoundShift(ids.Average(i=>old.Points[i].Y-old.Original[i].Y));
        return ids.Aggregate(new V(),(v,i)=>v+old.Original[i])*(1f/ids.Length);
    }
    internal void PrepareRoutes(){
        var d=World.Shared.Raw(Info);
        Center=V.Read(d,8);
        if(Stage==5){MountRoutes();return;}
        if(Code==1506){
            foreach(var gate in Gates){
                Routes.Add(gate,gate.Position);
                if(!gate.Arrival)Thresholds.Add(gate.Peer,Threshold(gate));
            }
            return;
        }
        if(Stage==4){
            Center=Ice.Center;
            foreach(var r in Ice.Routes)Routes.Add(r.Key,r.Value);
            foreach(var pair in Ice.Paths)Thresholds.Add(pair.Key,pair.Value.Threshold);
            foreach(var pair in Ice.Drops)DropDelta.Add(pair.Key,pair.Value);
            return;
        }
        if(Dunes){
            Center.Y+=RoundShift(Floor.At(Center).Delta);
            foreach(var gate in Gates){
                var p=gate.Position;
                var foot=gate.Arrival?p:Threshold(gate);
                if(!gate.Arrival)Thresholds.Add(gate.Peer,foot);
                if(Number==10){
                    // The portals stay at the original XZ. Restore the same
                    // clearance from the displaced mesh at that XZ.
                    p.Y+=RoundShift(Final.At(foot).Y-Floor.At(foot).Y);
                }else if(!(Number==5 && gate.Peer==8))p.Y+=RoundShift(Floor.At(foot).Delta);
                Routes.Add(gate,p);
            }
            return;
        }
        if(Number!=2)Center.Y+=BedDelta(Center);
        foreach(var gate in Gates){
            V p=gate.Position;
            float shift;
            if(gate.Arrival){
                if(Number==4 || Number==9 || (Number==2 && gate.Peer==4))shift=0;
                else shift=RoundShift(Floor.At(p).Delta);
            }else{
                V edge=Threshold(gate);
                if(Falling(gate.Peer)){
                    edge=FindDrop(gate,out shift);DropDelta[gate.Peer]=shift;
                }else if(Number==4)shift=0;
                else if(Passage(gate.Peer))shift=StripShift(gate.Peer);
                else shift=RoundShift(Floor.At(edge).Delta);
                Thresholds.Add(gate.Peer,edge);
            }
            p.Y+=shift;
            Routes.Add(gate,p);
        }
    }
    internal byte[] AreaInfo(){
        if(Ice!=null)return Ice.AreaInfo();
        var d=World.Shared.Raw(Info);
        Bin.Check(Bin.I(d,0)==0x534953 && Bin.I(d,4)==6,"Unexpected SIS revision");
        if(Stage==5)Center.Write(d,8);
        if(Center.Y!=Bin.F(d,12))Bin.Set(d,12,Center.Y);
        int at=24,section=0;
        var seen=new HashSet<Landing>();
        foreach(int stride in new[]{28,28,20,24}){
            int count=Bin.I(d,at);at+=4;
            for(int j=0;j<count;j++,at+=stride){
                if(Stage==5 && section==3)MountContact(V.Read(d,at+4)).Write(d,at+4);
                if(section!=1 && section!=2)continue;
                var gate=Gates.Single(g=>g.Arrival==(section==2) && g.Peer==d[at+17] && g.Tag==d[at+16]);
                Bin.Check(seen.Add(gate) && V.Read(d,at+4).Equals(gate.Position),"Unmatched route");
                if(Stage==5)Routes[gate].Write(d,at+4);
                if(Routes[gate].Y!=gate.Position.Y)Bin.Set(d,at+8,Routes[gate].Y);
            }
            section++;
        }
        Bin.Check(at==d.Length && seen.Count==Gates.Length,"Incomplete SIS");
        return d;
    }
    internal byte[] CameraInfo(){
        if(CameraZones==null)return null;
        if(Ice!=null)return Ice.FallZones();
        byte[] d=World.Visual.Raw(CameraZones);
        int count=Bin.I(d,20);
        Bin.Check(Bin.I(d,0)==0x444353 && Bin.I(d,4)==19 && d.Length==40+count*40,"Unknown camera zones");
        if(Stage==5){MountCamera(d,count);return d;}
        for(int j=0;j<count;j++){
            int at=40+40*j;
            float dy=0;
            if(Number==1 || Number==8){
                int peer=Number==1?(j==0?0:7):(j==0?6:2);
                var g=Gates.Single(r=>r.Arrival && r.Peer==peer);
                dy=Routes[g].Y-g.Position.Y;
            }
            if(Number==7)dy=DropDelta[j==0?4:1];
            if(Number==6 && Code!=1506)dy=DropDelta[8];
            if(dy==0)continue;
            Bin.Set(d,at+32,Bin.F(d,at+32)+dy);Bin.Set(d,at+36,Bin.F(d,at+36)+dy);
        }
        return d;
    }
}
}
