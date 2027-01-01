using System;

namespace Terrain {
sealed partial class LevelDesign {
    // Area 04 has its own coordinate frame. The SIS marker for 02 in
    // this room and its paired arrival both follow the raised local road.
    // The other end in Area 02 still uses its independent original floor.
    static bool WestRoad(V p){
        return p.X < -1850 && p.X > -11200 && p.Z > -2060 && p.Z < 5050 && p.Y > -3650 && p.Y<3250;
    }
    static float WestDatum(V p){
        // Section through the original ground, along the 02 exit axis.
        // Only used for dressing the sides, never as the walkable surface.
        float d=(-.957962f*(p.X+4457.8135f)+.286895f*(p.Z-1304.7515f));
        if(d<0)return -1058.672f-.201f*d;
        if(d<1200)return -1058.672f-.292f*d;
        return -1409.072f-.398f*(d-1200);
    }
    float RoadRock(V p){
        // Translate the entrance stones and trim by the displacement at
        // their feet. Leave the base of the bank buried to avoid a crack.
        V q=p,w;
        q.Y=WestDatum(p);
        var ground=Plan.World.Ground;
        int face=ground.Support(q,320,out w);
        if(face>=0)q.Y=ground.Faces[face].Y(ground.Original,w);
        return BasinY+p.Y-q.Y;
    }
    static bool CroppedStone(V p){
        // The eastern point belongs to three overlapping material passes.
        // Treat its full fan together. The south edge has a second crop
        // of unbacked stone that continued above the old playable floor.
        return (p.X>3740 && p.X<4830 && p.Z> -2130 && p.Z< -1340 && p.Y<920) ||
               (p.X> -3470 && p.X< -1020 && p.Z>1640 && p.Z<2430 && p.Y<510);
    }
    float RoadSurface(V p,int part,float previous){
        if(part<73 && !(part>=9 && part<=19) && p.Y> -1450 && CroppedStone(p))return BasinY+.003f*(p.Y+200);
        // One strip of the northern approach carries several coincident
        // materials. Fit the soil to its actual triangle after the gate
        // displacement. A separate height blend left a walk-through ridge.
        if(p.X> -670 && p.X<925 && p.Z> -4100 && p.Z< -2460 &&
           p.Y> -2400 && p.Y< -1180 && part<73 && !(part>=9 && part<=19)){
            V w;
            var g=Plan.World.Ground;
            int i=g.Support(p,105,out w);
            if(i>=0){
                float floor=g.Faces[i].Y(g.Points,w);
                float lift=p.Y-g.Faces[i].Y(g.Original,w);
                if(Math.Abs(previous-floor)<125)return floor+.01f*lift;
            }
        }
        if(!WestRoad(p))return previous;
        // Each bank stone is a single connected component split across
        // material seams. Translating per vertex folds the left one into
        // a V. Move all copies together and bury the trailing edge.
        if(part==29 && p.X> -5500 && p.X< -3650){
            if(p.Z>1800 && p.Z<3300)return p.Y+592;
            if(p.Z>0 && p.Z<850)return p.Y+858.67163f;
        }
        if(part==13 || part==16 || part==26 || part==29 || part==0)
            return RoadRock(p);
        // Leave the order of layered mud and rock intact. Ground and
        // alternate contact surfaces use the exact plateau instead.
        return BasinY+.003f*(p.Y-WestDatum(p));
    }
    float PanelFloor(V p){
        if(RaisedBridge)return BasinY;
        return Trail?BridgeDeck.Height(p,BridgeAndShade):Deck(p.Y);
    }
}
}
