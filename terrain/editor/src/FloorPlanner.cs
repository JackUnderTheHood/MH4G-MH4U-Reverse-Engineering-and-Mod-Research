using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Offline grading over the native triangles. Give connected interiors more
// weight than transitions at protected edges. Reweight the squared gradient
// to reward forming broad, low-grade patches on already accessible ground.
sealed class FloorPlanner {
    readonly List<Cell> bends=new List<Cell>();
    sealed class Cell {
        public FloorFold Edge;
        public double Jump(float[] d) {
            var e=Edge;
            return e.Turn+(Dot(e.A.X,d)-Product(e.Right,e.B.X,d))*e.X+(Dot(e.A.Z,d)-Product(e.Right,e.B.Z,d))*e.Z;
        }
        public double Linear(float[] d){return Jump(d)-Edge.Turn;}
        static double Product(Tri t,V w,float[] d){return (double)w.X*d[t.A]+(double)w.Y*d[t.B]+(double)w.Z*d[t.C];}
        public Tri Face;
        public Gradient Gradient;
        public double Priority,Cap,Center,Minimum,Scale;
        public double Slope(float[] d,out double x,out double z) {
            if(Edge!=null){x=Jump(d);z=0;return x*x;}
            x=Gradient.SlopeX+Dot(Gradient.X,d);
            z=Gradient.SlopeZ+Dot(Gradient.Z,d);
            return x*x+z*z;
        }
        public double Dot(V w,float[] d){return (double)w.X*d[Face.A]+(double)w.Y*d[Face.B]+(double)w.Z*d[Face.C];}
    }
    struct Influence {
        public Cell Cell;
        public float X,Z;
    }
    sealed class Block {
        public int[] Ids;
        public float[] Direction;
        public List<Influence> Around;
    }
    readonly List<Block> blocks=new List<Block>();
    readonly Scene world;
    readonly MotionLimits constraints;
    readonly List<Influence>[] star;
    readonly int[] sites;
    public FloorPlanner(Scene w) {
        Bin.Check(w.Writable && w.Ground.Changes==0,"Start the floor pass from the original heights.");
        world=w;
        var g=w.Ground;
        sites=w.Rules.Sites.Where(k=>!w.Mask[k]).ToArray();
        Bin.Check(!w.Rules.Reference && sites.Length!=0,"Select a combat area with at least one unprotected patch site.");
        var available=new HashSet<int>(sites);
        star=g.Points.Select(v=>new List<Influence>()).ToArray();
        constraints=new TrialLimits(w).Constraints;
        constraints.AddGrades(g,null,false);
        constraints.AddGrades(w.Surface,w.VisualLinks,false);
        constraints.AddGrades(w.Shell,w.ShellLinks,true);
        foreach(var t in g.Faces) {
            int count=(available.Contains(t.A)?1:0)+(available.Contains(t.B)?1:0)+(available.Contains(t.C)?1:0);
            if(count==0)continue;
            var grad=Gradient.Of(t,g.Original);
            if(grad.Area==0)continue;
            var cell=new Cell{Face=t,Gradient=grad,Priority=grad.Area*(count==3?3.2:count==2?1.65:1)};
            double cap=AllowedGrade(Math.Sqrt(grad.SlopeX*grad.SlopeX+grad.SlopeZ*grad.SlopeZ));
            cell.Cap=cap*cap;
            for(int j=0;j<3;j++)star[t[j]].Add(new Influence{Cell=cell,
                X=j==0?grad.X.X:j==1?grad.X.Y:grad.X.Z,Z=j==0?grad.Z.X:j==1?grad.Z.Y:grad.Z.Z});
        }
        var basis=new float[star.Length];
        foreach(var e in w.Folds) {
            var t=e.Left;var u=e.Right;
            var bend=new Cell{Face=t,Edge=e,Cap=double.PositiveInfinity};
            constraints.AddFold(e);
            bends.Add(bend);
            foreach(int k in new[]{t.A,t.B,t.C,u.A,u.B,u.C}.Distinct())if(available.Contains(k)) {
                basis[k]=1;
                star[k].Add(new Influence{Cell=bend,X=(float)bend.Linear(basis)});
                basis[k]=0;
            }
        }
        // Moving adjacent sites together can preserve an active clearance
        // that blocks either coordinate alone. Test translations and tilts.
        foreach(int i in sites)foreach(int j in w.Neighbors[i])if(i<j && available.Contains(j)) {
            AddBlock(new[]{i,j},new[]{1f,1f});
            AddBlock(new[]{i,j},new[]{1f,-1f});
        }
        foreach(var t in g.Faces)if(available.Contains(t.A) && available.Contains(t.B) && available.Contains(t.C)) {
            AddBlock(new[]{t.A,t.B,t.C},new[]{1f,1f,1f});
        }
    }
    void AddBlock(int[] ids,float[] values) {
        var vector=new float[star.Length];
        for(int i=0;i<ids.Length;i++)vector[ids[i]]=values[i];
        var around=new List<Influence>();
        foreach(var c in ids.SelectMany(i=>star[i]).Select(t=>t.Cell).Distinct()) {
            if(c.Edge!=null) {
                double slope=c.Linear(vector);
                if(Math.Abs(slope)>1e-12)around.Add(new Influence{Cell=c,X=(float)slope});
                continue;
            }
            var f=c.Face;
            if(vector[f.A]==vector[f.B] && vector[f.A]==vector[f.C])continue;
            around.Add(new Influence{Cell=c,X=(float)c.Dot(c.Gradient.X,vector),Z=(float)c.Dot(c.Gradient.Z,vector)});
        }
        blocks.Add(new Block{Ids=ids,Direction=vector,Around=around});
    }
    internal static readonly double[] Bands={3,6,10,15,22};
    static readonly double[] penalties={.20,.45,.65,.24,.25};
    static readonly double[] cutoffs=Bands.Select(x=>Math.Pow(Grade(x)-.00008,2)).ToArray();
    static double Grade(double degrees) {return Math.Tan(degrees*(Math.PI/180));}
    static double AllowedGrade(double old) {
        foreach(double band in Bands) {
            double grade=Grade(band);
            if(old<=grade)return Math.Max(old,Math.Min(old+.095,grade-.00005));
        }
        return old;
    }
    // A coordinate move traces a line in the two-dimensional gradient
    // plane. The band boundaries are circles. Test the circle crossings,
    // the least-squares and individual minima and the feasible endpoints.
    double Choose(int i,float[] d,double level,bool fine) {
        double lo,hi;
        constraints.Interval(i,d,out lo,out hi);
        return Search(star[i],d,level,fine,lo-d[i],hi-d[i]);
    }
    double Search(List<Influence> incident,float[] d,double level,bool fine,double lo,double hi) {
        double numerator=0,denominator=0;
        probes.Clear();probes.Add(0);
        foreach(var t in incident) {
            double dx,dz;
            double square=t.Cell.Slope(d,out dx,out dz);
            double dot=t.X*dx+t.Z*dz;
            double scale=(double)t.X*t.X+(double)t.Z*t.Z;
            if(scale<1e-18)continue;
            double weight=t.Cell.Priority/(level+square);
            numerator+=weight*dot;denominator+=weight*scale;
            double center=-dot/scale;
            double min=Math.Max(0,square+center*dot);
            t.Cell.Center=center;t.Cell.Minimum=min;t.Cell.Scale=scale;
            double span=Math.Sqrt(Math.Max(0,(t.Cell.Cap-min)/scale));
            lo=Math.Max(lo,Math.Min(0,center-span));hi=Math.Min(hi,Math.Max(0,center+span));
            if(!fine)continue;
            probes.Add(center);
            foreach(double band in Bands) {
                double slope=Grade(band)-.00012;
                if(min>slope*slope)continue;
                double half=Math.Sqrt((slope*slope-min)/scale);
                probes.Add(center-half);probes.Add(center+half);
            }
        }
        if(denominator<1e-12 || hi-lo<.00003)return 0;
        double step=Math.Max(lo,Math.Min(hi,-numerator/denominator));
        if(!fine)return step;
        probes.Add(step);probes.Add(lo);probes.Add(hi);
        double best=double.PositiveInfinity,chosen=0;
        foreach(double probe in probes) {
            if(probe<lo || probe>hi)continue;
            double cost=0;
            foreach(var t in incident) {
                var c=t.Cell;
                double s=probe-c.Center;
                double sq=c.Minimum+c.Scale*s*s;
                double price=Math.Log(1+sq/level);
                if(c.Edge==null)for(int k=0;k<penalties.Length;k++)if(sq>cutoffs[k])price+=penalties[k];
                cost+=c.Priority*price;
            }
            if(cost<best){best=cost;chosen=probe;}
        }
        return chosen;
    }
    readonly List<double> probes=new List<double>();
    float[] Solve(double targetGrade,int passes,int trial) {
        // Fixed order variations break ties caused by active neighboring
        // constraints. All profiles receive the same deterministic input.
        var order=sites.ToArray();
        if(trial>0) {
            uint seed=(uint)trial;
            for(int i=order.Length-1;i>0;i--) {
                seed=unchecked(seed*1664525+1013904223);
                int j=(int)(seed%(uint)(i+1));
                int t=order[i];order[i]=order[j];order[j]=t;
            }
        }
        double penalty=new[]{.25,1.8,.7,.25,1.3,.95}[trial];
        foreach(var b in bends)b.Priority=b.Edge.Length*45*penalty;
        var d=new float[world.Ground.Points.Length];
        double level=targetGrade*targetGrade;
        for(int stage=trial%3==2?1:0;stage<2;stage++)for(int pass=0;pass<passes;pass++) {
            double movement=0;
            for(int n=0;n<sites.Length;n++) {
                int i=order[pass%2==0?n:sites.Length-1-n];
                double step=Choose(i,d,level,stage>0);
                movement=Math.Max(movement,Math.Abs(step));
                d[i]=(float)(d[i]+step);
            }
            if(trial%2!=0 && pass<5)foreach(var block in blocks) {
                double lo,hi;
                constraints.JointInterval(block.Ids,block.Direction,d,out lo,out hi);
                if(hi-lo<.00003)continue;
                double step=Search(block.Around,d,level,stage>0,lo,hi);
                foreach(int i in block.Ids)d[i]+=(float)(step*block.Direction[i]);
                movement=Math.Max(movement,Math.Abs(step));
            }
            if(movement<0.0002)break;
        }
        return d;
    }
    void Place(float[] delta) {
        var g=world.Ground;
        g.Reset();
        foreach(int i in sites)g.Points[i].Y+=delta[i];
    }
    static double Score(FloorMetrics m) {
        var f=m.Folds;
        if(!f.Improved)return double.NegativeInfinity;
        double reward=f.MeanBefore-f.MeanAfter+.055*(f.RmsBefore*f.RmsBefore-f.RmsAfter*f.RmsAfter);
        var a=m.Before;var b=m.After;
        if(m.LostBands!=0 || b.MeanDegrees>a.MeanDegrees || b.Under3<a.Under3-.01 ||
            b.Under6<a.Under6-.01 || b.Under10<a.Under10-.01 || b.Largest10<a.Largest10-.01 ||
            b.Under15<a.Under15-.01 || b.Over22>a.Over22+.01)return double.NegativeInfinity;
        return .018*reward*m.SurveyArea+(b.Under3-a.Under3)*.55+(b.Under6-a.Under6)*.85+2.25*(b.Under10-a.Under10)
            +2.8*(b.Largest10-a.Largest10)+.25*(b.Under15-a.Under15)+.4*(a.Over22-b.Over22)
            +.16*(a.MeanDegrees-b.MeanDegrees)*m.SurveyArea;
    }
    // Disconnected parts of an area can favor different target grades.
    // Try each component independently, including the original surface.
    // The complete combined result still has to pass the writer checks.
    KeyValuePair<double,float[]> Combine(List<KeyValuePair<double,float[]>> choices) {
        var best=choices.OrderByDescending(c=>c.Key).First();
        var combined=best.Value.ToArray();
        var original=new float[combined.Length];
        double score=best.Key;
        foreach(var ids in constraints.Components(sites)) {
            float[] selected=combined;
            foreach(var option in choices.Select(c=>c.Value).Concat(new[]{original})) {
                if(ids.All(i=>combined[i]==option[i]))continue;
                var trial=combined.ToArray();
                foreach(int i in ids)trial[i]=option[i];
                Place(trial);
                double value=Score(FloorMetrics.Measure(world));
                if(value>score+.001){score=value;selected=trial;}
            }
            combined=selected;
        }
        return new KeyValuePair<double,float[]>(score,combined);
    }
    internal FloorMetrics Apply() {
        var choices=new List<KeyValuePair<double,float[]>>();
        var levels=new[]{.095,.055,.17,.25,.035,.12};
        for(int i=0;i<levels.Length;i++) {
            var delta=Solve(levels[i],36,i);
            Place(delta);
            double score=Score(FloorMetrics.Measure(world));
            if(score>0)choices.Add(new KeyValuePair<double,float[]>(score,delta));
        }
        string reason="No improvement inside the unlocked patch sites. Release a protected region or sculpt manually.";
        if(choices.Count>1)choices.Add(Combine(choices));
        foreach(var choice in choices.OrderByDescending(pair=>pair.Key)) {
            Place(choice.Value);
            world.Synchronize();
            var check=CheckResult.Run(world,false);
            if(check.Ok) {
                var initial=FloorMetrics.Measure(world);
                if(constraints.ConnectFloor(world,sites,initial)) {
                    world.Synchronize();
                    var improved=FloorMetrics.Measure(world);
                    if(Score(improved)>Score(initial) && CheckResult.Run(world,false).Ok)return improved;
                    Place(choice.Value);
                    world.Synchronize();
                }
                return initial;
            }
            reason=check.Message;
        }
        throw new InvalidOperationException(reason);
    }
}
sealed partial class Scene {
    public FloorMetrics GradeFloor() {
        Bin.Check(Writable && !Rules.Reference && stroke==null,"Choose an editable combat area first.");
        var before=new Snapshot(this);
        try {
            var result=new FloorPlanner(this).Apply();
            Undo.Push(before);Redo.Clear();
            return result;
        } catch {
            Ground.Points=before.Points;
            Synchronize();
            throw;
        }
    }
}
}
