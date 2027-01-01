using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// A permanent native earthwork in Area 07. The southern toe and the eastern
// apron run into the existing ground. The north end stops under the high
// terrace, leaving the original northern climbing wall exposed.
sealed class Causeway {
    public readonly V[] Points;
    public readonly Tri[] Faces;
    public const int Host=4;
    // North to south, X increases across each row. The shoulders reach
    // behind the existing lateral boundaries. Only the middle is a route.
    static readonly int[] across={-2990,-1970,-1040,-520,320,970,1550,2100,2470,2650,2940};
    // Retain the first field recipe so reopening it preserves the original route.
    static readonly int[][] initialRows={
        new[]{-2860, 4890,5410,5500,5500,5510,5460,5360,5110,4930,4630,4520},
        new[]{-2030, 4880,5450,5480,5480,5490,5460,5380,5300,5050,4760,4550},
        new[]{-1080, 4860,5420,5440,5440,5450,5440,5400,5360,5315,5130,4850},
        new[]{ -620, 5160,5410,5430,5430,5440,5430,5400,5360,5335,5250,5100},
        new[]{  120, 5310,5400,5390,5400,5410,5400,5380,5350,5330,5250,5090},
        new[]{  450, 5400,5430,5290,5259,5260,5260,5330,5410,5390,5360,5130},
        new[]{ 1000, 5380,5350,4983,4951,4950,4960,5220,5450,5440,5320,5100},
        new[]{ 1760, 4820,4860,4555,4541,4540,4540,5160,5430,5390,5220,5010},
        new[]{ 2640, 4120,4210,4058,4060,4060,4060,4420,4780,4770,4660,4410},
        new[]{ 3480, 3480,3770,3584,3588,3597,3595,3760,3940,3980,3950,3820},
        new[]{ 4490, 2510,3150,3014,3018,3027,3025,3100,3210,3300,3270,3080},
        new[]{ 5030, 2140,2870,2708,2714,2739,2830,2840,2870,2800,2710,2600},
        new[]{ 5780, 1810,2197,2267,2316,2330,2420,2400,2300,2160,1920,1750},
        new[]{ 6400, 1650,1834,1933,1968,2019,2080,2030,1970,1880,1750,1660},
        new[]{ 6840, 1640,1777,1773,1676,1650,1650,1610,1610,1610,1610,1610}
    };
    // Integer heights fitted to the original 165 positions in XZ. The new
    // shoulders smooth the folds and cover the overlapping local ground.
    static readonly int[][] smoothRows={
        new[]{-2860, 5248,5438,5495,5500,5503,5454,5355,5143,4890,4738,4500},
        new[]{-2030, 5320,5470,5480,5480,5490,5471,5449,5344,5146,4994,4749},
        new[]{-1080, 5257,5452,5447,5449,5452,5460,5504,5513,5426,5273,5034},
        new[]{-620, 5399,5496,5436,5438,5432,5442,5485,5470,5361,5261,5100},
        new[]{120, 5489,5545,5349,5346,5330,5384,5456,5454,5353,5255,5090},
        new[]{450, 5467,5480,5265,5231,5208,5301,5441,5505,5414,5335,5130},
        new[]{1000, 5328,5266,4979,4957,4917,5044,5313,5501,5438,5343,5137},
        new[]{1760, 4825,4834,4551,4540,4584,4642,4941,5254,5263,5189,5018},
        new[]{2640, 4149,4209,4055,4050,4102,4150,4387,4641,4733,4704,4563},
        new[]{3480, 3562,3684,3582,3584,3630,3678,3810,3995,4046,4034,3941},
        new[]{4490, 2928,3132,3014,3031,3062,3111,3136,3189,3209,3195,3130},
        new[]{5030, 2478,2835,2712,2735,2760,2812,2801,2781,2752,2727,2667},
        new[]{5780, 1864,2198,2269,2317,2344,2392,2348,2262,2184,2145,2067},
        new[]{6400, 1659,1836,1933,1968,2019,2031,1992,1922,1854,1821,1758},
        new[]{6840, 1614,1777,1773,1676,1650,1645,1729,1681,1645,1624,1600}
    };
    static readonly int[] toe={6500,6505,6680,6920,7060,7080,6840,6840,6840,6840,6840};
    // Bend the downhill end around the Area 04 arrival. These offsets
    // reduce the cross-slope on approach to the old southern wall.
    static V Point(int[] row,int j) {
        int x=across[j],z=row[0];
        if(z>=5780 && j==1)x=-2160;
        if(j==2){
            if(z==5030)x=-955;
            if(z==5780)x=-1260;
            if(z==6400)x=-1150;
            if(z==6840)x=-1190;
        }
        if(z==5780 && j==1)z=5750;
        if(z==6840)z=toe[j];
        return new V(x,row[j+1],z);
    }
    public Causeway(bool initial=false) {
        var rows=initial?initialRows:smoothRows;
        int n=across.Length;
        var v=new List<V>();var t=new List<Tri>();
        foreach(var r in rows)for(int j=0;j<n;j++) {
            int i=v.Count;
            v.Add(Point(r,j));
            if(i>=n && j>0) {
                t.Add(new Tri(i-1-n,i-1,i,Host));
                t.Add(new Tri(i,i-n,i-1-n,Host));
            }
        }
        Points=v.ToArray();Faces=t.ToArray();
        Bin.Check(Faces.All(q=>q.Cross(Points).Y>0),"Invalid ramp winding");
        if(!initial)CheckBends();
    }
    void CheckBends(){
        var edges=new Dictionary<int,V>();
        int shared=0;
        foreach(var t in Faces){
            var normal=t.Cross(Points).Unit;
            for(int j=0;j<3;j++){
                int a=t[j],b=t[(j+1)%3];
                V other;
                if(edges.TryGetValue(b*Points.Length+a,out other)){
                    Bin.Check(normal.Dot(other)>Math.Cos(Math.PI/9),"Sharp approach edge");
                    shared++;
                }
                edges.Add(a*Points.Length+b,normal);
            }
        }
        Bin.Check(shared==396,"Unexpected approach connectivity");
    }
    public static bool IsCap(Collision mesh,int index) {
        var q=mesh.Original[index];
        if(q.X<2390 || q.X>2800 || q.Z< -890 || q.Z>360 || q.Y<5350 || q.Y>5450)return false;
        bool shell=mesh.Member.Leaf=="m01a07d-a-w00-shell";
        if(!shell && mesh.Member.Leaf!="m01a07d-a-w00")return false;
        for(int i=0;i<mesh.Faces.Length;i++){
            var t=mesh.Faces[i];
            if(t.A!=index && t.B!=index && t.C!=index)continue;
            if(FieldLayout.Slot(mesh,i)!=(shell?1:22))return false;
        }
        return true;
    }
    public static void SetCap(Collision w) {
        int count=0;
        for(int k=0;k<w.Points.Length;k++)if(IsCap(w,k)) {
            w.Points[k].Y=w.Original[k].Y-155;count++;
        }
        Bin.Check(count==(w.Member.Leaf.EndsWith("-shell")?7:9),"Unexpected east lip on "+w.Member.Leaf);
    }
}
}
