using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    static float Blend(float x) {
        if(x<=0)return 0;if(x>=1)return 1;
        return x*x*(3-2*x);
    }
    static float Along(float z,float[] keys,float[] value) {
        int j=1;
        while(j<keys.Length && z>keys[j])j++;
        if(j==keys.Length)return value[j-1];
        return value[j-1]+(value[j]-value[j-1])*Math.Max(0,(z-keys[j-1])/(keys[j]-keys[j-1]));
    }
    static readonly float[] stations={-8900,-7030,-5150,-2700,-1300,450,1900,3400,4700,6500,8400};
    static readonly float[] former={8380,7980,7620,7040,5150,5080,3070,2770,1960,1820,1620};
    static float Cliff(V p){
        // One displacement field for the visual rim and the exterior shell.
        // Move the roof with the old east branch rather than intersecting it.
        float old=Along(p.Z,stations,former);
        float east=Blend((p.X-1240)/880)*Blend((p.Z+3750)/1900)*Blend((3800-p.Z)/2500);
        float dy=(LevelFloor.Y-old)*(1-east)+LevelFloor.EastLift*east;
        float proximity=Blend((17500-Math.Abs(p.X))/9000)*Blend((20500-Math.Abs(p.Z))/9200);
        dy*=proximity;
        // Retain the skyline and the existing conservative shell bounds.
        float amount=Blend((16500-p.Y)/7600);
        // The west wall straddles the height of the former upper shelf.
        // Retain the bottom row below the new sheet where the loose platform
        // previously covered the gap behind the rock.
        float west=Blend((-p.X-1850)/295)*Blend((p.X+3350)/550)*Blend((p.Z+155)/365)*
            Blend((1760-p.Z)/690)*Blend((8800-p.Y)/1800);
        return p.Y+(dy+(2550-dy)*west)*amount;
    }
    static V Column(V p){
        return new V((float)Math.Round(p.X,1),0,(float)Math.Round(p.Z,1));
    }
    float Bedding(V p){
        float rim=Math.Max(Blend((p.X-4650)/1120),Math.Max(Blend((-p.Z-8090)/1250),Blend((p.Z-7280)/660)));
        float y=LevelFloor.Y-5+(p.Y-9200)*.006f+rim*70;
        // The rock batch crosses the old step into the 08 arch. Behind
        // the long wall panel preserve a shoulder to meet the arch.
        float margin=1845+.405f*(p.Z+1551);
        float shoulder=Blend((p.X-1955)/107)*Blend((p.X-margin+85)/155)*Blend((p.Z+1880)/365)*Blend((-p.Z-366)/330);
        // Ease the old platform into the back of the rock return.
        // Keep the soil below the rim on the approach side of the turn.
        if(Refined)shoulder=0;
        return y+shoulder*Math.Max(0,p.Y-5100);
    }
    // The eastern spur formerly overhung the middle terrace and the first
    // group of item candidates. Bring its toe under the new floor on both
    // the visible rock and the exterior collision shell.
    static float SettleSpur(V p,float y){
        float w=Blend((p.X-720)/510)*Blend((2940-p.X)/620)*
            Blend((p.Z-1250)/600)*Blend((6720-p.Z)/830);
        if(y>=14800 || w==0)return y;
        float drop=Blend((14800-y)/3800)*w;
        return y-drop*Math.Max(0,y-p.Y)*.88f;
    }
    void ShapeSeven(){
        var wall=(Collision)Plan.Walls.Mesh;
        var portal=new HashSet<int>();
        for(int i=900;i<=903;i++) {
            Bin.Check(FieldLayout.Slot(wall,i)==15,"Changed eastern overhead wall");
            for(int k=0;k<3;k++)portal.Add(wall.Faces[i][k]);
        }
        Bin.Check(portal.Count==6,"Unexpected eastern overhead topology");
        foreach(int i in portal)if(wall.Original[i].Y<10000)
            wall.Points[i].Y=wall.Original[i].Y+LevelFloor.EastLift;
        var shell=(Collision)Plan.WallShell.Mesh;
        var exterior=new HashSet<int>();
        for(int i=0;i<shell.Faces.Length;i++)if(FieldLayout.Slot(shell,i)==0)
            for(int k=0;k<3;k++)exterior.Add(shell.Faces[i][k]);
        // Shared vertices at the original climbing lips must stay below
        // the plate. Moving only one end would invert their vertical caps.
        var columns=new HashSet<V>();
        for(int i=0;i<shell.Faces.Length;i++)if(FieldLayout.Slot(shell,i)!=0)
            for(int k=0;k<3;k++){
                var p=shell.Original[shell.Faces[i][k]];
                columns.Add(new V(p.X,0,p.Z));
            }
        exterior.RemoveWhere(i=>columns.Contains(new V(shell.Original[i].X,0,shell.Original[i].Z)));
        foreach(int i in exterior){
            var p=shell.Original[i];
            shell.Points[i].Y=Math.Min(Bin.F(shell.Bytes,92),Math.Max(Bin.F(shell.Bytes,76),SettleSpur(p,Cliff(p))));
        }
        LayoutSolver.ShapeRim(shell,exterior);
        // A position may occur in several MODs under different materials.
        // Keep the lower edge of the cliffs joined to the buried old surface.
        var seams=new Dictionary<V,float>();
        foreach(var layer in Plan.Models){
            var m=(Model)layer.Mesh;
            for(int part=0;part<m.Groups.Length;part++){
                if(!(layer==Plan.Surface && part<9 || layer.Name.EndsWith("-nolight") && part==33))continue;
                var g=m.Groups[part];
                for(int i=g.Start;i<g.Start+g.Count;i++){
                    var p=m.Original[i];V key=Column(p);float h;
                    if(!seams.TryGetValue(key,out h) || h<p.Y)seams[key]=p.Y;
                }
            }
        }
        foreach(var layer in Plan.Models) {
            var m=(Model)layer.Mesh;
            bool baseModel=layer==Plan.Surface;
            if(!baseModel && layer.Name.Contains("_LODx_"))continue;
            for(int part=0;part<m.Groups.Length;part++) {
                var g=m.Groups[part];
                for(int i=g.Start;i<g.Start+g.Count;i++){
                    var p=m.Original[i];float y=p.Y;
                    if(baseModel && part>=9) {
                        // Keep the native soil, bone and mud overlays just
                        // above the floor with their own UVs and colours.
                        if(part<=14) {
                            float basis=part<=10 || part==12?1750:part==13?2850:7800;
                            y=LevelFloor.Y+2.4f+(part-9)*.70f+(p.Y-basis)*.001f;
                        }
                        if(part==15)y=LevelFloor.Y+8+(p.Y-7700)*.002f;
                        y=Math.Max(y,Bedding(p)+2+(part-9)*.7f);
                    }else {
                        float top;
                        y=Cliff(p);
                        if(seams.TryGetValue(Column(p),out top)) {
                            float height=Math.Max(p.Y-top,0);
                            float joined=Bedding(p)+height*.994f;
                            y=joined+(y-joined)*Blend((height-850)/5200);
                        }
                    }
                    m.Points[i].Y=y;
                }
            }
        }
        RelaxCliffs(seams);
        LayoutSolver.ShapeCliffs(Plan,new[]{Plan.Surface},new HashSet<int>());
    }
    // Carry displacement into nearby rock instead of stretching one row
    // of cliff faces across the entire height of a retired step.
    void RelaxCliffs(Dictionary<V,float> seams){
        var layers=Plan.Models.Where(l=>l!=Plan.Surface && !l.Name.Contains("_LODx_")).ToList();
        var edges=new Dictionary<int,Dictionary<int,double>>();
        var delta=new double[Plan.Nodes.Count];
        foreach(var layer in layers) {
            for(int i=0;i<layer.Ids.Length;i++)delta[layer.Ids[i]]=layer.Mesh.Points[i].Y-layer.Original[i].Y;
            foreach(var t in layer.Faces)for(int k=0;k<3;k++){
                int a=layer.Ids[t[k]],b=layer.Ids[t[(k+1)%3]];
                double len=(Plan.Nodes[a].Point-Plan.Nodes[b].Point).Length;
                double w=1/(.0025+len*len*.000001);
                if(!edges.ContainsKey(a))edges[a]=new Dictionary<int,double>();
                if(!edges.ContainsKey(b))edges[b]=new Dictionary<int,double>();
                edges[a][b]=edges[b][a]=w;
            }
        }
        var start=(double[])delta.Clone();
        var free=edges.Keys.Where(i=>!seams.ContainsKey(Column(Plan.Nodes[i].Point)) &&
            Math.Abs(Plan.Nodes[i].Point.X)<11500 && Math.Abs(Plan.Nodes[i].Point.Z)<13500 &&
            Plan.Nodes[i].Point.Y<15200).OrderBy(i=>i).ToArray();
        for(int pass=0;pass<130;pass++)foreach(int i in free){
            double weight=2.5,value=weight*start[i];
            foreach(var e in edges[i]){
                weight+=e.Value;value+=e.Value*delta[e.Key];
            }
            delta[i]=value/weight;
        }
        foreach(var layer in layers)for(int i=0;i<layer.Ids.Length;i++)
            layer.Mesh.Points[i].Y=SettleSpur(layer.Original[i],(float)(layer.Original[i].Y+delta[layer.Ids[i]]));
        LayoutSolver.ShapeCliffs(Plan,layers,new HashSet<int>(edges.Keys.Where(i=>
            seams.ContainsKey(Column(Plan.Nodes[i].Point)))));
    }
}
}
