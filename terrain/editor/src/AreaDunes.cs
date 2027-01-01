using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal bool Dunes {get{return Stage==17 || Stage==18;}}
    internal AreaSurface Cover;
    static V DunePin(int n){
        switch(n){
        case 2:return new V(1371,-556,1260);
        case 3:return new V(-159,-146,-466);
        case 4:return new V(-399,138,819);
        case 5:return new V(-2503,362,-888);
        case 7:return new V(-2354,-54,2050);
        case 10:return new V(-3197,458,111);
        default:throw new InvalidOperationException();
        }
    }
    static bool SandBed(Collision c,int i){
        return (c.Kind(i)==0 || c.Kind(i)==4) && Zone(c,i)>0;
    }
    // Main ground and portal approaches share a target. Blend back only
    // over the exterior dune band. Exclude the open edges of interior lips.
    void SetBasin(){
        var g=Ground;
        var rim=Floor.Exterior();
        var exits=Gates.Where(t=>t.Arrival).Select(t=>t.Position).Concat(
            Gates.Where(t=>!t.Arrival).Select(t=>Threshold(t))).ToArray();
        foreach(int i in Floor.Nodes){
            V p=g.Original[i];
            float d=rim.Min(s=>EdgeDistance(p,g.Original[s[0]],g.Original[s[1]]));
            float flat=Math.Max(Fade((d-260)/1210),Fade((2080-exits.Min(e=>e.DistanceXZ(p)))/1040));
            if(flat==1){g.Points[i].Y=Datum;continue;}
            // Remove the regional grade before restoring the local ridge.
            // Retaining the full height differential here would create an
            // abrupt 2,700-unit drop where the open basin meets the rim.
            double sum=0,count=0;
            foreach(int k in Floor.Nodes){
                V q=g.Original[k];double dist=p.DistanceXZ(q);
                double w=1/(1+(dist*dist)/(1550*1550));w*=w;
                sum+=w*q.Y;count+=w;
            }
            float contour=p.Y-(float)(sum/count);
            g.Points[i].Y=Datum+contour*(1-flat);
        }
    }
    static float EdgeDistance(V p,V a,V b){
        V v=b-a;v.Y=0;
        float t=Math.Min(1,Math.Max(0,(p-a).Dot(v)/Math.Max(.001f,v.Dot(v))));
        return (a+v*t).DistanceXZ(p);
    }
    // Use the unbroken daytime cover, in its SDL coordinate system. Its
    // center does not equal the pull target from the SAI table.
    void FitSandBowl(){
        var day=AreaCatalog.DayReference(Input);
        Entry sheet=day.Find(Entry.SBC,"m17a07d-a-g00-s00");
        var cover=Collision.InspectField(day.Raw(sheet),sheet);
        V shift=V.Read(day.Raw(day.Find(SceneTracks,"m17a07d-s00")),2416);
        Bin.Check(shift.Equals(new V(-370,0,2310)) && cover.Parts==1 && cover.Points.Length==81 &&
            cover.Faces.Length==132,"Unknown daytime sand sheet");
        for(int j=0;j<cover.Original.Length;j++)cover.Original[j]+=shift;
        cover.Reset();
        Cover=new AreaSurface(cover,i=>true,3);
        var g=Ground;
        var flow=new HashSet<int>();
        foreach(int i in Floor.SourceFaces.Where(i=>Zone(g,i)>=20))
            for(int j=0;j<3;j++)flow.Add(g.Faces[i][j]);
        Bin.Check(flow.Count==136,"Unexpected night pit footprint");
        foreach(int j in Floor.Nodes){
            V p=g.Original[j];
            var r=Cover.At(p);
            if(!flow.Contains(j) && (r.Outside>.01 || p.Y>350))continue;
            Bin.Check(r.Outside<2,"Unmatched night rim at "+p);
            g.Points[j].Y=TrackedY(p,r.Y);
        }
    }
    static float TrackedY(V p,float y){return Math.Abs(y-p.Y)<.01f?p.Y:y;}

    void SetDesert(int trim){
        var g=Ground;
        Floor=new AreaSurface(g,i=>SandBed(g,i) && !(Number==2 && FieldLayout.Slot(g,i)==13) &&
            !(Code==1803 && FieldLayout.Slot(g,i)==0));
        Reference=DunePin(Number);
        var r=Floor.At(Reference);
        Bin.Check(r.Outside<.01 && Math.Abs(r.Y-Reference.Y)<2,"Unexpected Dunes reference in "+Name);
        Reference.Y=r.Y;
        Datum=r.Y+trim;
        var stations=Floor.Nodes.GroupBy(i=>Column(g.Original[i]))
            .Select(col=>col.OrderBy(i=>g.Original[i].Y).ToArray())
            .Where(col=>col.Length>1 && g.Original[col.Last()].Y-g.Original[col.First()].Y>1)
            .Select(col=>new[]{col.First(),col.Last()}).ToArray();
        if(Number==2){
            SetBasin();
            FitRim(Stage==17?Model:AreaCatalog.DayBasin(Input));
        }
        if(Number==3){
            // Two native ledges in daylight and a longer, different coast
            // after dark. Retain each local lip height and approach.
            Datum=-146+trim;
            foreach(int i in Floor.Nodes)g.Points[i].Y=Datum;
            DuneLips(stations,1);
        }
        if(Number==4){
            var high=new HashSet<int>();
            foreach(int face in Floor.SourceFaces.Where(i=>Zone(g,i)>=5))
                for(int k=0;k<3;k++)high.Add(g.Faces[face][k]);
            LevelShelves(stations,high);
        }
        if(Number==5){
            // Anchor the nest, shorten the vertical run toward the entrance.
            Datum=-500+trim;
            foreach(int i in Floor.Nodes)g.Points[i].Y=Datum+.29f*(g.Original[i].Y+500);
            DuneLips(stations,.71f);
        }
        if(Number==7)FitSandBowl();
        foreach(var pair in stations){
            int a=pair[0],b=pair[1];
            if(Math.Abs(g.Points[b].Y-g.Points[a].Y)<.01f){
                retired.Add(g.Original[a]);retired.Add(g.Original[b]);
            }else if(Number==10 || (Number==4 && g.Original[a].Z< -840) ||
                     g.Original[b].Y-g.Original[a].Y>290)cliffs.Add(pair);
            else steps.Add(pair);
        }
        foreach(int i in Floor.Nodes)tied[g.Original[i]]=g.Points[i].Y;
        if(Number==10){WidenValley();return;}
        if(Number==5)ReadDunePieces();
        FitLayers();
        if(Number==5)MoveDunePieces();
    }

    // Keep the local profile on each lip, then taper its back into
    // the new grade along triangles on that side of the step only.
    void DuneLips(int[][] pairs,float amount){
        var g=Ground;
        var seed=new Dictionary<int,float>();
        foreach(var pair in pairs){
            seed[pair[0]]=0;
            seed[pair[1]]=amount*(g.Original[pair[1]].Y-g.Original[pair[0]].Y);
        }
        var values=new Dictionary<int,float>(seed);
        var queue=new Queue<int>(seed.Keys);
        while(queue.Count!=0){
            int j=queue.Dequeue();
            foreach(int i in Floor.Neighbors[j]){
                if(seed.ContainsKey(i))continue;
                float v=values[j]-.27f*g.Original[i].DistanceXZ(g.Original[j]);
                if(v>0 && (!values.ContainsKey(i) || values[i]<v)){values[i]=v;queue.Enqueue(i);}
            }
        }
        foreach(var v in values)g.Points[v.Key].Y+=v.Value;
    }
}
}
