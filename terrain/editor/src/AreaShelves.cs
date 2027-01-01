using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // The lower floor and its retained walls must move as one. Interpolate
    // the displacement, not the height. At an anchored column every lip,
    // intermediate shelf, wall band and cap keeps the native rise.
    readonly List<V> shelfOffsets=new List<V>();
    float ShelfShift(V p){
        double total=0,mass=0;
        foreach(V q in shelfOffsets){
            double r=p.DistanceXZ(q);
            if(r<.1)return q.Y;
            double v=1/(r*r*(1+r*r/2250000));
            mass+=v;total+=v*q.Y;
        }
        return (float)(total/mass);
    }

    void LevelShelves(int[][] pairs,HashSet<int> high){
        var g=Ground;
        var edges=pairs.Where(a=>!high.Contains(a[0]) && high.Contains(a[1])).ToArray();
        Bin.Check(edges.Length==(Dunes?22:33),"Unexpected terrace foot count in "+Name+" "+edges.Length);
        foreach(var pair in edges){
            V p=g.Original[pair[0]];
            shelfOffsets.Add(new V(p.X,Datum-p.Y,p.Z));
        }
        foreach(int i in Floor.Nodes){
            V p=g.Original[i];
            g.Points[i].Y=high.Contains(i)?p.Y+ShelfShift(p):Datum;
        }
        foreach(var pair in pairs){
            V a=g.Original[pair[0]],b=g.Original[pair[1]];
            if(high.Contains(pair[1])){
                protectedFloor.Add(a);protectedFloor.Add(b);
                Bin.Check(Math.Abs((g.Points[pair[1]].Y-g.Points[pair[0]].Y)-(b.Y-a.Y))<.01,
                    "Unexpected climb height in "+Name);
            }
        }
    }

    // These links belonged to the first northern platform. The next
    // climb starts beyond X 988 and is handled in its original frame.
    void NorthWall(Collision c,HashSet<int> discard){
        for(int i=0;i<c.Faces.Length;i++){
            if(c.Role(c.Faces[i])!=0)continue;
            int kind=c.Kind(i);
            if(!NorthWallKind(kind))continue;
            Tri t=c.Faces[i];
            V a=t.Low(c.Original),b=t.High(c.Original);
            if(b.X>=470)continue;
            if(kind==126 && (a.X< -100 || b.Z> -870))continue;
            discard.Add(i);
        }
    }
    internal static bool NorthWallKind(int k){
        return k==1 || k==5 || k==126 || k==127 || k==241 || k==245;
    }
    bool ShelfWall(int k,V p){
        if(shelfOffsets.Count==0)return false;
        if(Dunes)return p.X>=490 && (NorthWallKind(k) && k!=126 || StepWall(k) ||
            k==126 && p.X>1340 && p.X<2200 && p.Z<160);
        return k==1 || k==5 || k==241 || k==245 || k==127;
    }
}
}
