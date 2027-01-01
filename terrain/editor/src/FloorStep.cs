using System;
using System.Collections.Generic;
using System.Linq;
namespace Terrain {
// Small bounded step problem. Delta is a signed step from a known solution.
// All slack variables form a feasible initial basis. Keep the nonbasic
// variables in the table and choose the leaving variable by the ratio test.
sealed class FloorStep {
    readonly int n;
    readonly List<double[]> cuts=new List<double[]>();
    public FloorStep(int dimensions,double desired) {
        n=dimensions*2+1;
        var max=new double[n+1];max[n-1]=1;max[n]=desired;
        cuts.Add(max);
        for(int j=0;j<n-1;j++) {
            var c=new double[n+1];c[j]=1;c[n]=240;
            cuts.Add(c);
        }
    }
    public void Clip(int[] ids,double[] values,double room,bool gain) {
        var row=new double[n+1];
        double size=0;
        for(int i=0;i<ids.Length;i++)if(ids[i]>=0) {
            row[2*ids[i]]+=values[i];
            row[2*ids[i]+1]-=values[i];
            size+=Math.Abs(values[i]);
        }
        if(gain)row[n-1]=1;
        row[n]=Math.Max(0,room);
        if(size>0 || gain)cuts.Add(row);
    }
    public double[] Solve(double required) {
        int m=cuts.Count;
        var table=new double[m+1][];
        var left=new int[m];var top=new int[n];
        for(int i=0;i<m;i++){table[i]=(double[])cuts[i].Clone();left[i]=n+i;}
        var price=new double[n+1];price[n-1]=-1;
        for(int j=0;j<n;j++){top[j]=j;if(j<n-1)price[j]=.0000001;}
        table[m]=price;
        for(int iter=0;iter<240;iter++) {
            int c=-1;
            for(int j=0;j<n;j++)if(price[j]<-1e-10 && (c<0 || top[j]<top[c]))c=j;
            if(c<0) {
                var x=new double[n/2];
                double reduction=0;
                for(int i=0;i<m;i++) {
                    int id=left[i];
                    if(id<n-1)x[id/2]+=(id%2==0?1:-1)*table[i][n];
                    if(id==n-1)reduction=table[i][n];
                }
                if(reduction<required-1e-8 || x.Any(v=>double.IsNaN(v)||Math.Abs(v)>241))return null;
                return x;
            }
            int r=-1;double z=double.PositiveInfinity;
            for(int i=0;i<m;i++) {
                double v=table[i][c];if(v<=1e-10)continue;
                double q=Math.Max(0,table[i][n])/v;
                if(q<z-1e-10 || (q<=z+1e-10 && r>=0 && left[i]<left[r])){z=q;r=i;}
            }
            if(r<0)return null;
            var row=table[r];
            double pivot=row[c];
            row[c]=1;
            for(int j=0;j<=n;j++)row[j]/=pivot;
            for(int i=0;i<=m;i++)if(i!=r) {
                var a=table[i];double f=a[c];
                if(f==0)continue;
                a[c]=0;
                for(int j=0;j<=n;j++)a[j]-=f*row[j];
            }
            int old=top[c];top[c]=left[r];left[r]=old;
        }
        return null;
    }
}
sealed partial class MotionLimits {
    sealed class GradeDisk {
        public int[] Ids;
        public double X,Z,Limit;
        public double[] A,B;
        public bool Cut(FloorStep lp,double[] delta,bool primary) {
            double dx=X,dz=Z;
            if(delta!=null)for(int k=0;k<3;k++)if(Ids[k]>=0) {
                dx+=delta[Ids[k]]*A[k];dz+=delta[Ids[k]]*B[k];
            }
            double len=Math.Sqrt(dx*dx+dz*dz);
            if(delta!=null && len<=Limit+1e-7)return false;
            if(len<1e-10)return false;
            double[] v=new double[3];
            for(int k=0;k<3;k++)v[k]=(dx*A[k]+dz*B[k])/len;
            double before=(dx*X+dz*Z)/len;
            lp.Clip(Ids,v,(primary?Math.Sqrt(X*X+Z*Z):Limit)-before,primary);
            return true;
        }
    }
    static double TangentOf(double a){return Math.Tan(a*Math.PI/180);}
    static double GradeLimit(double original,double current,bool keep) {
        double cap=original;
        foreach(double band in FloorPlanner.Bands)if(original<=TangentOf(band)) {
            cap=Math.Max(original,Math.Min(original+.095,TangentOf(band)-.00005));break;
        }
        if(keep)foreach(double band in FloorPlanner.Bands)if(current<=TangentOf(band)) {
            cap=Math.Min(cap,TangentOf(band)-.00005);break;
        }
        return Math.Max(current,cap);
    }
    bool Joint(int f,double degrees,int[] ids,bool strict) {
        var map=local.Select(z=>-1).ToArray();
        for(int i=0;i<ids.Length;i++)map[ids[i]]=i;
        var levels=ground.Points.Select((v,k)=>(double)v.Y-ground.Original[k].Y).ToArray();
        var disks=new List<GradeDisk>();GradeDisk goal=null;
        for(int j=0;j<ground.Faces.Length;j++) {
            var t=ground.Faces[j];
            if(map[t.A]<0 && map[t.B]<0 && map[t.C]<0)continue;
            var old=Gradient.Of(t,ground.Original);
            var grad=Gradient.Of(t,ground.Points);
            if(grad.Area<=0)continue;
            double original=Math.Sqrt(old.SlopeX*old.SlopeX+old.SlopeZ*old.SlopeZ);
            double current=Math.Sqrt(grad.SlopeX*grad.SlopeX+grad.SlopeZ*grad.SlopeZ);
            var disk=new GradeDisk{Ids=new[]{map[t.A],map[t.B],map[t.C]},X=grad.SlopeX,Z=grad.SlopeZ,
                A=new double[]{grad.X.X,grad.X.Y,grad.X.Z},B=new double[]{grad.Z.X,grad.Z.Y,grad.Z.Z},
                Limit=GradeLimit(original,current,strict)};
            if(j==f){goal=disk;goal.Limit=TangentOf(degrees)-.00012;}
            disks.Add(disk);
        }
        if(goal==null)return false;
        var goalStep=Math.Sqrt(goal.X*goal.X+goal.Z*goal.Z)-goal.Limit;
        if(goalStep<=0)return false;
        var lp=new FloorStep(ids.Length,goalStep);
        goal.Cut(lp,null,true);
        var constraints=ids.SelectMany(i=>byVertex[i]).Distinct().ToArray();
        var rows=new HashSet<Bound>();
        for(int round=0;round<22;round++) {
            var delta=lp.Solve(goalStep);
            if(delta==null)return false;
            bool cut=false;
            foreach(var b in constraints) {
                double start=0,step=0;
                for(int k=0;k<b.Ids.Length;k++) {
                    int a=b.Ids[k];
                    start+=b.Weights[k]*levels[a];
                    if(map[a]>=0)step+=b.Weights[k]*delta[map[a]];
                }
                if(step>Math.Max(b.Upper-start,0)+1e-7 || step<Math.Min(b.Lower-start,0)-1e-7) {
                    if(!rows.Add(b))return false;
                    var index=b.Ids.Select(i=>map[i]).ToArray();
                    if(!float.IsInfinity(b.Upper))lp.Clip(index,b.Weights.Select(q=>(double)q).ToArray(),b.Upper-start,false);
                    if(!float.IsInfinity(b.Lower))lp.Clip(index,b.Weights.Select(q=>-(double)q).ToArray(),start-b.Lower,false);
                    cut=true;
                }
            }
            foreach(var disk in disks)if(disk.Cut(lp,delta,disk==goal))cut=true;
            if(cut)continue;
            for(int i=0;i<ids.Length;i++)ground.Points[ids[i]].Y=(float)(ground.Points[ids[i]].Y+delta[i]);
            return true;
        }
        return false;
    }
    // Bridge patches that single-coordinate changes cannot join. The first
    // pass holds all existing grade bands. The second may move a local band
    // boundary if all original bands, their totals and connectivity survive.
    internal bool ConnectFloor(Scene w,int[] sites,FloorMetrics initial) {
        const double band=10;
        var box=RelaxedRanges(sites);
        var groups=Components(sites).ToArray();
        var groupFor=new int[ground.Points.Length][];
        foreach(var group in groups)foreach(int i in group)groupFor[i]=group;
        var scores=initial;
        for(int pass=0;pass<2;pass++) {
            var possible=new List<KeyValuePair<int,double>>();
            for(int j=0;j<ground.Faces.Length;j++) {
                var t=ground.Faces[j];
                if(groupFor[t.A]==null && groupFor[t.B]==null && groupFor[t.C]==null)continue;
                var grad=Gradient.Of(t,ground.Original);
                if(grad.Area<=0 || FloorMetrics.Angle(Gradient.Of(t,ground.Points))<=band)continue;
                if(Minimum(t,grad,box,32)>band)continue;
                possible.Add(new KeyValuePair<int,double>(j,grad.Area));
            }
            foreach(var target in possible.OrderByDescending(p=>p.Value)) {
                int j=target.Key;
                var t=ground.Faces[j];
                if(FloorMetrics.Angle(Gradient.Of(t,ground.Points))<=band)continue;
                var group=groupFor[t.A]??groupFor[t.B]??groupFor[t.C];
                var old=ground.Points.ToArray();
                if(!Joint(j,band,group,pass==0))continue;
                var result=FloorMetrics.Measure(w);
                var a=scores.After;var b=result.After;
                if(!result.Folds.Improved || result.LostBands!=0 || b.MeanDegrees>a.MeanDegrees+.012 ||
                   b.Under3<a.Under3-.01 || b.Under6<a.Under6-.01 || b.Under10<a.Under10-.01 ||
                   b.Under15<a.Under15-.01 || b.Over22>a.Over22+.01 || b.Largest10<a.Largest10-.01 ||
                   FloorMetrics.Angle(Gradient.Of(t,ground.Points))>band) {
                    ground.Points=old;
                    continue;
                }
                scores=result;
            }
        }
        return scores!=initial;
    }
}
}
