using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// The lower shelves in Area 07 overlap in projection. Its central section
// also has a hole when the detached platform is absent. Make a single
// triangulation from shoulder to shoulder, including the east branch.
// Coordinates follow the outer wall sections. They use the game's units.
sealed partial class LevelFloor {
    public const float Y=8000;
    public const float EastLift=Y-5115;
    public readonly V[] Points;
    public readonly Tri[] Faces;
    public readonly int[] Slots;
    public readonly int InteriorEdges;
    public readonly double Area;
    // Z, west shoulder, east shoulder and optional outer edge of the 08 apron.
    static readonly int[][] rows={
        new[]{-9560,-1090,1580}, new[]{-8930,-1330,1610}, new[]{-8320,-1580,1520},
        new[]{-7790,-1880,1440}, new[]{-7310,-2210,1380}, new[]{-6700,-2720,1630},
        new[]{-6070,-3080,1790}, new[]{-5510,-3270,1960}, new[]{-4900,-3230,2160},
        new[]{-4400,-3460,2280}, new[]{-3900,-3490,2380}, new[]{-3270,-3440,2440},
        new[]{-2670,-3380,2550}, new[]{-2110,-3250,2680,6290},
        new[]{-1640,-3220,2750,6390}, new[]{-1100,-3190,2750,6350},
        new[]{-610,-3130,2860,6040}, new[]{-170,-3110,3030,5660},
        new[]{310,-3110,3070,5270}, new[]{780,-3120,3020,4950},
        new[]{1250,-3050,2890,4470}, new[]{1770,-3030,2800,4010},
        new[]{2300,-2960,2750,3740}, new[]{2830,-2940,3170}, new[]{3370,-2880,3100},
        new[]{3930,-2810,3150}, new[]{4500,-2780,2950}, new[]{4970,-2660,2660},
        new[]{5350,-2620,2390}, new[]{5740,-2690,1880}, new[]{6200,-3190,1250},
        new[]{6690,-3520,850}, new[]{7130,-3820,300}, new[]{7470,-3830,-310},
        new[]{7780,-3800,-1220}, new[]{8150,-3510,-2170}
    };
    public LevelFloor(int columns=11,int wing=5) {
        var v=new List<V>();var faces=new List<Tri>();var slots=new List<int>();
        int last=-1,oldCount=0;
        foreach(var row in rows) {
            int first=v.Count;
            int count=columns+(row.Length==4?wing:0);
            for(int j=0;j<=count;j++){
                float x=j<=columns?row[1]+(row[2]-row[1])*(float)j/columns:
                    row[2]+(row[3]-row[2])*(float)(j-columns)/wing;
                int at=v.Count;
                v.Add(new V(x,Y,row[0]));
                if(j==0 || last<0 || j>oldCount)continue;
                int a=last+j-1,b=at-1,c=at,d=last+j;
                if((v[a]-v[c]).Length<=(v[b]-v[d]).Length){
                    faces.Add(new Tri(a,b,c,Causeway.Host));
                    faces.Add(new Tri(c,d,a,Causeway.Host));
                }else{
                    faces.Add(new Tri(a,b,d,Causeway.Host));
                    faces.Add(new Tri(b,c,d,Causeway.Host));
                }
            }
            last=first;oldCount=count;
        }
        Points=v.ToArray();Faces=faces.ToArray();
        var edges=new HashSet<int>();
        var neighbors=new Dictionary<int,List<int>>();
        foreach(var t in Faces) {
            var cross=t.Cross(Points);
            Bin.Check(cross.Y>0 && cross.X==0 && cross.Z==0,"Invalid flat floor projection");
            Area+=cross.Y*.5;
            var center=(Points[t.A]+Points[t.B]+Points[t.C])*(1f/3);
            // Ground attributes come from the corresponding original zone.
            slots.Add(center.X>2500 && center.Z<1600 && center.Z> -2050?7:
                center.Z< -1950?5:center.Z>4300?10:11);
            for(int j=0;j<3;j++){
                int a=t[j],b=t[(j+1)%3];
                Bin.Check(edges.Add(a*Points.Length+b),"Repeated directed floor edge");
                if(edges.Contains(b*Points.Length+a))InteriorEdges++;
                if(!neighbors.ContainsKey(a))neighbors[a]=new List<int>();
                neighbors[a].Add(b);
            }
        }
        Slots=slots.ToArray();
        var frontier=new List<int>{0};
        var seen=new HashSet<int>{0};
        for(int j=0;j<frontier.Count;j++)foreach(int k in neighbors[frontier[j]])if(seen.Add(k))frontier.Add(k);
        Bin.Check(seen.Count==Points.Length && Points.Length-(edges.Count-InteriorEdges)+Faces.Length==1,
            "Disconnected level floor or unintended hole");
    }
}
}
