using System;

namespace Terrain {
sealed partial class AreaFit {
    void MountGather(GatherSite row){
        foreach(V p in Probes(row)){
            var hit=Floor.At(p);
            if(hit.Outside>0 || !row.InRange(new V(p.X,hit.Y,p.Z),true))continue;
            V q=MountProject(new V(p.X,hit.Y,p.Z),hit);
            var check=Final.At(q);
            if(check.Outside>0 || Math.Abs(check.Y-q.Y)>.02f)continue;
            row.Position=new V(row.Original.X,row.Original.Y+RoundShift(hit.Delta),row.Original.Z+RoundShift(q.Z-p.Z));
            row.Before=hit.Y;row.After=q.Y;
            row.Basis=hit.Y>7000?"Upper shelf":p.Equals(row.Original)?"Ground":"Ground edge";
            Bin.Check(row.InRange(q,false) && Math.Abs((q.Y-row.Position.Y)-(hit.Y-row.Original.Y))<.004f,
                "Lost item range at "+Name+" "+row.Label);
            Witnesses.Add(row,q);
            return;
        }
        throw new InvalidOperationException("Missing Mount contact at "+Name+" "+row.Label);
    }
    MonsterPoint MountActor(MonsterRecord r){
        V p=r.Point;
        var row=new MonsterPoint{Record=r,Result=p,OldY=p.Y,NewY=p.Y,Surface="Outside primary bed",Method="Original coordinates"};
        var hit=Floor.At(p);
        if(hit.Outside==0){
            row.OldY=hit.Y;row.NewY=hit.Target;
            row.Surface="Mount floor";
            V q=MountProject(p,hit);
            float gap=p.Y-hit.Y;
            Bin.Check(gap> -40,"Unexpected submerged Mount coordinate");
            q.Y=hit.Target+(r.QuestRock?gap:Math.Max(0,gap));
            var check=Final.At(new V(q.X,hit.Target,q.Z));
            Bin.Check(check.Outside==0 && Math.Abs(check.Y-hit.Target)<.015f,"Lost Mount actor support");
            row.Result=q;
            row.Method=r.QuestRock?"Retain rock depth":gap>150?"Follow Mount clearance":"Follow Mount bed";
        }else{
            // These positions are authored beyond the western outer wall.
            // Only the safety sheet exists there. Do not seat them on it.
            Bin.Check(Number==5 && r.Target && (r.Species==48 || r.Species==49 || r.Species==114) &&
                (r.Index==17 || r.Index==18) && p.X< -3600,"Unknown remote Mount position");
        }
        row.OldShell=ShellHeight(World.Shell,p);
        row.NewShell=ShellHeight(Physical["g00-shell"],row.Result);
        Bin.Check(row.Result.X==p.X && Math.Abs(row.Result.Z-p.Z)<1650 && Math.Abs(row.Result.Y-p.Y)<2500 &&
            (!row.OldShell.HasValue || row.NewShell.HasValue),"Unpaired Mount actor contact");
        return row;
    }
    internal static void WriteMountDepth(byte[] data,int at,MonsterPoint point){
        var r=point.Record;
        Bin.Check(r.Stage==5 && (r.Area==3 || r.Area==5) && point.Result.X==r.Point.X &&
            Math.Abs(point.Result.Z-r.Point.Z)<1650 && V.Read(data,at).Equals(r.Point),"Unexpected Mount coordinate write");
        Bin.Set(data,at+8,point.Result.Z);
    }
}
}
