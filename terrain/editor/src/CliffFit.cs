using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class LevelDesign {
    internal static float MeadowBed(V p) {return LowEight-.0027f*p.X-.0021f*p.Z;}

    // The upper shelf has no G00 contacts between Y 2137 and 2545.
    // Distribute its new depth across the whole rock band, including
    // coincident soil, grass and moss passes. The mouth remains protected.
    static float MeadowRock(V p,float prior,int group){
        bool skin=group==12 || group==57 || group==28;
        float w=Blend((-p.Z-650)/300)*Blend((1330-p.X)/700)*Blend((p.X+3810)/820);
        if(w<=0 || p.Y>2560 || p.Y<1980)return prior;
        float bed=MeadowBed(p)+.002f*(p.Y-1010);
        float h=Math.Min(1,Math.Max(0,(p.Y-2140)/400));
        float height=bed+(2540-bed)*h+Math.Max(0,p.Y-2540);
        if(!skin)w*=Blend((p.Y-1980)/160);
        return prior+(height-prior)*w;
    }

    static void FitMoss(Model m,byte[] d){
        Bin.Check(m.Member.Leaf=="m01a08d" && m.Groups.Length==58,"Meadow wall model");
        foreach(int id in new[]{12,28,57}){
            var g=m.Groups[id];
            Bin.Check(g.Stride==28,"Wall texture layout");
            for(int i=g.Start;i<g.Start+g.Count;i++){
                V p=m.Original[i];
                if(p.Y<=2140 || p.Z> -820)continue;
                // Both wall passes run up the cliff at roughly 2.1 repeats
                // per thousand units. Add two complete periods at the crown.
                float lift=(m.Points[i].Y-MeadowBed(p)-.002f*(p.Y-1010))-(p.Y-2140);
                float tile=Math.Max(0,Math.Min(2,2*lift/(2540-MeadowBed(p)-403.06f)));
                if(p.Y>=2540)tile=2;
                // Break up the parallel moss bands. Shared positions on
                // neighbouring passes receive identical offsets. Both
                // borders keep their original periodic coordinates.
                if(p.Y<2540 && tile>0){
                    double t=(p.Y-2140)/400;
                    double band=Math.Sin(Math.PI*t);
                    double along=(p.X-p.Z)*.0021;
                    float turn=(float)(band*(.028*Math.Sin(7*t+along*.45)+.012*Math.Sin(11*t-along*1.4)));
                    tile+=(float)(band*(.097*Math.Cos(along*1.7+3*t)+.036*Math.Sin(along*3.7-2*t)));
                    Bin.Set(d,m.Offset[i]+16,m.UV[i].X+turn);
                }
                Bin.Set(d,m.Offset[i]+20,m.UV[i].Y+tile);
            }
        }
    }
}
}
