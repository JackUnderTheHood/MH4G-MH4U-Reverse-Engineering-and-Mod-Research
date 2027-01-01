using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Static room-space layers only. Instanced actors and sky domes with
    // independent origins must never inherit a coincidental world-space hit.
    internal static string[] Followers(int code){
        switch(code){
            case 505:return new[]{"-a03"};
            case 203:case 1503:return new[]{"-c00","-sky00"};
            case 204:case 1504:return new[]{"_kuro01"};
            case 208:case 1508:return new[]{"-c00","-nolight"};
            case 209:case 1509:return new[]{"-ko","-kuro"};
            case 1702:case 1802:return new[]{"-c01","-c02"};
            case 1705:case 1805:return new[]{"-c00"};
            case 1803:return new[]{"-c03","-c04"};
            default:return new string[0];
        }
    }
    internal static bool IsFollower(string leaf){
        return AreaCatalog.Codes.Any(i=>Followers(i).Any(f=>leaf==AreaCatalog.Name(i/100,i%100)+"d"+f));
    }
    internal readonly List<Model> Scenery=new List<Model>();
    internal int SharedVertices;
    void FitScenery(){
        Scenery.Clear();SharedVertices=0;
        var arc=World.Visual;
        foreach(string suffix in Followers(Code)){
            var e=arc.Find(Entry.MOD,Name+"d"+suffix);
            Bin.Check(e!=null,"Missing static side mesh in "+Name);
            var m=new Model(arc.Raw(e),e);
            Bin.Check(Bin.I(m.Bytes,32)==1,"Unexpected switch in "+e.Leaf);
            Scenery.Add(m);
        }
        if(Scenery.Count==0)return;
        if(Code==505){MountSide();return;}
        Model plants=null;
        if(Dunes && Number==2){plants=Scenery[1];Scenery.RemoveAt(1);Planted=0;}
        var seams=new Dictionary<V,float>();
        for(int i=0;i<Model.Points.Length;i++)seams[Model.Original[i]]=Model.Points[i].Y;
        if(plants!=null)RuinSeams(seams);
        if(Code==1509){
            // The remote backdrop stays fixed where it meets the outer rim.
            var e=arc.Find(Entry.MOD,Name+"d-enkei");
            foreach(V v in new Model(arc.Raw(e),e).Original)if(!seams.ContainsKey(v))seams.Add(v,v.Y);
        }
        var p=Scenery.SelectMany(m=>m.Original).Distinct().ToArray();
        var ids=Enumerable.Range(0,p.Length).ToDictionary(i=>p[i]);
        var faces=new List<Tri>();
        foreach(var m in Scenery){
            int count=m.Original.Count(v=>seams.ContainsKey(v));
            Bin.Check(count>=10,"Insufficient shared positions for "+m.Member.Leaf);
            SharedVertices+=count;
            var remap=m.Original.Select(v=>ids[v]).ToArray();
            foreach(var t in m.Faces)faces.Add(new Tri(remap[t.A],remap[t.B],remap[t.C],0));
        }
        var mesh=new Mesh{Original=p,Faces=faces.ToArray()};mesh.Reset();
        // Minimize relative displacement along the original welded edges.
        // Distant scenery fades to its original position. Components without
        // a seam stay still even if their projection crosses the playfield.
        var graph=p.Select(q=>new HashSet<int>()).ToArray();
        foreach(var t in mesh.Faces)for(int j=0;j<3;j++){
            int a=t[j],b=t[(j+1)%3];
            if(a==b)continue;
            graph[a].Add(b);graph[b].Add(a);
        }
        var fixedY=new HashSet<V>();
        var shift=new double[p.Length];var weights=new double[p.Length][];
        var neighbors=graph.Select(set=>set.OrderBy(i=>i).ToArray()).ToArray();
        var free=new List<int>();
        for(int i=0;i<p.Length;i++){
            float y;
            if(seams.TryGetValue(p[i],out y)){
                fixedY.Add(p[i]);mesh.Points[i].Y=y;shift[i]=y-p[i].Y;continue;
            }
            if(p[i].Length>=14500 || neighbors[i].Length==0){fixedY.Add(p[i]);continue;}
            var w=neighbors[i].Select(j=>1.0/Math.Max(12,(p[i]-p[j]).Length)).ToArray();
            double sum=w.Sum()+.000025;
            weights[i]=w.Select(v=>v/sum).ToArray();free.Add(i);
        }
        for(int iter=0;iter<160;iter++){
            double worst=0;
            foreach(int i in free){
                double value=0;
                for(int k=0;k<weights[i].Length;k++)value+=weights[i][k]*shift[neighbors[i][k]];
                worst=Math.Max(worst,Math.Abs(value-shift[i]));
                shift[i]=value;
            }
            if(worst<.0001)break;
        }
        foreach(int i in free)mesh.Points[i].Y+=(float)shift[i];
        LevelDesign.KeepFacing(mesh,margin:.001,fitted:fixedY);
        if(plants!=null)PlaceRubble(mesh,graph,fixedY);
        for(int k=0;k<Scenery.Count;k++){
            var m=Scenery[k];
            for(int i=0;i<m.Points.Length;i++)m.Points[i]=mesh.Points[ids[m.Original[i]]];
            var encoded=FieldStreams.EncodeModel(m,levelRoom:true,areaSet:true);
            Scenery[k]=new Model(encoded,m.Member);
        }
        if(plants!=null)PlantSand(plants);
    }
}
}
