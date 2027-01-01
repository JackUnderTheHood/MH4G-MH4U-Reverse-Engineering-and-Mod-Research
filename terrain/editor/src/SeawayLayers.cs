using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class SeawayRoom {
    void SolveLayers() {
        IndexBed();
        wallTies=new Dictionary<V,float>();
        shellTies=new Dictionary<V,float>();
        var skin=World.Shell;
        for(int i=0;i<skin.Original.Length;i++){
            V p=skin.Original[i];
            float target;
            if(!exact.TryGetValue(p,out target)){
                var r=SampleAt(p);
                target=r.Y+r.Shift;
            }
            if(Gates.Any(g=>g.Arrival && OnTriangle(skin,g.Position,i)))target=Datum;
            skin.Points[i].Y=target;
            shellTies[p]=target;
        }
        FitShell();
        var wall=World.Layers["w00"];
        var outer=World.Layers["w00-shell"];
        // The cap extends above the lip. The supporting strip starts below
        // the ground. All three heights travel together at each station.
        var columns=new Dictionary<int,float>();
        foreach(Collision w in new[]{wall,outer}){
            var step=new bool[w.Points.Length];
            var drop=new bool[w.Points.Length];
            for(int i=0;i<w.Faces.Length;i++){
                int kind=Attribute(w,i);
                for(int j=0;j<3;j++){
                    int v=w.Faces[i][j];
                    step[v]|=kind==4 || kind==6 || kind==247;
                    drop[v]|=Number==3 && (kind==125 || kind==83 || (w==outer && kind==81));
                }
            }
            for(int i=0;i<w.Points.Length;i++){
                V p=w.Original[i];
                float value;
                if(step[i] || drop[i]){
                    int node=bedVertices.OrderBy(k=>Ground.Original[k].DistanceXZ(p)).First();
                    Bin.Check(p.DistanceXZ(Ground.Original[node])<.2,"Unmatched Seaway wall station "+p);
                    if(!columns.TryGetValue(node,out value)){
                        value=Ground.Points[node].Y-Ground.Original[node].Y;
                        columns[node]=value;
                    }
                    value+=p.Y;
                }else if(!wallTies.TryGetValue(p,out value) && !exact.TryGetValue(p,out value) &&
                         !shellTies.TryGetValue(p,out value)){
                    var r=SampleAt(p);
                    if(w==wall){
                        // Boundary walls retain the entire vertical reach.
                        value=p.Y+r.Shift;
                        if(Number==3 && p.Y< -5100)value=p.Y+DropShift(p.Z);
                    }else value=p.Y+Drift(p,r);
                }
                w.Points[i].Y=value;
            }
            if(w==outer)LevelDesign.KeepFacing(w);
            for(int i=0;i<w.Points.Length;i++)wallTies[w.Original[i]]=w.Points[i].Y;
        }
        FitCamera();
    }
    static bool OnTriangle(Mesh m,V p,int v){
        V weights;
        return m.Faces.Any(t=>(t.A==v || t.B==v || t.C==v) && t.Project(m.Original,p,out weights));
    }
    void FitCamera(){
        var camera=World.Layers["cam"];
        V a=Gates.Single(g=>g.Arrival && g.Peer==Anchor).Position;
        V b=Gates.Single(g=>g.Arrival && g.Peer==(Number==3?1:7)).Position;
        float ya=CameraAt(camera,a)+Bed(a,true)-Bed(a,false);
        float yb=CameraAt(camera,b)+Bed(b,true)-Bed(b,false);
        float knee=camera.Original.Max(p=>p.Y);
        for(int i=0;i<camera.Points.Length;i++){
            V p=camera.Original[i];
            bool back=Number==3 && p.Z< -4000;
            float z=back?camera.Original.First(v=>v.Y==knee).Z:p.Z;
            camera.Points[i].Y=ya+(yb-ya)*((z-a.Z)/(b.Z-a.Z))+(back?p.Y-knee:0);
        }
    }
    static float CameraAt(Collision c,V p){
        V w;int f=c.Support(p,20000,out w);
        Bin.Check(f>=0,"Missing Seaway camera plane");
        return c.Faces[f].Y(c.Original,w);
    }
}
}
