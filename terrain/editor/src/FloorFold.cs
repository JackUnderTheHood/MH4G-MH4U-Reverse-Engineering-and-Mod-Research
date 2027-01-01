using System;
using System.Collections.Generic;
using System.Linq;
namespace Terrain {
// A shared edge constrains both planes to the same slope along its axis.
// Their gradient difference perpendicular to the edge measures a fold.
sealed class FloorFold {
    public const double MaxGrowth=5,Sharp=22;
    public Tri Left,Right;
    public Gradient A,B;
    public double Length,X,Z,Angle;
    public double Turn { get {return (A.SlopeX-B.SlopeX)*X+(A.SlopeZ-B.SlopeZ)*Z;} }
    public static double Degrees(Gradient a,Gradient b) {
        double x=a.SlopeX,y=a.SlopeZ,z=b.SlopeX,w=b.SlopeZ;
        return Math.Atan2(Math.Sqrt((x-z)*(x-z)+(y-w)*(y-w)+(x*w-y*z)*(x*w-y*z)),1+x*z+y*w)*180/Math.PI;
    }
    public double Measure(V[] points){return Degrees(Gradient.Of(Left,points),Gradient.Of(Right,points));}
    public static IEnumerable<FloorFold> Build(Scene w,bool full=false) {
        var g=w.Ground;
        var edges=new Dictionary<long,List<int>>();
        for(int i=0;i<g.Faces.Length;i++) {
            var t=g.Faces[i];
            for(int k=0;k<3;k++) {
                byte tag=g.Bytes[g.FaceAt+32*i+24+k];if(tag!=2 && tag!=4)continue;
                int j=t[k],l=t[(k+1)%3];
                long key=((long)Math.Min(j,l)<<32)|(uint)Math.Max(j,l);
                List<int> list;
                if(!edges.TryGetValue(key,out list))edges.Add(key,list=new List<int>());
                list.Add(i);
            }
        }
        foreach(var pair in edges.OrderBy(p=>p.Key)) {
            if(pair.Value.Count!=2)continue;
            int a=pair.Value[0],b=pair.Value[1];
            var t=g.Faces[a];var u=g.Faces[b];
            if(!full && !(w.Rules.Allowed(t.A)||w.Rules.Allowed(t.B)||w.Rules.Allowed(t.C)||
                 w.Rules.Allowed(u.A)||w.Rules.Allowed(u.B)||w.Rules.Allowed(u.C)))continue;
            var p=g.Original[(int)(pair.Key>>32)];var q=g.Original[(int)pair.Key];
            var first=Gradient.Of(t,g.Original);var second=Gradient.Of(u,g.Original);
            double x=(double)p.Z-q.Z,z=(double)q.X-p.X,length=Math.Sqrt(x*x+z*z);
            if(full && (first.Area<=0 || second.Area<=0 || length<=0))continue;
            Bin.Check(first.Area>0 && second.Area>0 && length>0,"Invalid connected floor");
            yield return new FloorFold{Left=t,Right=u,A=first,B=second,X=x/length,Z=z/length,Length=length,Angle=Degrees(first,second)};
        }
    }
}
sealed partial class Scene {
    FloorFold[] folds;
    public FloorFold[] Folds {get{return folds??(folds=FloorFold.Build(this).ToArray());}}
}
sealed class FoldMetrics {
    public int Edges,Excess;
    public double MeanBefore,MeanAfter,RmsBefore,RmsAfter,MaxIncrease;
    public bool Improved {get{return Edges>0 && Excess==0 && MeanAfter<=MeanBefore && RmsAfter<=RmsBefore;}}
    public FoldMetrics(Scene w) {
        double total=0;
        foreach(var e in w.Folds) {
            double before=e.Angle,after=e.Measure(w.Ground.Points);
            Edges++;total+=e.Length;
            MeanBefore+=e.Length*before;MeanAfter+=e.Length*after;
            RmsBefore+=e.Length*before*before;RmsAfter+=e.Length*after*after;
            double growth=after-before;
            MaxIncrease=Math.Max(MaxIncrease,growth);
            if(after>Math.Max(FloorFold.Sharp,before)+.00001 || growth>FloorFold.MaxGrowth)Excess++;
        }
        if(total>0) {
            MeanBefore/=total;MeanAfter/=total;
            RmsBefore=Math.Sqrt(RmsBefore/total);RmsAfter=Math.Sqrt(RmsAfter/total);
        }
    }
}
sealed partial class MotionLimits {
    internal void AddFold(FloorFold e) {
        // The two planes agree along their common edge. At a fixed difference
        // D in perpendicular slope, their angle is at most 2 atan(|D| / 2).
        // Keep the original displacement feasible. Measure the actual angle
        // on the final binary32 points as well, including steep originals.
        double angle=Math.Max(e.Angle,Math.Min(e.Angle+FloorFold.MaxGrowth-.05,FloorFold.Sharp-.04));
        double slope=Math.Max(Math.Abs(e.Turn),2*Math.Tan(angle*Math.PI/360));
        float x=(float)e.X,z=(float)e.Z;
        Project(e.Left,e.A.X*x+e.A.Z*z,null,1);
        Project(e.Right,e.B.X*x+e.B.Z*z,null,-1);
        Store((float)(-slope-e.Turn),(float)(slope-e.Turn),"adjacent floor");
        if(e.Angle<FloorFold.Sharp)return;
        // For a sharp original bend, prefer a nonnegative directional
        // derivative of the cosine of its angle. Recheck the exact result.
        double a=e.A.SlopeX,b=e.A.SlopeZ,c=e.B.SlopeX,d=e.B.SlopeZ;
        double dot=1+a*c+b*d;
        double left=dot/(1+a*a+b*b),right=dot/(1+c*c+d*d);
        Project(e.Left,e.A.X*(float)(c-left*a)+e.A.Z*(float)(d-left*b),null,1);
        Project(e.Right,e.B.X*(float)(a-right*c)+e.B.Z*(float)(b-right*d),null,1);
        Store(0,float.PositiveInfinity,"existing steep bend");
    }
}
}
