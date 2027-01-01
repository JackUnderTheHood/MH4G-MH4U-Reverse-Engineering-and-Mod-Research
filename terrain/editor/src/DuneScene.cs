using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    bool DuneVisualFixed(V p,string texture){
        if(Number==7){
            if(p.Y< -880 || p.Y>385 || Math.Abs(p.X+370)>2380 || Math.Abs(p.Z-2310)>2430)return true;
            return Cover.At(p).Outside>5;
        }
        return texture.Contains("enkei") || texture.Contains("sky") ||
            Math.Abs(p.X)>19500 || Math.Abs(p.Z)>19500 || Math.Abs(p.Y)>10600;
    }
    float DuneGrade(V p,AreaSurface.Sample r,bool receive){
        if(Number==7)return TrackedY(p,Cover.At(p).Y)+(p.Y-Cover.At(p).Y)*.003f;
        float delta=Drift(p,r);
        if(!receive || r.Outside>190)return p.Y+delta;
        float dy=p.Y-r.Y,limit=Number==2?155:100;
        float mix=Fade((limit-Math.Abs(dy))/65)*Fade((167-r.Outside)/115);
        if(mix==0)return p.Y+delta;
        float to=r.Target+.002f*(p.Y-Reference.Y);
        if(Math.Abs(dy)>10 && Number!=2)to+=Math.Sign(dy)*Math.Min(15,Math.Abs(dy)*.16f);
        return p.Y+delta+(to-p.Y-delta)*mix;
    }
    void PalmTrees(Model m,HashSet<V> locked){
        var d=m.Bytes;
        int groups=Bin.I(d,52);
        int rows=Bin.I(d,32);
        Bin.Check(rows==(Stage==17?8:6),"Unexpected palm count");
        for(int k=1;k<rows;k++){
            int mask=Bin.I(d,128+32*k);
            var vertices=new List<int>();
            for(int j=0;j<m.Groups.Length;j++)if((Bin.I(d,groups+48*j+4)&4095)==mask){
                var b=m.Groups[j];
                vertices.AddRange(Enumerable.Range(b.Start,b.Count));
            }
            float y=vertices.Min(i=>m.Original[i].Y);
            var roots=vertices.Where(i=>m.Original[i].Y<y+40).ToArray();
            var p=roots.Aggregate(new V(),(q,i)=>q+m.Original[i])*(1f/roots.Length);
            float shift=Floor.At(p).Delta;
            foreach(int i in vertices){
                m.Points[i].Y=m.Original[i].Y+shift;
                locked.Add(m.Original[i]);
            }
        }
    }
}
}
