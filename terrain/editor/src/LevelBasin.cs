using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    // Y envelope of the filled channel from the western shoulder to 09.
    // The east edge bends around the original two-piece stone crossing.
    static float Terrace(float x,float z) {
        float west=.56f*Math.Max(0,-x-2790);
        // Bound every inbound grade in both axes, even around the two
        // corners of the lower channel. Each of the three joins is planar.
        float outside=.51f*(x+240);
        float north=.55f*(z+1720);
        float south=.52f*(1100-z)+.18f*Math.Max(0,x-1790);
        float channel=Math.Max(0,Math.Min(outside,Math.Min(north,south)));
        float rim=Blend((-z-1490)/1080)*.348f*Math.Max(0,x-1430);
        return BasinY+rim-Math.Max(west,channel);
    }
    static float Weight(V p) {
        float north=Blend((-p.Z-520)/1570);
        float south=Blend((p.Z-210)/1180);
        float extent=4500*north+2250*south;
        return Blend((p.X+4410)/630)*Blend((extent-p.X)/(360+350*north))*
            Blend((p.Z+8860)/2310)*Blend((4100-p.Z)/880);
    }
    static float Raise(V p,float relief) {
        float y=Terrace(p.X,p.Z),w=Weight(p);
        if(w<=0 || p.Y< -11600)return p.Y;
        if(p.Y>y){
            float shoulder=Blend((2140-p.X)/690)*Blend((3450-p.Z)/800)*
                Blend((p.Z-1470)/590)*Blend((p.X+3380)/690)*Blend((2350-p.Y)/1200);
            return p.Y-Math.Min(p.Y-y,280)*shoulder*.992f;
        }
        w*=Blend((p.Y+11600)/8800);
        if(relief==0 && w>=1)return y;
        return p.Y+(y-p.Y)*(1-relief)*w;
    }
    void BasinCollision(LayoutLayer layer,HashSet<V> climb) {
        var c=(Collision)layer.Mesh;
        bool camera=layer==Plan.Camera,wall=layer==Plan.Walls || layer==Plan.WallShell;
        var keep=new HashSet<int>();
        var active=new HashSet<int>();
        for(int i=0;i<c.Faces.Length;i++){
            var t=c.Faces[i];int slot=FieldLayout.Slot(c,i);
            bool allowed=Bin.I(c.Bytes,72+72*t.Part+68)==0;
            if(wall)allowed&=layer==Plan.Walls?(slot<=15 || slot==17):slot<5;
            if(layer==Plan.Ground)allowed&=slot!=3;
            if(layer==Plan.Shell)allowed&=slot!=25;
            for(int k=0;k<3;k++)(allowed?active:keep).Add(t[k]);
        }
        foreach(int i in active) {
            if(wall && (keep.Contains(i) || climb.Contains(new V(layer.Original[i].X,0,layer.Original[i].Z))))continue;
            V p=c.Points[i];float y=p.Y;
            if(wall) {
                // Retire internal lips only where the fill reaches them.
                // Full-height perimeter panels and the local parts stay put.
                float edge=Blend((-p.Z-1230)/1100);
                float mask=Weight(p)*Blend((Terrace(p.X,p.Z)+750)/350)*Blend((2010+1170*edge-p.X)/360);
                float cap=Terrace(p.X,p.Z)-173;
                if(p.Y>cap)y-=mask*(p.Y-cap)*.985f;
            }else {
                y=Raise(p,0);
                if(camera && y!=p.Y)y=Math.Min(Bin.F(c.Bytes,92),Math.Max(p.Y,y-48));
            }
            c.Points[i].Y=y;
        }
    }
    void ShapeFour(){
        // Exclude original climb candidates on the eastern bridge, including
        // matching vertices carried by the wall shell.
        var climb=new HashSet<V>();
        var walls=(Collision)Plan.Walls.Mesh;
        for(int i=0;i<walls.Faces.Length;i++)if(walls.Bytes[FieldLayout.Attribute(walls,i)]==1)
            for(int j=0;j<3;j++){
                var p=walls.Original[walls.Faces[i][j]];
                climb.Add(new V(p.X,0,p.Z));
            }
        foreach(var layer in Plan.Layers)if(layer.Mesh is Collision)BasinCollision(layer,climb);
        var m=Plan.World.Surface;
        for(int j=0;j<m.Groups.Length;j++){
            var g=m.Groups[j];
            // Preserve native material boundaries. A very small amount of
            // visual relief separates overlaid strata and vertical sides.
            if(j>=73)continue;
            for(int i=g.Start;i<g.Start+g.Count;i++){
                V p=m.Points[i];
                float y=Raise(p,.002f);
                if(y!=p.Y && j==6)y+=Weight(p)*1.45f;
                m.Points[i].Y=y;
            }
        }
        LayoutSolver.FitBasin(Plan);
    }
}
}
