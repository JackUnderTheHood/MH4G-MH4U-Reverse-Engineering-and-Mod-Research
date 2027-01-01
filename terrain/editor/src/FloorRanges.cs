using System;
using System.Linq;

namespace Terrain {
// Fast feasibility filter for a joint move. Relax each active linear limit
// to bounds on the individual heights. Each directional projection gives
// a lower bound on the slope magnitude of a triangle in that box.
sealed partial class MotionLimits {
    static double Component(V p,int j){return j==0?p.X:j==1?p.Y:p.Z;}
    internal double[][] RelaxedRanges(int[] ids) {
        var low=new double[local.Length];
        foreach(int i in ids)low[i]=-limit;
        var high=low.Select(v=>-v).ToArray();
        var bounds=byVertex.SelectMany(group=>group).Distinct().ToArray();
        for(int pass=0;pass<30;pass++) {
            double change=0;
            foreach(var b in bounds) {
                double lower=0,upper=0;
                for(int j=0;j<b.Ids.Length;j++) {
                    int i=b.Ids[j];double w=b.Weights[j];
                    lower+=w*(w>=0?low[i]:high[i]);
                    upper+=w*(w>=0?high[i]:low[i]);
                }
                for(int j=0;j<b.Ids.Length;j++) {
                    int i=b.Ids[j];double w=b.Weights[j];
                    if(Math.Abs(w)<1e-12)continue;
                    double min=lower-w*(w>=0?low[i]:high[i]);
                    double max=upper-w*(w>=0?high[i]:low[i]);
                    double p=(b.Lower-max-.000001)/w;
                    double q=(b.Upper-min+.000001)/w;
                    double a=Math.Max(low[i],Math.Min(p,q)),z=Math.Min(high[i],Math.Max(p,q));
                    change=Math.Max(change,Math.Max(a-low[i],high[i]-z));
                    low[i]=a;high[i]=z;
                }
            }
            if(change<.00001)break;
        }
        foreach(int i in ids){low[i]-=.002;high[i]+=.002;}
        return new[]{low,high};
    }
    internal static double Minimum(Tri t,Gradient g,double[][] box,int samples=180) {
        double result=0;
        for(int n=0;n<samples;n++) {
            double theta=Math.PI*n/samples;
            double a=Math.Cos(theta),b=Math.Sin(theta);
            double low=g.SlopeX*a+g.SlopeZ*b,high=low;
            for(int j=0;j<3;j++) {
                int i=t[j];double w=Component(g.X,j)*a+Component(g.Z,j)*b;
                low+=w*box[w<0?1:0][i];high+=w*box[w<0?0:1][i];
            }
            result=Math.Max(result,Math.Max(low,-high));
        }
        return Math.Atan(Math.Max(0,result-.00001))*180/Math.PI;
    }
}
}
