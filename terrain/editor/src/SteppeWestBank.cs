using System;
using System.Collections.Generic;

namespace Terrain {
sealed partial class LevelDesign {
    // Read the original grade on the playable side of the southern W00 boundary.
    // Horizontal stations keep the outer bank independent of the exit axis.
    void DressWestBank(Model m){
        Bin.Check(Plan.Number==4 && m.Groups[13].Count==528 && m.Groups[40].Count==132 &&
            m.Member.Leaf=="m01a04d" && m.Groups[0].Count==175 && m.Groups[22].Count==94 && m.Groups[41].Count==60,"Unknown Area 04 bank");
        var x=new float[]{-5300,-4500,-3800,-3300,-2800,-2300,-1800,-1400,-1050};
        var z=new float[]{1800,1680,1580,1700,1690,1700,1770,2030,2110};
        var lift=new float[x.Length];
        for(int j=0;j<x.Length;j++){
            var probe=new V(x[j],WestDatum(new V(x[j],0,z[j])),z[j]);
            lift[j]=BasinY-Support(Plan.World.Ground,probe);
            Bin.Check(lift[j]>0 && lift[j]<1600,"Unexpected bank support");
        }
        var heights=new Dictionary<V,float>();
        // Fit the rock and soil together. The previously clipped sharp stones
        // remain low near the player, and the slope resumes behind them.
        foreach(int j in new[]{22,37,39,40,41}){
            var part=m.Groups[j];
            for(int i=part.Start;i<part.Start+part.Count;i++){
                V p=m.Original[i];
                float weight=Window(p.X,-5400,-3800,-1740,-940)*
                    Window(p.Z,2185,3020,4130,6600)*Blend((3100-p.Y)/1050);
                float bank=Window(p.X,-2850,-2050,-855,-370)*Window(p.Z,2185,2293,3300,4440);
                if(bank>0)weight=Math.Max(weight,bank);
                // Keep the near W00 lip flush. This row also shares vertices
                // with the long slope triangles at the east end of the log.
                if(p.Z<2450 && (p.X> -1820 || (p.X< -2860 && p.X> -3410)))continue;
                if(weight<=0)continue;
                float y=m.Points[i].Y;
                float target=p.Y+(1-bank)*Along(p.X,x,lift)+bank*lift[7];
                heights[p]=y+weight*(target-y);
            }
        }
        // These two complete islands are disconnected from the road. Carry
        // the high outcrop with the bank. Finish clipping the thin shard on
        // the near side with the existing roadside compression factor.
        for(int i=0;i<m.Groups[0].Count;i++){
            V p=m.Original[i];
            if(p.X> -2150 && p.Z>2260)heights[p]=p.Y+lift[7];
            else if(p.X> -3450 && p.X< -3015)heights[p]=BasinY+.003f*(p.Y-BasinY);
        }
        var keep=new HashSet<V>(m.Original);
        for(int i=0;i<m.Points.Length;i++){
            V p=m.Original[i];float target;
            if(!heights.TryGetValue(p,out target))continue;
            keep.Remove(p);
            m.Points[i].Y=target;
        }
        KeepFacing(m,null,null,.0015,keep);
        SeatFallenTree(m);
    }
    // Seat the tree at its original soil contacts. One rigid translation
    // retains the silhouette and keeps every root embedded in the bank.
    static void SeatFallenTree(Model m){
        var wood=m.Groups[13];
        var anchors=new HashSet<V>();
        float shift=float.PositiveInfinity;
        for(int i=wood.Start;i<wood.Start+wood.Count;i++){
            V p=m.Original[i];
            if(p.Z<2800 || p.Y>500 || anchors.Contains(p))continue;
            foreach(var t in m.Faces){
                if(t.Part!=40 && t.Part!=39)continue;
                V weights;
                if(!t.Project(m.Original,p,out weights))continue;
                float y=t.Y(m.Original,weights);
                if(y<p.Y || y-p.Y>150)continue;
                anchors.Add(p);
                shift=Math.Min(shift,t.Y(m.Points,weights)-y);
            }
        }
        Bin.Check(anchors.Count==5 && shift>0 && shift<500,"Unexpected fallen tree contacts");
        for(int i=wood.Start;i<wood.Start+wood.Count;i++)m.Points[i].Y=m.Original[i].Y+shift;
    }
}
}
