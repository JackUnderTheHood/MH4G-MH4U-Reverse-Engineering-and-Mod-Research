using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // The ruin and its detached apron live in SDL space, as do the
    // small stones and shrubs. Compare seams in the scene frame and
    // write the resulting local coordinates into the original MOD.
    internal V SceneryPivot(string leaf){
        if(!Dunes || Number!=2)return new V();
        int index=leaf[leaf.Length-1]-'0';
        var file=World.Visual;
        var script=file.Raw(file.Find(SceneTracks,Name+"d-a01"));
        var expected=new[]{new V(9320,-4370,-10240),new V(867,-692,7288),new V(2978,-997,-1191)};
        V actual=V.Read(script,1760+352*index);
        Bin.Check(leaf==Name+"d-c0"+index && expected[index].Equals(actual),"Unrecognized Dunes backdrop basis");
        return actual;
    }

    // 32-bit SDL translations can move a shared point by a fraction of
    // the float spacing at the horizon. Quantization is only a lookup.
    static V SeamKey(V p){
        return new V((float)Math.Round(p.X),(float)Math.Round(p.Y),(float)Math.Round(p.Z));
    }
    void RuinSeams(Dictionary<V,float> seams){
        var main=seams.Keys.GroupBy(SeamKey).ToDictionary(row=>row.Key,row=>row.ToArray());
        var ruins=Scenery.Single();
        var pivot=SceneryPivot(ruins.Member.Leaf);
        var local=new Dictionary<V,float>();
        foreach(var p in ruins.Original){
            V world=p+pivot;
            V[] candidates;
            if(!main.TryGetValue(SeamKey(world),out candidates))continue;
            foreach(var q in candidates){
                if((world-q).Length>.03f)continue;
                local[p]=seams[q]-pivot.Y;
                break;
            }
        }
        Bin.Check(ruins.Original.Count(v=>local.ContainsKey(v))==214,"Lost ruin contact");
        seams.Clear();
        foreach(var pair in local)seams.Add(pair.Key,pair.Value);
    }

    // Isolated stone shards have no welded edge. Translate each complete
    // shard by the displacement of the surrounding ruin at its root.
    static void PlaceRubble(Mesh mesh,HashSet<int>[] graph,HashSet<V> seams){
        var seen=new HashSet<int>();
        var anchors=Enumerable.Range(0,graph.Length).Where(i=>seams.Contains(mesh.Original[i])).ToArray();
        for(int i=0;i<graph.Length;i++){
            if(!seen.Add(i))continue;
            var group=new List<int>{i};
            for(int j=0;j<group.Count;j++)foreach(var k in graph[group[j]])if(seen.Add(k))group.Add(k);
            if(group.Any(k=>seams.Contains(mesh.Original[k])))continue;
            var origin=group.Aggregate(new V(),(v,k)=>v+mesh.Original[k])*(1f/group.Count);
            double sum=0,mass=0;
            foreach(int k in anchors){
                V diff=origin-mesh.Original[k];
                double q=diff.Dot(diff)+150*150;
                double w=1/(q*q);
                sum+=w*(mesh.Points[k].Y-mesh.Original[k].Y);mass+=w;
            }
            foreach(int k in group)mesh.Points[k].Y=mesh.Original[k].Y+(float)(sum/mass);
        }
    }

    // Place each independent clump as a unit. Do not squash the foliage
    // or translate the distant painted scenery at the back of the file.
    internal int Planted;
    void PlantSand(Model m){
        var origin=SceneryPivot(m.Member.Leaf);
        var graph=m.Original.Distinct().ToDictionary(v=>v,v=>new List<V>());
        foreach(var t in m.Faces)for(int i=0;i<3;i++){
            V a=m.Original[t[i]],b=m.Original[t[(i+1)%3]];
            graph[a].Add(b);graph[b].Add(a);
        }
        var delta=new Dictionary<V,float>();
        foreach(var start in m.Original){
            if(delta.ContainsKey(start))continue;
            var group=new List<V>{start};delta.Add(start,0);
            for(int k=0;k<group.Count;k++)foreach(var p in graph[group[k]]){
                if(delta.ContainsKey(p))continue;
                group.Add(p);delta.Add(p,0);
            }
            float baseY=group.Min(p=>p.Y);
            var roots=group.Where(p=>p.Y<baseY+25).ToArray();
            V center=roots.Aggregate(new V(),(a,b)=>a+b)*(1f/roots.Length)+origin;
            var r=Floor.At(center);
            if(r.Outside>330 || center.Y-r.Y>140 || center.Y-r.Y< -210)continue;
            foreach(var p in group)delta[p]=r.Delta;
            Planted++;
        }
        Bin.Check(Planted>140,"Unexpected Dunes ground cover");
        for(int i=0;i<m.Points.Length;i++)m.Points[i].Y+=delta[m.Original[i]];
        var encoded=FieldStreams.EncodeModel(m,levelRoom:true,areaSet:true);
        Scenery.Add(new Model(encoded,m.Member));
    }
}
}
