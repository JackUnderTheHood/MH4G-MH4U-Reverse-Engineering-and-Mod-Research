using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// A room has a chosen support set. The same XZ may contain a web, a
// roof, a damage surface, a route strip and an underground fallback.
sealed class AreaSurface : Mesh {
    internal readonly int[] SourceFaces;
    internal readonly int[] Nodes;
    internal readonly Dictionary<int,List<int>> Neighbors=new Dictionary<int,List<int>>();
    struct Boundary {
        internal int A,B,Face,Side;
    }
    readonly Boundary[] open;

    readonly Dictionary<long,int[]> cells=new Dictionary<long,int[]>();
    static int Cell(float x){return (int)Math.Floor(x/460);}
    static long Grid(int x,int z){return ((long)x<<32)|(uint)z;}
    static readonly int[] None=new int[0];
    protected override int[] Candidates(V p){
        int[] candidates;
        return cells.TryGetValue(Grid(Cell(p.X),Cell(p.Z)),out candidates)?candidates:None;
    }
    internal AreaSurface(Collision g,Func<int,bool> include,int role=0) {
        Original=g.Original;Points=g.Points;
        SourceFaces=Enumerable.Range(0,g.Faces.Length).Where(i=>include(i) && g.Role(g.Faces[i])==role &&
            g.Faces[i].Cross(g.Original).Y>0).ToArray();
        Faces=SourceFaces.Select(i=>g.Faces[i]).ToArray();
        Bin.Check(Faces.Length>0,"No active surface in "+g.Member.Leaf);
        Nodes=Faces.SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct().OrderBy(i=>i).ToArray();
        foreach(int j in Nodes)Neighbors.Add(j,new List<int>());
        var map=new Dictionary<long,List<int>>();
        var edges=new Dictionary<long,Boundary>();
        for(int i=0;i<Faces.Length;i++){
            var t=Faces[i];
            V lo=t.Low(Original),hi=t.High(Original);
            for(int x=Cell(lo.X-1);x<=Cell(hi.X+1);x++)
                for(int z=Cell(lo.Z-1);z<=Cell(hi.Z+1);z++){
                    long cell=Grid(x,z);
                    if(!map.ContainsKey(cell))map.Add(cell,new List<int>());
                    map[cell].Add(i);
                }
            for(int k=0;k<3;k++){
                int a=t[k],b=t[(k+1)%3];
                Neighbors[a].Add(b);Neighbors[b].Add(a);
                long id=((long)Math.Max(a,b)<<32)|(uint)Math.Min(a,b);
                if(!edges.Remove(id))edges.Add(id,new Boundary{A=a,B=b,Face=i,Side=k});
            }
        }
        foreach(var item in map)cells.Add(item.Key,item.Value.ToArray());
        open=edges.OrderBy(a=>a.Key).Select(a=>a.Value).ToArray();
    }
    internal struct Sample {
        internal int Face;
        internal V Weight;
        internal float Y,Target,Outside;
        internal float Delta {get{return Target-Y;}}
    }
    internal Sample At(V p) {
        V w;
        int j=Support(p,float.MaxValue,out w);
        float outside=0;
        if(j<0){
            double best=double.MaxValue;
            foreach(var side in open){
                V a=Original[side.A],d=Original[side.B]-a,r=p-a;
                float length=d.X*d.X+d.Z*d.Z;
                if(length<.000001f)continue;
                float u=Math.Max(0,Math.Min(1,(d.X*r.X+d.Z*r.Z)/length));
                V q=a+d*u;
                float dist=q.DistanceXZ(p);
                double cost=dist+Math.Abs(q.Y-p.Y)*.0001;
                if(cost>=best)continue;
                best=cost;outside=dist;j=side.Face;
                w=side.Side==0?new V(1-u,u,0):side.Side==1?new V(0,1-u,u):new V(u,0,1-u);
            }
        }
        Bin.Check(j>=0,"No bed around "+p);
        var f=Faces[j];
        return new Sample{Face=SourceFaces[j],Weight=w,Y=f.Y(Original,w),Target=f.Y(Points,w),Outside=outside};
    }
    internal float MeanShift(V p,float reach) {
        double total=0,w=0;
        foreach(int j in Nodes){
            V d=p-Original[j];
            double t=d.X*d.X+d.Z*d.Z+reach*reach,m=1/(t*t);
            total+=m*(Points[j].Y-Original[j].Y);w+=m;
        }
        return (float)(total/w);
    }
    // Trace the sloping back of a selected lip on the same triangles. A
    // lower station at the same XZ must stay on the lower side.
    internal void Bank(IEnumerable<int> seeds,float rise,float slope,HashSet<int> lower){
        var queue=new Queue<int>();
        var z=new Dictionary<int,float>();
        foreach(int node in seeds){z[node]=rise;queue.Enqueue(node);}
        while(queue.Count>0){
            int i=queue.Dequeue();
            foreach(int j in Neighbors[i]){
                if(lower.Contains(j))continue;
                float v=z[i]-slope*Original[i].DistanceXZ(Original[j]);
                if(v>0 && (!z.ContainsKey(j) || z[j]<v)){
                    z[j]=v;queue.Enqueue(j);
                }
            }
        }
        foreach(var pair in z)Points[pair.Key].Y+=pair.Value;
    }
    internal int[][] Exterior(){
        var all=open.Select(e=>new[]{e.A,e.B}).ToArray();
        var seen=new HashSet<int>();
        var largest=new List<int>();
        foreach(int start in all.SelectMany(e=>e)){
            if(!seen.Add(start))continue;
            var part=new List<int>{start};
            for(int i=0;i<part.Count;i++)foreach(var e in all)if(e[0]==part[i] || e[1]==part[i])
                foreach(int j in e)if(seen.Add(j))part.Add(j);
            if(part.Count>largest.Count)largest=part;
        }
        return all.Where(e=>largest.Contains(e[0])).ToArray();
    }
    internal IEnumerable<int[]> Islands(){
        var seen=new HashSet<int>();
        foreach(int j in Nodes){
            if(!seen.Add(j))continue;
            var group=new List<int>{j};
            for(int i=0;i<group.Count;i++)
                foreach(int n in Neighbors[group[i]])if(seen.Add(n))group.Add(n);
            yield return group.ToArray();
        }
    }
    internal IEnumerable<int[]> Stations(){
        foreach(var g in Nodes.GroupBy(i=>new V(Original[i].X,0,Original[i].Z))){
            if(g.Count()<2)continue;
            var q=g.OrderBy(i=>Original[i].Y).ToArray();
            if(Original[q.Last()].Y-Original[q[0]].Y>.1f)yield return new[]{q[0],q.Last()};
        }
    }
}
}
