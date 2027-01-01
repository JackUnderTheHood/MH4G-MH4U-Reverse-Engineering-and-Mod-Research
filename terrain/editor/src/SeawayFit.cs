using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class SeawayRoom {
    struct Sample {
        public int Face;
        public V Weight;
        public float Y,Shift,Outside;
    }
    sealed class Rim {
        public int A,B,Face,Side;
    }
    Rim[] edges;
    int[] bedVertices;
    Dictionary<V,float> exact;
    Dictionary<V,float> wallTies;
    Dictionary<V,float> shellTies;

    void IndexBed() {
        var border=new Dictionary<long,Rim>();
        var nodes=new SortedSet<int>();
        exact=new Dictionary<V,float>();
        for(int j=0;j<Floor.Faces.Length;j++){
            Tri t=Floor.Faces[j];
            for(int k=0;k<3;k++){
                int a=t[k],b=t[(k+1)%3];
                long id=((long)Math.Max(a,b)<<32)|(uint)Math.Min(a,b);
                if(!border.Remove(id))border.Add(id,new Rim{A=a,B=b,Face=j,Side=k});
                nodes.Add(a);exact[Floor.Original[a]]=Floor.Points[a].Y;
            }
        }
        edges=border.OrderBy(e=>e.Key).Select(e=>e.Value).ToArray();
        bedVertices=nodes.ToArray();
    }
    Sample SampleAt(V p){
        V w;int j=Floor.Support(p,float.MaxValue,out w);
        float outside=0;
        if(j<0){
            // Outside the floor, extend the closest open edge, with height
            // breaking ties at the two sides of a lip.
            float best=float.MaxValue;
            foreach(var edge in edges){
                V a=Floor.Original[edge.A],b=Floor.Original[edge.B],d=b-a,r=p-a;
                float u=Math.Min(1,Math.Max(0,(r.X*d.X+r.Z*d.Z)/(d.X*d.X+d.Z*d.Z)));
                V near=a+d*u;
                float distance=near.DistanceXZ(p);
                float score=distance+.0001f*Math.Abs(near.Y-p.Y);
                if(score>=best)continue;
                best=score;j=edge.Face;outside=distance;
                w=edge.Side==0?new V(1-u,u,0):edge.Side==1?new V(0,1-u,u):new V(u,0,1-u);
            }
        }
        Bin.Check(j>=0,"Open edge lookup failed");
        var face=Floor.Faces[j];
        float y=face.Y(Floor.Original,w);
        return new Sample{Face=j,Weight=w,Y=y,Shift=face.Y(Floor.Points,w)-y,Outside=outside};
    }
    // Treat the edge and its return as two separate surfaces. Broad changes
    // follow the local grade. For a cliff use the same correction up the
    // column, then fade away from the shore and leave the sea horizon fixed.
    float Neighborhood(V p) {
        double sum=0,mass=0;
        foreach(int i in bedVertices){
            var a=Floor.Original[i];double x=p.X-a.X,z=p.Z-a.Z;
            double d=x*x+z*z+245000;
            double w=1/(d*d);
            sum+=w*(Floor.Points[i].Y-a.Y);mass+=w;
        }
        return (float)(sum/mass);
    }
    float Drift(V p,Sample r) {
        float dist=Math.Abs(p.Y-r.Y);
        float mix=Fade(Math.Max((r.Outside-20)/920,(dist-220)/1900));
        float v=r.Shift;
        if(mix>0)v+=mix*(Neighborhood(p)-v);
        if(Number==3){
            // The two falling exits have different vertical translations.
            // Give the vines and the lower shaft a common frame at depth.
            if(p.Z>7480 && Math.Abs(p.X)<2400){
                float weight=Fade((p.Z-7480)/680)*Fade((2400-Math.Abs(p.X))/1000)*Fade((dist-70)/500);
                v+=weight*(Drops[1]-v);
            }
            if(p.Z> -1200 && p.Z<3500 && p.X>1400 && p.X<5480){
                float weight=Fade(Math.Min(Math.Min(p.Z+1200,3500-p.Z),Math.Min(p.X-1400,5480-p.X))/850)*
                    Fade((r.Y-p.Y-220)/1500);
                v+=weight*(Drops[2]-v);
            }
            v*=Fade((p.Y+9120)/3500);
        }
        float reach=Number==3?13000:9800;
        float distance=(float)Math.Sqrt(p.X*p.X+p.Z*p.Z);
        return v*(1-Fade((distance-reach)/9500));
    }

    internal static bool Receiver(int number,int i) {
        if(number==3)return i<=1 || (i>=9 && i<=19) || (i>=24 && i<=27);
        return i<=9 || i==24 || i==25 || (i>=45 && i<=50) || (i>=54 && i<=56);
    }
    bool LocalPart(int j) {
        if(Number==3)return j<=27 || (j>=35 && j<=49) || (j>=51 && j<=54) || j==67;
        return j<=16 || (j>=24 && j<=43) || (j>=45 && j<=52) || (j>=54 && j<=57);
    }
    void SolveModel(){
        var m=Model;
        var locked=new HashSet<V>();
        var changes=new Dictionary<V,float>(exact);
        foreach(var tie in wallTies)changes[tie.Key]=tie.Value;
        foreach(var tie in shellTies)changes[tie.Key]=tie.Value;
        var fitted=new HashSet<V>(changes.Keys);
        FitSnowCap(changes);
        EaseSurface(changes);
        World.VisualLinks=new Binding[m.Points.Length];
        World.BrushSurface=new BrushSurface(Ground);
        for(int j=0;j<m.Groups.Length;j++){
            Part part=m.Groups[j];
            for(int k=0;k<part.Count;k++){
                int i=part.Start+k;
                V p=m.Original[i];World.VisualLinks[i].Face=-1;
                if(!LocalPart(j)){locked.Add(p);continue;}
                var r=SampleAt(p);
                float offset=p.Y-r.Y;
                if(Receiver(Number,j) && r.Outside<=.1 && Math.Abs(offset)<65)
                    World.VisualLinks[i]=new Binding{Face=SupportFaces[r.Face],Weight=r.Weight};
                float y;
                if(!changes.TryGetValue(p,out y)){
                    y=p.Y+Drift(p,r);
                    changes[p]=y;
                }
                m.Points[i].Y=y;
            }
        }
        if(openInterior)FinishIce(m,locked,fitted,changes);
        else LevelDesign.KeepFacing(m,locked,margin:.37,fitted:fitted);
        for(int i=0;i<m.Points.Length;i++)if(fitted.Contains(m.Original[i]))
            Bin.Check(Math.Abs(changes[m.Original[i]]-m.Points[i].Y)<.002,"A shared scene anchor moved");
        // A nearly collinear strip connector must remain a connector. An
        // independent correction at its middle point can expose a thin fin.
        m.Lighting=new TerrainLighting(World,LightOptions.Default);
    }
    void ConnectStrip(){
        var m=Model;
        int id=Number==3?7014:4339;
        var stitch=m.Faces[id];V a=m.Original[stitch.A],b=m.Original[stitch.B],c=m.Original[stitch.C];
        Bin.Check(stitch.Cross(m.Original).Length<1 && (a-b).Dot(a-c)<0,"Unknown connector");
        float amount=(a-b).Dot(c-b)/(c-b).Dot(c-b);
        float dy=(m.Points[stitch.B].Y-b.Y)*(1-amount)+(m.Points[stitch.C].Y-c.Y)*amount;
        // The signed area of a connector can be smaller than one ULP of
        // the moved coordinates. Select the closest forward-facing float.
        V n=stitch.Cross(m.Original);
        for(int turn=0;turn<12;turn++){
            float y=a.Y+dy+(turn%2==0?-1:1)*((turn+1)/2)*.00025f;
            m.Points[stitch.A].Y=y;
            if(n.Length>.001f && stitch.Cross(m.Points).Dot(n)<=0)continue;
            for(int i=0;i<m.Original.Length;i++)if(m.Original[i].Equals(a))m.Points[i].Y=y;
            return;
        }
        throw new System.IO.InvalidDataException("Unresolved strip connector");
    }
}
}
