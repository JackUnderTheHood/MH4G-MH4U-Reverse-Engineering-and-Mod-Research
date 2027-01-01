using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Full-map pointer estimates in game coordinates. One minimap pixel
    // spans about 303 units. Always intersect the selected room layer.
    static readonly V[] Pins={
        new V(),new V(950,1208,494),new V(571,-97,-1051),new V(-1850,-250,372),
        new V(2089,-42,-1964),new V(0,830,0),new V(660,73,-472),new V(167,193,536),
        new V(-1028,2650,-1911),new V(985,124,-1610),new V(1128,53,281)};
    static readonly int[][] Primary={
        null,new[]{0,1,3,4,5,6,7,8,9,10,11,12,13},new[]{1,2,4,8},
        new[]{2,4,5},new[]{5,6,7,10,13,15,30,31},new[]{0,3,4,5,6},new[]{15,17,18,19,20},
        new[]{6,7,8,9,10,11,12,13,14,15,16,17,18},
        new[]{4,5,6,7,8,9,10,11,12,16,17,18,19},new[]{2,6,12,0},
        new[]{7,8,9,11,12,13,14,15},new[]{5,6,7,8,9,10,11,12,13,14,15,16,17,18,19}};
    int Type {get{return Code==209?10:Code==208?11:Number;}}
    static int Zone(Collision c,int i){
        return c.Bytes[c.VertAt+16*c.Original.Length+32*FieldLayout.Slot(c,i)+7];
    }
    static float Fade(float x){return SeawayRoom.Fade(x);}
    readonly Dictionary<V,float> tied=new Dictionary<V,float>();
    readonly HashSet<V> protectedFloor=new HashSet<V>();
    readonly HashSet<V> retired=new HashSet<V>();
    readonly List<int[]> steps=new List<int[]>();
    readonly List<int[]> cliffs=new List<int[]>();
    internal int Kept {get{return steps.Count;}}
    internal int Climbs {get{return cliffs.Count;}}
    internal int Removed {get{return retired.Count/2;}}
    internal int RetiredWalls;
    internal V Reference;
    internal float Datum;
    internal AreaSurface Floor;
    void SetFloor(int trim){
        var g=Ground;
        Floor=new AreaSurface(g,i=>Primary[Type].Contains(FieldLayout.Slot(g,i)));
        Reference=Pins[Code==209?10:Number];
        var sample=Floor.At(Reference);
        Bin.Check(sample.Outside<.01 && Math.Abs(sample.Y-Reference.Y)<2,"Unexpected reference floor in "+Name);
        Reference.Y=sample.Y;
        Datum=sample.Y+trim;
        var zone=new int[g.Points.Length];
        var slot=new int[g.Points.Length];
        foreach(int i in Floor.SourceFaces){
            for(int k=0;k<3;k++){
                int j=g.Faces[i][k];
                zone[j]=Zone(g,i);slot[j]=FieldLayout.Slot(g,i);
                if(Code==1509 && g.Material(i)==27)protectedFloor.Add(g.Original[j]);
            }
        }
        foreach(int i in Floor.Nodes){
            V p=g.Original[i];
            float y=Datum;
            if(Number==2 || protectedFloor.Contains(p))y=p.Y;
            // The lowest dry points are the edge of a live lava bank.
            // Keep a short transition to avoid an exposed vertical crack
            // where the native visual surface uses one shared rim.
            if(Code==1509 && !protectedFloor.Contains(p) && p.Y<87)
                y=p.Y+(Datum-p.Y)*Fade((p.Y-4)/83);
            if(Number==3 && slot[i]==2)y+=100;
            if(Number==7 && zone[i]==3)y+=200;
            if(Number==8 && zone[i]==4)y+=1500;
            g.Points[i].Y=y;
        }
        var stations=Floor.Stations().ToArray();
        if(Number==1){
            LevelShelves(stations,new HashSet<int>(Floor.Nodes.Where(i=>zone[i]>1)));
        }else if(Number==8){
            ClimbBanks(stations,zone);
        }else if(Code==209){
            WestShore(stations,zone);
        }
        foreach(var pair in stations){
            int a=pair[0],b=pair[1];
            if(Code==1509 && !protectedFloor.Contains(g.Original[a]) && !protectedFloor.Contains(g.Original[b]))
                g.Points[a].Y=g.Points[b].Y=Datum;
            if(g.Original[b].Y-g.Original[a].Y>500)cliffs.Add(pair);
            else if(g.Points[b].Y-g.Points[a].Y>10)steps.Add(pair);
            else if(g.Points[a].Y==g.Points[b].Y){
                retired.Add(g.Original[a]);retired.Add(g.Original[b]);
            }
        }
        // The lower climb helper is almost vertical. Preserve a fraction
        // of a unit on its lower edge so its two faces keep their winding.
        if(Number==4)for(int j=0;j<g.Faces.Length;j++)if(g.Kind(j)==126){
            var t=g.Faces[j];
            if(Math.Abs(t.Cross(g.Original).Y)>.01f)continue;
            for(int k=0;k<3;k++){
                int i=t[k];
                if(Floor.Neighbors.ContainsKey(i))g.Points[i].Y=Datum+(g.Original[i].Y-195)*.003f;
            }
        }
        if(Number==1){
            // Resolve mismatched diagonals only on the graded approaches.
            // The level sheets and every native lip keep their exact targets.
            var fixedNodes=new HashSet<int>(stations.SelectMany(pair=>pair));
            var free=new HashSet<int>(Floor.Nodes.Where(i=>!fixedNodes.Contains(i) &&
                !g.Points[i].Equals(g.Original[i]) && g.Points[i].Y!=Datum &&
                g.Points[i].Y!=2470 && g.Points[i].Y!=3425));
            FitRim(Model,free);
        }
        foreach(int i in Floor.Nodes)tied[g.Original[i]]=g.Points[i].Y;
    }
}
}
