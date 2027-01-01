using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// XZ projected areas are summed per native triangle. Vertically separate
// surfaces are independent. These angles describe design goals only.
sealed class FloorSample {
    public double MeanDegrees,Under3,Under6,Under10,Under15,Over22,Largest10;
}
sealed class FloorMetrics {
    public sealed class Spot {
        public int Face,Vertex;
        public V Center;
        public double Before,After,Score;
    }
    public static Spot[] Spots(Scene world) {
        var mesh=world.Ground;
        var spots=new List<Spot>();
        for(int i=0;i<mesh.Faces.Length;i++) {
            var t=mesh.Faces[i];
            if(!t.Changed(mesh.Original,mesh.Points))continue;
            var grad=Gradient.Of(t,mesh.Original);
            if(grad.Area<=0)continue;
            double before=Angle(grad),after=Angle(Gradient.Of(t,mesh.Points));
            int j=new[]{t.A,t.B,t.C}.OrderByDescending(k=>Math.Abs(mesh.Points[k].Y-mesh.Original[k].Y)).First();
            double movement=Math.Abs(mesh.Points[j].Y-mesh.Original[j].Y);
            double bonus=before>10 && after<=10?3:before>6 && after<=6?2:0;
            var center=(mesh.Points[t.A]+mesh.Points[t.B]+mesh.Points[t.C])*(1f/3);
            spots.Add(new Spot{Face=i,Vertex=j,Before=before,After=after,Center=center,
                Score=Math.Sqrt(grad.Area)*(bonus+Math.Max(0,before-after)+movement*.02)});
        }
        var spaced=new List<Spot>();
        foreach(var spot in spots.OrderByDescending(x=>x.Score+.22*spots.Sum(y=>{
            var d=y.Center-x.Center;
            return y.Score*Math.Max(0,1-d.Dot(d)/(1350f*1350));
        })))
            if(!spaced.Any(other=>(spot.Center-other.Center).Length<670))spaced.Add(spot);
        return spaced.ToArray();
    }
    public FloorSample Before,After;
    public FoldMetrics Folds;
    public int SurveyFaces,ChangedFaces;
    public double SurveyArea,ChangedArea,SteepestIncrease;
    public int NewSteepFaces,LostBands;
    public static double Angle(Gradient g) {
        return Math.Atan(Math.Sqrt(g.SlopeX*g.SlopeX+g.SlopeZ*g.SlopeZ))*(180/Math.PI);
    }
    public static FloorMetrics Measure(Scene world) {
        var mesh=world.Ground;
        var ids=new HashSet<int>(world.Rules.Sites);
        int[] faces=Enumerable.Range(0,mesh.Faces.Length).Where(i=>{
            var t=mesh.Faces[i];
            return ids.Contains(t.A) || ids.Contains(t.B) || ids.Contains(t.C);
        }).ToArray();
        var result=new FloorMetrics {SurveyFaces=faces.Length,Folds=new FoldMetrics(world)};
        var areas=new double[faces.Length];
        var old=new double[faces.Length];
        var next=new double[faces.Length];
        var adjacent=faces.Select(i=>new List<int>()).ToArray();
        var edge=new Dictionary<long,int>();
        for(int i=0;i<faces.Length;i++) {
            int f=faces[i];
            var t=mesh.Faces[f];
            var a=Gradient.Of(t,mesh.Original);
            old[i]=Angle(a);
            next[i]=Angle(Gradient.Of(t,mesh.Points));
            result.SteepestIncrease=Math.Max(result.SteepestIncrease,next[i]-old[i]);
            if(old[i]<=22 && next[i]>22)result.NewSteepFaces++;
            foreach(double band in FloorPlanner.Bands)if(old[i]<=band && next[i]>band)result.LostBands++;
            result.SurveyArea+=areas[i]=a.Area;
            if(t.Changed(mesh.Original,mesh.Points)){result.ChangedArea+=a.Area;result.ChangedFaces++;}
            for(int j=0;j<3;j++) {
                var tag=mesh.Bytes[mesh.FaceAt+32*f+24+j];
                if(tag!=2 && tag!=4)continue;
                int x=t[j],y=t[(j+1)%3];
                long key=((long)Math.Min(x,y)<<32)|(uint)Math.Max(x,y);
                int other;
                if(edge.TryGetValue(key,out other)){adjacent[other].Add(i);adjacent[i].Add(other);}
                else edge.Add(key,i);
            }
        }
        result.Before=result.Profile(areas,old,adjacent);
        result.After=result.Profile(areas,next,adjacent);
        return result;
    }
    FloorSample Profile(double[] areas,double[] degrees,List<int>[] adjacent) {
        var result=new FloorSample();
        var pending=new Queue<int>();
        var seen=new bool[areas.Length];
        for(int i=0;i<degrees.Length;i++) {
            double angle=degrees[i],a=areas[i];
            result.MeanDegrees+=angle*a;
            if(angle<=3)result.Under3+=a;
            if(angle<=6)result.Under6+=a;
            if(angle<=10)result.Under10+=a;
            if(angle<=15)result.Under15+=a;
            if(angle>22)result.Over22+=a;
            if(angle>10 || seen[i])continue;
            pending.Enqueue(i);seen[i]=true;
            double connected=0;
            while(pending.Count!=0) {
                int id=pending.Dequeue();
                connected+=areas[id];
                foreach(int j in adjacent[id])if(!seen[j] && degrees[j]<=10) {
                    pending.Enqueue(j);seen[j]=true;
                }
            }
            result.Largest10=Math.Max(result.Largest10,connected);
        }
        result.MeanDegrees/=SurveyArea;
        return result;
    }
}
}
