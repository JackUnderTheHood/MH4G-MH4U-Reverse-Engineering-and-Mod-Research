using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Test connected strips, not individual cap triangles. This keeps
    // both triangles of a link under one decision at a change of grade.
    static V Column(V p){return new V((float)Math.Round(p.X),0,(float)Math.Round(p.Z));}
    static IEnumerable<List<int>> WallBands(Collision c) {
        var near=new Dictionary<V,List<int>>();
        var faces=new List<int>();
        for(int i=0;i<c.Faces.Length;i++)if(c.Role(c.Faces[i])==0 && StepWall(c.Kind(i))){
            faces.Add(i);
            for(int j=0;j<3;j++){
                var p=Column(c.Original[c.Faces[i][j]]);
                if(!near.ContainsKey(p))near.Add(p,new List<int>());
                near[p].Add(i);
            }
        }
        var used=new HashSet<int>();
        foreach(int i in faces)if(used.Add(i)){
            var list=new List<int>{i};
            for(int j=0;j<list.Count;j++)for(int k=0;k<3;k++)
                foreach(int f in near[Column(c.Original[c.Faces[list[j]][k]])])
                    if(used.Add(f))list.Add(f);
            yield return list;
        }
    }
    Collision ClearBands(Collision c) {
        if(Dunes)return DuneWalls(c);
        var discard=new HashSet<int>();
        bool outer=c.Member.Leaf.EndsWith("-shell");
        var hot=new List<V>();
        if(Code==1509){
            // The two switch-controlled basins also own damage faces.
            // Some wall bands end at the common edge of rock and lava.
            for(int i=0;i<Ground.Faces.Length;i++)if(Ground.Material(i)==27 && (Ground.Kind(i)==0 || Ground.Kind(i)==4))
                for(int j=0;j<3;j++)hot.Add(Ground.Original[Ground.Faces[i][j]]);
        }
        foreach(var group in WallBands(c)){
            var nodes=group.SelectMany(i=>new[]{c.Faces[i].A,c.Faces[i].B,c.Faces[i].C}).Distinct().ToArray();
            float low=nodes.Min(i=>c.Original[i].Y),north=nodes.Min(i=>c.Original[i].Z);
            if(Number==1 || Number==5 || Number==6 || (Number==4 && low<0) ||
                (Number==7 && north> -900) || (Number==8 && nodes.Any(i=>c.Original[i].X>800)) ||
                (Code==209 && group.Count==112 && nodes.All(i=>c.Original[i].X<0)))
                discard.UnionWith(group);
            if(Code==1509){
                var dry=new HashSet<int>(nodes.Where(i=>{
                    V p=c.Original[i];
                    return retired.Min(q=>p.DistanceXZ(q))<hot.Min(q=>p.DistanceXZ(q));
                }));
                foreach(int i in group)if(Enumerable.Range(0,3).Any(j=>dry.Contains(c.Faces[i][j])))discard.Add(i);
            }
        }
        int expect=Number==1?68:Number==4?72:Number==5?(outer?54:60):Number==6?110:
            Number==7?(outer?52:96):Number==8?(Stage==15?79:76):Code==209?112:Code==1509?(outer?138:217):0;
        Bin.Check(discard.Count==expect,"Unexpected wall bands in "+c.Member.Leaf+" ("+discard.Count+" / "+expect+")");
        RetiredWalls+=discard.Count;
        return c.WithoutWalls(discard);
    }
    float WallHeight(V p,bool step) {
        if(step && steps.Count>0){
            var pair=steps.OrderBy(v=>p.DistanceXZ(Ground.Original[v[0]])).First();
            V a=Ground.Original[pair[0]],b=Ground.Original[pair[1]];
            if(p.DistanceXZ(a)<(Number==9?440:210)){
                float baseY=Ground.Points[pair[0]].Y,top=Ground.Points[pair[1]].Y;
                if(p.Y<=a.Y)return baseY+(p.Y-a.Y);
                if(p.Y>=b.Y)return top+(p.Y-b.Y);
                return baseY+(top-baseY)*((p.Y-a.Y)/(b.Y-a.Y));
            }
        }
        float target;
        if(tied.TryGetValue(p,out target))return target;
        var r=Floor.At(p);
        return p.Y+Drift(p,r,true);
    }
}
}
