using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Keep the actual drop at every lip. A horizontal squeeze alone makes
    // some of the intervening slabs steeper than 60 degrees. Solve for one
    // extra height per XZ column, locked on the entire lower arena.
    readonly Dictionary<V,float> mountGrade=new Dictionary<V,float>();
    static V GradeColumn(V p){return new V(p.X,0,p.Z);}

    sealed class GradeFace {
        internal int[] Index=new int[3];
        internal double[] X=new double[3],Z=new double[3];
        internal double Area2,Gx,Gz;
        internal GradeFace(V[] v){
            for(int i=0;i<3;i++){
                V p=v[(i+1)%3],q=v[(i+2)%3];
                X[i]=(double)p.Z-q.Z;Z[i]=(double)q.X-p.X;
                Area2+=v[i].X*X[i];
            }
            Bin.Check(Math.Abs(Area2)>.001,"Degenerate terrace footprint");
            for(int i=0;i<3;i++){
                X[i]/=Area2;Z[i]/=Area2;
                Gx+=v[i].Y*X[i];Gz+=v[i].Y*Z[i];
            }
            Area2=Math.Abs(Area2);
        }
        internal void Accumulate(GradeFace source,double[,] matrix,double[] rhs){
            const double recovery=3500;
            for(int i=0;i<3;i++){
                int k=Index[i];if(k<0)continue;
                rhs[k]+=Area2*(X[i]*(source.Gx-Gx)+Z[i]*(source.Gz-Gz));
                matrix[k,k]+=Area2/(3*recovery*recovery);
                for(int j=0;j<3;j++)if(Index[j]>=0)
                    matrix[k,Index[j]]+=Area2*(X[i]*X[j]+Z[i]*Z[j]);
            }
        }
        internal double Slope(double[] delta,double[] direction){
            double x=Gx,z=Gz;
            for(int i=0;i<3;i++)if(Index[i]>=0){
                x+=delta[Index[i]]*X[i];z+=delta[Index[i]]*Z[i];
            }
            double magnitude=Math.Sqrt(x*x+z*z);
            if(magnitude>0 && direction!=null)for(int i=0;i<3;i++)
                direction[i]=(x*X[i]+z*Z[i])/magnitude;
            return magnitude;
        }
    }
    // The recovery term makes the free-column normal matrix positive definite.
    static void SolveGrade(double[,] a,double[] b){
        for(int i=0;i<b.Length;i++){
            for(int j=0;j<=i;j++){
                double t=a[i,j];
                for(int k=0;k<j;k++)t-=a[i,k]*a[j,k];
                if(i==j){
                    Bin.Check(t>1e-10,"Unconstrained terrace grade");
                    a[i,j]=Math.Sqrt(t);
                }else a[i,j]=t/a[j,j];
            }
            for(int j=0;j<i;j++)b[i]-=a[i,j]*b[j];
            b[i]/=a[i,i];
        }
        for(int i=b.Length-1;i>=0;i--){
            for(int j=i+1;j<b.Length;j++)b[i]-=a[j,i]*b[j];
            b[i]/=a[i,i];
        }
    }
    // First soften the common slopes, then resolve competing constraints at
    // the narrowest junctions. These are design limits, not engine thresholds.
    static void LimitGrade(List<GradeFace> faces,double[] d,double degrees,int limit){
        double target=Math.Tan(degrees*Math.PI/180);
        var dir=new double[3];var changes=new double[d.Length];var count=new int[d.Length];
        for(int n=0;n<limit;n++){
            Array.Clear(changes,0,d.Length);Array.Clear(count,0,d.Length);
            foreach(var face in faces){
                double mag=face.Slope(d,dir);
                if(mag<=target+1e-6)continue;
                double scale=0;
                for(int i=0;i<3;i++)if(face.Index[i]>=0)scale+=dir[i]*dir[i];
                if(scale<1e-10)continue;
                for(int i=0;i<3;i++){
                    int k=face.Index[i];if(k<0)continue;
                    changes[k]+=(target-mag)*dir[i]/scale;count[k]++;
                }
            }
            double peak=0;
            for(int k=0;k<d.Length;k++)if(count[k]>0){
                d[k]+=.75*changes[k]/count[k];peak=Math.Max(peak,Math.Abs(changes[k]));
            }
            if(peak<.0003)break;
        }
    }
    void FitTerraces(){
        var g=Ground;
        var locked=new HashSet<V>(mountLow.Nodes.Select(i=>GradeColumn(g.Original[i])));
        var free=new Dictionary<V,int>();
        var basis=new V[g.Points.Length];
        foreach(int i in Floor.Nodes.OrderBy(k=>k)){
            V p=g.Original[i],col=GradeColumn(p);
            if(!locked.Contains(col) && !free.ContainsKey(col))free.Add(col,free.Count);
            basis[i]=new V(p.X,p.Y+BaseCorrection(p),MountDepth(p));
        }
        var faces=new List<GradeFace>();
        var matrix=new double[free.Count,free.Count];var d=new double[free.Count];
        foreach(int i in Floor.SourceFaces.OrderBy(k=>k)){
            Tri t=g.Faces[i];
            var face=new GradeFace(new[]{basis[t[0]],basis[t[1]],basis[t[2]]});
            for(int j=0;j<3;j++){
                int k;face.Index[j]=free.TryGetValue(GradeColumn(g.Original[t[j]]),out k)?k:-1;
            }
            face.Accumulate(new GradeFace(new[]{g.Original[t[0]],g.Original[t[1]],g.Original[t[2]]}),matrix,d);
            faces.Add(face);
        }
        SolveGrade(matrix,d);
        LimitGrade(faces,d,30,80);
        LimitGrade(faces,d,35.5,260);
        Bin.Check(faces.All(f=>f.Slope(d,null)<Math.Tan(Math.PI/5)),"Terrace grade exceeds design limit");
        foreach(var p in locked)mountGrade.Add(p,0);
        foreach(var p in free)mountGrade.Add(p.Key,(float)d[p.Value]);
    }
    float LowerCorrection(V p){
        float baseY=BaseCorrection(p),value;
        if(mountGrade.TryGetValue(GradeColumn(p),out value))return baseY+value;
        var hit=Floor.At(p);
        if(hit.Outside>=1800)return baseY;
        Tri f=Ground.Faces[hit.Face];var w=hit.Weight;
        value=mountGrade[GradeColumn(Ground.Original[f[0]])]*w.X+
            mountGrade[GradeColumn(Ground.Original[f[1]])]*w.Y+
            mountGrade[GradeColumn(Ground.Original[f[2]])]*w.Z;
        return baseY+value*Fade(1-hit.Outside/1800);
    }
}
}
