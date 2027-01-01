using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class SeawayRoom {
    void FinishIce(Model m,HashSet<V> locked,HashSet<V> fitted,Dictionary<V,float> changes){
        // A visual seam can be on the opposite side of the old step from
        // the projected floor. Collapse its relief in one common frame.
        // Keep a sub-unit separation between originally vertical endpoints.
        var joined=new Dictionary<V,float>();
        for(int j=0;j<m.Groups.Length;j++)if(Receiver(Number,j)){
            var g=m.Groups[j];
            for(int i=g.Start;i<g.Start+g.Count;i++){
                V p=m.Original[i];
                if(locked.Contains(p))continue;
                float border=Number==3?Math.Min(p.Z-250,3510-p.Z):
                    Math.Min(Math.Min(p.X+1920,3320-p.X),Math.Min(p.Z+1930,3580-p.Z));
                if(border<=0)continue;
                var r=SampleAt(p);
                float f=Fade(border/340)*Fade((420-Math.Abs(p.Y-r.Y))/110)*Fade((200-r.Outside)/150);
                if(f<.001)continue;
                float y=Datum+.0025f*(p.Y-(Number==3?-250:1600));
                joined[p]=m.Points[i].Y+(y-m.Points[i].Y)*f;
                if(fitted.Contains(p))changes[p]=joined[p];
            }
        }
        for(int i=0;i<m.Original.Length;i++){
            float y;
            if(joined.TryGetValue(m.Original[i],out y))m.Points[i].Y=y;
        }
        LevelDesign.KeepFacing(m,locked,margin:.0015,fitted:fitted);
        var included=new HashSet<int>(SupportFaces);
        AreaFit.FitContacts(m,new AreaSurface(Ground,included.Contains),locked,fitted,400+Number);
    }

    // Keep the 0.9.0 bed calculation for the two outer banks and both
    // one-way drops. Its solutions are separated by flat rows in Z.
    void ClearInterior(){
        var g=Ground;
        for(int i=0;i<g.Points.Length;i++){
            V p=g.Original[i];
            if(p.Y==VoidY)continue;
            if(Number==3 && (p.Z<0 || p.Z>3500))continue;
            g.Points[i].Y=Datum;
        }
        if(Number==9){
            // Keep the underside below the now continuous top. At a
            // shared vertex preserve the tie to the exact floor.
            var pinned=new HashSet<int>(Floor.Faces.SelectMany(t=>new[]{t.A,t.B,t.C}));
            for(int i=0;i<g.Faces.Length;i++)if(g.Kind(i)==254){
                for(int j=0;j<3;j++){
                    int k=g.Faces[i][j];
                    if(pinned.Contains(k))continue;
                    V p=g.Original[k];
                    g.Points[k].Y=Datum+Math.Min(-6,p.Y-Bed(p,false));
                }
            }
        }
        Pairs.RemoveAll(pair=>g.Points[pair[1]].Y==g.Points[pair[0]].Y);
        Bin.Check(Pairs.Count==(Number==3?8:0),"Unexpected retained ice steps");
        foreach(var name in new[]{"w00","w00-shell"}){
            var w=World.Layers[name];
            var retired=new HashSet<int>();
            for(int i=0;i<w.Faces.Length;i++){
                if(!AreaFit.StepWall(w.Kind(i)))continue;
                V p=w.Original[w.Faces[i].A];
                if(Number==9 || (p.Z>0 && p.Z<3500))retired.Add(i);
            }
            Bin.Check(retired.Count==(Number==3?56:96),"Unexpected ice wall groups");
            World.Layers[name]=w.WithoutWalls(retired);
        }
    }
}
}
