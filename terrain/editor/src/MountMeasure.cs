using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Measure the projection onto XZ. A steep wall does not increase
    // the usable floor. Reuse the same boundaries for both versions.
    internal sealed class MountFootprint {
        internal double Lower,Upper,OldLower,OldUpper;
        internal string Text(int room){
            if(room==3)return String.Format("Lower {0:F2}%    Upper {1:F2}%",
                100*Lower/(Lower+Upper),100*Upper/(Lower+Upper));
            return String.Format("Step footprint   {0:F2}% of original",100*Upper/OldUpper);
        }
        internal object Report(int room){
            return new{surface=room==3?"Combat floor inside the three ground entries":"Main bank west of X 2850",
                units="horizontal game units squared",originalLower=OldLower,originalUpper=OldUpper,lower=Lower,upper=Upper};
        }
    }
    static List<V> ClipBank(List<V> vertices,V origin,V axis){
        if(vertices.Count==0)return vertices;
        var kept=new List<V>();
        V a=vertices[vertices.Count-1];
        float x=(a-origin).Dot(axis);
        foreach(V b in vertices){
            float y=(b-origin).Dot(axis);
            if((x>=0)!=(y>=0))kept.Add(a+(b-a)*(x/(x-y)));
            if(y>=0)kept.Add(b);
            a=b;x=y;
        }
        return kept;
    }
    internal MountFootprint Footprint {get;private set;}
    void MeasureMount(){
        var cuts=new List<V[]>();
        if(Number==3){
            foreach(var gate in Gates.Where(g=>!g.Arrival && g.Peer!=4)){
                V entry=Gates.Single(g=>g.Arrival && g.Peer==gate.Peer && g.Tag==gate.Tag).Position;
                V direction=entry-gate.Position;direction.Y=0;
                cuts.Add(new[]{entry,direction.Unit});
            }
            Bin.Check(cuts.Count==3,"Unexpected Mount lanes");
        }else cuts.Add(new[]{new V(2850,0,0),new V(-1,0,0)});
        var m=new MountFootprint();
        foreach(int i in Floor.SourceFaces){
            int zone=Zone(Ground,i);
            if(zone>5)continue;
            Tri f=Ground.Faces[i];
            foreach(bool source in new[]{true,false}){
                V[] v=source?Ground.Original:Ground.Points;
                var face=new List<V>{v[f.A],v[f.B],v[f.C]};
                foreach(var cut in cuts)face=ClipBank(face,cut[0],cut[1]);
                double area=0;
                for(int j=2;j<face.Count;j++){
                    V a=face[j-1]-face[0],b=face[j]-face[0];
                    area+=.5*((double)a.Z*b.X-(double)a.X*b.Z);
                }
                if(Number==3?zone<5:zone==1){
                    if(source)m.OldLower+=area;else m.Lower+=area;
                }else{
                    if(source)m.OldUpper+=area;else m.Upper+=area;
                }
            }
        }
        double fraction=Number==3?m.Lower/(m.Lower+m.Upper):m.Upper/m.OldUpper;
        Bin.Check(Math.Abs(fraction-.5)<.0002,"Mount footprint changed");
        Footprint=m;
    }
    internal V MountGatePoint(Landing row){
        if(row.Arrival)return Routes[row];
        V p=MountThreshold(row);
        p.Y=Routes[row].Y;
        return p;
    }
}
}
