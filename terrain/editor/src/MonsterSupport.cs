using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed class MonsterPoint {
    public MonsterRecord Record;
    public V Result;
    public string Surface,Method;
    public float OldY,NewY;
    public float? OldShell,NewShell;
    public bool ReviewGround {get{return NewY>Result.Y+100;}}
    public bool Review {get{return !NewShell.HasValue || NewShell.Value>Result.Y+100;}}
    public bool Changed {get{return !Result.Equals(Record.Point);}}
    public object Audit(){
        var p=Record.Point;
        return new {archive=Record.Archive,member=Record.File.Leaf,offset=Record.Offset,kind=Record.Role,
            species=Record.Species,index=Record.Index,area=Record.Area,source=Surface,rule=Method,
            previous=new[]{p.X,p.Y,p.Z},result=new[]{Result.X,Result.Y,Result.Z},
            oldBed=OldY,newBed=NewY,oldShell=OldShell,newShell=NewShell,reviewShell=Review,reviewPrimary=ReviewGround,changed=Changed};
    }
}
// Solve in the same space as the exported collision. The positions here
// include initial placements, possible invaders and indexed action targets.
// A target in a resource does not prove that a quest ever uses it.
sealed class MonsterSupport {
    readonly FieldLayout plan;
    readonly Collision stock,output;
    readonly Mesh stone;
    public MonsterSupport(FieldLayout layout){
        plan=layout;
        Bin.Check(plan.Level!=null && plan.Level.Clearance,"Choose an actor-enabled terrace for placement");
        stock=plan.World.Ground;
        output=plan.Level.Physical["g00"];
        if(plan.Number==7)stone=new FieldScenery(plan).Ground;
    }
    MonsterPoint Measure(MonsterRecord record){
        V p=record.Point,w;
        int f=stock.Support(p,12000,out w);
        float before=f<0?float.NaN:stock.Faces[f].Y(stock.Original,w);
        float after;
        string basis="G00";
        if(plan.Number==7){
            V local;
            int j=stone.Support(p,9000,out local);
            if(j>=0){
                float rock=stone.Faces[j].Y(stone.Original,local);
                // A Bnahabra in the air can also be *under* the moving
                // platform. Do not choose a roof as its supporting bed.
                if(f<0 || (rock<=p.Y+5 && Math.Abs(rock-p.Y)<Math.Abs(before-p.Y))){
                    before=rock;basis="K00";
                }
            }
            after=plan.Level.ItemSupport(p,0);
        }else if(plan.Level.Refined && plan.Number==4 && f>=0){
            after=plan.Level.ItemSupport(p,stock.Faces[f].Y(stock.Points,w));
        }else if(plan.Level.Refined && plan.Number==8 && f>=0 && !output.Faces[f].Equals(stock.Faces[f])){
            // The central triangulation has changed. Locate the point on
            // the replacement instead of applying a retired face's weights.
            after=plan.Level.ItemSupport(p,plan.Level.Height);
        }else{
            Bin.Check(f>=0 && output.Faces[f].Equals(stock.Faces[f]),"Lost placement face");
            after=output.Faces[f].Y(output.Original,w);
            if(plan.Number==4)after=plan.Level.ItemSupport(p,after);
        }
        Bin.Check(!float.IsNaN(before) && !float.IsNaN(after),"Missing support in Area "+record.Area);
        return new MonsterPoint{Record=record,Result=p,Surface=basis,OldY=before,NewY=after};
    }
    // A diagnostic only. The second floor can be a roof or a coarser
    // approximation. A nearby face is not proof of a native query hit.
    static float? ShellHeight(Mesh mesh,V p){
        V weights;
        int i=mesh.Support(p,20000,out weights);
        if(i<0)return null;
        return mesh.Faces[i].Y(mesh.Original,weights);
    }
    static bool HighBand(MonsterRecord r){
        return r.Target && r.Area==7 && (r.Species==25 || r.Species==94) && r.Point.Y==7588;
    }
    public MonsterPoint[] Solve(IEnumerable<MonsterRecord> records,bool rest){
        var points=records.Where(r=>r.Area==plan.Number).Select(Measure).ToArray();
        // Eight points share one altitude across a chasm. Lift the band as
        // a unit, preserving the smallest original vertical clearance.
        var high=points.Where(p=>HighBand(p.Record)).ToArray();
        Bin.Check(high.Length==(plan.Number==7?8:0),"Unexpected flying target set");
        float altitude=high.Length==0?0:high.Max(p=>p.NewY)+high.Min(p=>p.Record.Point.Y-p.OldY);
        foreach(var t in points){
            var row=t.Record;
            var p=row.Point;
            float change=t.NewY-t.OldY,offset=p.Y-t.OldY;
            if(rest && row.Wall){
                Bin.Check(p.Equals(Output.RestStarts[row.Index-8]),"Unknown wall anchor");
                t.Result=p+Output.RestShift;
                t.NewY=LevelFloor.Y;
                t.Method="Wall translation";
            }else if(HighBand(row)){
                t.Method="Lift flight band";t.Result.Y=altitude;
            }else if(row.Area==9 && row.Target && (offset< -100 || offset>300)){
                // Keep high flight and below-bed script points at the authored
                // coordinates. They have no confirmed grounded spawn role.
                t.Method="Retain remote target";
            }else if(row.Target && row.Area==4 &&
                     ((p.Y==1045 && (row.Species==25 || row.Species==94)) ||
                      (p.Y==543 && (row.Species==20 || row.Species==90)))){
                // Already clear of the new bed. Flattening these tracks onto
                // the ground would also change their relative approach angles.
                t.Method="Retain flight band";
            }else if(Math.Abs(change)<=.01f){
                t.Method="Unchanged bed";
            }else if(row.QuestRock){
                // Rock entries can intentionally intersect the ground.
                t.Method="Retain rock depth";t.Result.Y=p.Y+change;
            }else{
                t.Method=offset<0?"Seat on new bed":"Retain height above bed";
                t.Result.Y=t.NewY+Math.Max(0,offset);
            }
            t.OldShell=ShellHeight(plan.World.Shell,p);
            t.NewShell=ShellHeight(plan.Level.Physical["g00-shell"],t.Result);
            if(plan.Level.PoolFit)Bin.Check(!t.Review,"Pool shell outside the query range");
            Bin.Check(Math.Abs(t.Result.Y)<20000 && (t.Result.Y>=t.NewY-.01f ||
                row.QuestRock || t.Method=="Unchanged bed" || t.Method=="Retain remote target"),"Below the new placement support");
        }
        return points;
    }
}
}
