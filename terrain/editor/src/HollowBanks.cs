using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // The first stone fan has a solid underlay, a separate rock lip and
    // an alpha pass. Compress them by one affine map in the level apron.
    // Fitting each triangle to a different nearest height reverses their
    // draw order where the original underlay passed below the upper lip.
    bool Apron(V p){
        return Number==1 && p.X>0 && p.X<3030 && p.Z> -1400 && p.Z<1420;
    }
    bool ApronLayer(int group,V p,AreaSurface.Sample sample){
        return Apron(p) && sample.Outside<.1f && Math.Abs(p.Y-sample.Y)<380 &&
            Math.Abs(sample.Target-Datum)<.01f && (group==2 || group==3 || (Stage==2?(group==62 || group==68):(group<=6)) || tied.ContainsKey(p));
    }

    // Grow along the walk mesh, never across a riser. Two ledges face the
    // same way. The first landing and second foot share the middle height.
    // Only the open ends taper. Both sides of the climb move together.
    void ClimbBanks(int[][] pairs,int[] zone){
        var g=Ground;
        var west=pairs.Where(a=>zone[a[0]]==3 && zone[a[1]]==3 && g.Original[a[0]].X< -2000).ToArray();
        var front=west.Where(a=>g.Original[a[0]].Z> -1200).ToArray();
        var rear=west.Except(front).ToArray();
        Bin.Check(front.Length==(Stage==2?9:7) && rear.Length==15 && rear.All(a=>
            Math.Abs(g.Original[a[1]].Y-g.Original[a[0]].Y-100)<.02f),"Unknown lower climb steps");
        float middle=Stage==2?100:200;
        var seeds=new Dictionary<int,float>();
        foreach(var a in west){
            bool first=front.Contains(a);
            seeds[a[0]]=first?0:middle;
            seeds[a[1]]=seeds[a[0]]+g.Original[a[1]].Y-g.Original[a[0]].Y;
        }
        foreach(var a in pairs.Where(a=>zone[a[0]]==3 && zone[a[1]]==4))seeds[a[0]]=middle+100;
        foreach(var a in Floor.Nodes)if(zone[a]==4)g.Points[a].Y+=middle+100;
        var ridge=pairs.Where(r=>g.Original[r[0]].X>=-700 && g.Original[r[0]].X<=20).ToArray();
        Bin.Check(ridge.Length==9,"Unexpected north step");
        foreach(var a in ridge){seeds[a[0]]=0;seeds[a[1]]=100;}
        var tips=new HashSet<int>();
        if(Stage==15){
            // The two ends of the lava lip differ by up to 1.46 units
            // in XZ. They still form 60-unit steps. Split the transition
            // between the upper and lower surfaces of each tip.
            foreach(var a in new[]{new[]{1531,510},new[]{1504,1529}}){
                V p=g.Original[a[0]],q=g.Original[a[1]];
                Bin.Check(p.DistanceXZ(q)<1.46f && Math.Abs(q.Y-p.Y-60)<.3f,"Unknown 08 lip end");
                seeds[a[0]]=56;seeds[a[1]]=56+(q.Y-p.Y);tips.UnionWith(a);
            }
        }
        GradeBanks(seeds,tips,new HashSet<int>(Floor.Nodes.Where(i=>zone[i]==3)));
    }

    void GradeBanks(Dictionary<int,float> seeds,HashSet<int> tips,HashSet<int> land){
        var g=Ground;
        var edges=land.ToDictionary(i=>i,i=>Floor.Neighbors[i].Where(j=>land.Contains(j) && j!=i).Distinct().OrderBy(j=>j).ToArray());
        var lengths=edges.ToDictionary(row=>row.Key,row=>row.Value.Select(
            j=>Math.Max(40,g.Original[j].DistanceXZ(g.Original[row.Key]))).ToArray());
        var sources=seeds.Keys.OrderBy(i=>i).ToArray();
        var distances=new Dictionary<int,float[]>();
        foreach(int i in sources){
            var d=Enumerable.Repeat(float.MaxValue,g.Original.Length).ToArray();
            var queue=new Queue<int>();queue.Enqueue(i);d[i]=0;
            while(queue.Count>0){
                int a=queue.Dequeue();
                for(int k=0;k<edges[a].Length;k++){
                    int b=edges[a][k];
                    float length=d[a]+lengths[a][k];
                    if(length>=d[b] || length>2000)continue;
                    d[b]=length;queue.Enqueue(b);
                }
            }
            distances.Add(i,d);
        }
        var free=new SortedSet<int>();
        var y=new float[g.Points.Length];
        foreach(int i in land){
            if(seeds.TryGetValue(i,out y[i]))continue;
            int[] near=sources.OrderBy(j=>distances[j][i]).Take(5).ToArray();
            float d=distances[near[0]][i];
            if(d>=1300)continue;
            float total=0,weight=0;
            foreach(int j in near){
                float l=distances[j][i],w=(1/l)/l;
                total+=seeds[j]*w;weight+=w;
            }
            y[i]=(total/weight)*Math.Min(1,(1450-d)/950);
            free.Add(i);
        }
        var initial=(float[])y.Clone();
        for(int pass=0;pass<100;pass++)foreach(int a in free){
            float sum=0,w=0;
            for(int k=0;k<edges[a].Length;k++){
                sum+=y[edges[a][k]]/lengths[a][k];w+=1/lengths[a][k];
            }
            y[a]=.07f*initial[a]+.93f*sum/w;
        }
        // Bound the grade of skinny triangles using the gradient of
        // linear interpolation. Never move either station of a step.
        var triangles=Floor.Faces.Where(t=>land.Contains(t.A) && land.Contains(t.B) && land.Contains(t.C)).ToArray();
        for(int pass=0;pass<80;pass++)foreach(var t in triangles){
            V a=g.Original[t.A],b=g.Original[t.B],c=g.Original[t.C];
            float area=(b.X-a.X)*(c.Z-a.Z)-(c.X-a.X)*(b.Z-a.Z);
            if(Math.Abs(area)<.01f)continue;
            V dx=new V(b.Z-c.Z,c.Z-a.Z,a.Z-b.Z)*(1/area);
            V dz=new V(c.X-b.X,a.X-c.X,b.X-a.X)*(1/area);
            var h=new V(y[t.A],y[t.B],y[t.C]);
            float x=dx.Dot(h),z=dz.Dot(h);
            float slope=(float)Math.Sqrt(x*x+z*z);
            float limit=tips.Contains(t.A) || tips.Contains(t.B) || tips.Contains(t.C)?.55f:.30f;
            if(slope<=limit)continue;
            V step=dx*x+dz*z;
            if(!free.Contains(t.A))step.X=0;
            if(!free.Contains(t.B))step.Y=0;
            if(!free.Contains(t.C))step.Z=0;
            if(step.Dot(step)<1e-13f)continue;
            step*=.72f*slope*(slope-limit)/step.Dot(step);
            for(int k=0;k<3;k++){
                int i=t[k];
                if(!free.Contains(i))continue;
                float max=g.Original[i].X> -1350?100:Stage==15?300:200;
                y[i]=Math.Min(max,Math.Max(0,y[i]-(k==0?step.X:k==1?step.Y:step.Z)));
            }
        }
        foreach(int i in land)g.Points[i].Y=Datum+y[i];
    }

    // Retire only the long western rim facing the arrival from 08.
    // Lower the western landing by one level. Match its wet edge to the
    // untouched channel, then rise gradually to the same dry datum as
    // the arrival. The far step and its short rear lip keep their rises.
    void WestShore(int[][] stations,int[] zone){
        var g=Ground;
        var edge=stations.Where(a=>zone[a[0]]==1 && zone[a[1]]==3).ToArray();
        Bin.Check(edge.Length==29 && edge.All(a=>Math.Abs(g.Original[a[0]].Y+18.6)<.05),
            "Unexpected channel depth");
        var wet=new HashSet<int>(edge.Select(a=>a[1]));
        var inside=new HashSet<int>(stations.Where(a=>zone[a[0]]==3 && zone[a[1]]==3).SelectMany(a=>a));
        foreach(var island in Floor.Islands()){
            int first=island.Min();
            Bin.Check(new[]{5,25,81,288,292}.Contains(first),"Unexpected water bank");
            foreach(int i in island){
                float lift=first==81?110:first==288?260:first==292?165:0;
                float y=zone[i]==1?g.Original[i].Y:Datum+lift;
                if(first==5 && !inside.Contains(i)){
                    float d=wet.Min(j=>g.Original[j].DistanceXZ(g.Original[i]));
                    float bed=g.Original[edge[0][0]].Y;
                    y=bed+(y-bed)*Math.Min(1,d/420);
                }
                g.Points[i].Y=y;
            }
        }
        foreach(var pair in edge)g.Points[pair[1]].Y=g.Points[pair[0]].Y;
        var lip=stations.Where(r=>zone[r[0]]==3 && zone[r[1]]==3 && g.Original[r[1]].Y<200).ToArray();
        Floor.Bank(lip.Select(r=>r[1]),70,.3f,new HashSet<int>(lip.Select(r=>r[0])));
    }
}
}
