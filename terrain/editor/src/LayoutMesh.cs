using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// The large-area pass is separate from a brush stroke. It addresses all
// terrain layers in one original scene and keeps the input objects immutable.
sealed class Landing {
    public int Peer,Tag;
    public float Radius,HalfHeight;
    public bool Arrival;
    public V Position;
    public int[] Faces;
    public static Landing[] Read(Scene w) {
        var d=w.Shared.Raw(w.Shared.Find(Entry.SIS,w.Area.Prefix+"-info"));
        var rows=new List<Landing>();int at=24,section=0;
        foreach(int stride in new[]{28,28,20,24}) {
            int count=Bin.I(d,at);at+=4;
            for(int j=0;j<count;j++,at+=stride) {
                if(section!=1 && section!=2)continue;
                var r=new Landing{Peer=d[at+17],Tag=d[at+16],Position=V.Read(d,at+4),Arrival=section==2};
                if(section==1){
                    r.Radius=Bin.F(d,at+20);
                    r.HalfHeight=Bin.F(d,at+24)*.5f;
                }
                var faces=new List<int>();
                for(int i=0;i<w.Ground.Faces.Length;i++){
                    V weights;
                    if(w.Ground.Faces[i].Project(w.Ground.Original,r.Position,out weights))faces.Add(i);
                }
                r.Faces=faces.ToArray();rows.Add(r);
                Bin.Check(!r.Arrival || r.Faces.Length!=0,"No entry support at "+w.Area.Id);
            }
            section++;
        }
        Bin.Check(at==d.Length,"SIS length");
        return rows.ToArray();
    }
}
sealed class LayoutNode {
    public V Point;
    public int Index;
    public bool Locked;
    public double Lower=-1000,Upper=1000;
}
sealed class LayoutLayer {
    public Mesh Mesh;
    public int[] Ids;
    public string Name;
    public V[] Original {get{return Mesh.Original;}}
    public Tri[] Faces {get{return Mesh.Faces;}}
}
sealed partial class FieldLayout {
    public Scene World;
    public int Number;
    public Landing[] Gates;
    public readonly List<LayoutLayer> Layers=new List<LayoutLayer>();
    public readonly List<LayoutNode> Nodes=new List<LayoutNode>();
    readonly Dictionary<V,int> byPoint=new Dictionary<V,int>();
    public LayoutLayer Ground,Shell,Walls,WallShell,Camera,Surface;
    public LayoutLayer[] Models {get{return Layers.Where(a=>a.Mesh is Model).ToArray();}}
    LayoutLayer Add(string name,Mesh mesh) {
        var layer=new LayoutLayer{Name=name,Mesh=mesh,Ids=new int[mesh.Original.Length]};
        for(int i=0;i<layer.Ids.Length;i++) {
            var p=mesh.Original[i];int j;
            if(!byPoint.TryGetValue(p,out j)) {
                byPoint[p]=j=Nodes.Count;
                Nodes.Add(new LayoutNode{Point=p,Index=j});
            }
            layer.Ids[i]=j;
        }
        Layers.Add(layer);
        return layer;
    }
    LayoutLayer Load(string key) {
        var g=World.Layers[key];
        g.SteppeLayout=true;g.CheckIndex();g.CheckEdges(null);
        var layer=Add(key,g);
        for(int part=0;part<g.Parts;part++) {
            int a=72+72*part;
            int first=Bin.I(g.Bytes,a+60),end=first+Bin.I(g.Bytes,a+64);
            float lo=Bin.F(g.Bytes,a+4),hi=Bin.F(g.Bytes,a+20);
            for(int j=first;j<end;j++) {
                var n=Nodes[layer.Ids[j]];
                if(Bin.I(g.Bytes,a+68)!=0)n.Locked=true;
                // Keep every native part and containing BVHC node conservative.
                n.Lower=Math.Max(n.Lower,lo-n.Point.Y);
                n.Upper=Math.Min(n.Upper,hi-n.Point.Y);
            }
        }
        return layer;
    }
    void Lock(LayoutLayer l,Tri t) {
        for(int k=0;k<3;k++)Nodes[l.Ids[t[k]]].Locked=true;
    }
    public static int Slot(Collision c,int i) {return Bin.H(c.Bytes,c.FaceAt+32*i+18);}
    public static int Attribute(Collision c,int i) {
        return c.VertAt+16*c.Original.Length+32*Slot(c,i);
    }
    public FieldLayout(Scene w) {
        Bin.Check(w.Writable && !w.Rules.Reference && w.Ground.Changes==0,"Use a fresh supported combat area.");
        Number=int.Parse(w.Area.Id.Substring(4));World=w;
        // The field solver owns the final layout, including inserted vertices.
        // Apply its light only after all geometry has been generated.
        w.Surface.Lighting=null;
        Gates=Landing.Read(w);
        Ground=Load("g00");Shell=Load("g00-shell");Walls=Load("w00");WallShell=Load("w00-shell");Camera=Load("cam");
        Surface=Add(w.Area.Prefix,w.Surface);
        var additional=new Dictionary<int,string[]>{
            {3,new[]{"-glass"}},{6,new[]{"-leaf"}},
            {7,new[]{"-s00_LODx_","-s01_LODx_","-nolight","-light"}},
            {8,new[]{"-a01"}},{9,new[]{"-s01_LODx_","-s02_LODx_","-nolight"}}};
        if(additional.ContainsKey(Number))foreach(string suffix in additional[Number]) {
            var e=w.Visual.Find(Entry.MOD,w.Area.Prefix+suffix);
            Bin.Check(e!=null,"Missing companion "+suffix);
            var model=new Model(w.Visual.Raw(e),e);model.Materials(w.Visual);
            Add(e.Leaf,model);
        }
        // A few strips contain nearly collinear triples. Float32 rounding
        // alone can reverse them. Leave those native records in place.
        foreach(var layer in Models)foreach(var t in layer.Faces){
            var p=layer.Original;
            if(p[t.A].Equals(p[t.B]) || p[t.C].Equals(p[t.B]) || p[t.A].Equals(p[t.C]))continue;
            var span=t.High(p)-t.Low(p);
            if(t.Cross(p).Length<.00000069f*span.Dot(span))Lock(layer,t);
        }
        JoinSeams();
        foreach(var n in Nodes) {
            var p=n.Point;
            if(Math.Abs(p.X)>9500 || Math.Abs(p.Z)>9500 || !Domain(p))n.Locked=true;
            foreach(var gate in Gates)if(p.DistanceXZ(gate.Position)<(gate.Arrival?310:550))n.Locked=true;
        }
        foreach(var gate in Gates) {
            foreach(var id in gate.Faces)Lock(Ground,Ground.Faces[id]);
            foreach(var l in Layers) {
                V b;
                foreach(var t in l.Faces)if(t.Project(l.Original,gate.Position,out b))Lock(l,t);
            }
        }
        ProtectEntrances();
        // These wall records include climb candidates. Keep them on the
        // original coordinates unless an explicit replacement is authored.
        var walls=(Collision)Walls.Mesh;
        for(int i=0;i<walls.Faces.Length;i++) {
            if(walls.Bytes[Attribute(walls,i)]==1)Lock(Walls,walls.Faces[i]);
        }
    }
    // Keep the native entrance strips in both focus areas. Every arrival
    // has a matching outward SIS record here. The chosen distances extend
    // beyond the first full-height wall panel on those seven rays.
    static bool OnStrip(V origin,V forward,Tri t,V[] points,double back,double length,double width) {
        var normal=new V(-forward.Z,0,forward.X);
        double near=double.PositiveInfinity,far=double.NegativeInfinity;
        double left=double.PositiveInfinity,right=double.NegativeInfinity;
        for(int i=0;i<3;i++){
            var p=points[t[i]]-origin;
            double d=p.Dot(forward),s=p.Dot(normal);
            near=Math.Min(near,d);far=Math.Max(far,d);left=Math.Min(left,s);right=Math.Max(right,s);
        }
        if(near>length || far< -back || left>width || right< -width)return false;
        for(int i=0;i<3;i++) {
            var p=points[t[i]];var q=points[t[(i+1)%3]];
            var axis=new V(p.Z-q.Z,0,q.X-p.X);
            double a=axis.Dot(p-origin),b=axis.Dot(points[t[(i+2)%3]]-origin);
            double u=axis.Dot(forward),v=width*Math.Abs(axis.Dot(normal));
            if(Math.Max(a,b)<Math.Min(-back*u,length*u)-v || Math.Min(a,b)>Math.Max(-back*u,length*u)+v)return false;
        }
        return true;
    }
    void ProtectEntrances() {
        if(Number!=4 && Number!=7)return;
        foreach(var g in Gates.Where(r=>r.Arrival)){
            var exit=Gates.Single(r=>!r.Arrival && r.Peer==g.Peer && r.Tag==g.Tag);
            var direction=exit.Position-g.Position;direction.Y=0;
            var forward=direction.Unit;
            double length=Number==4?1150:1370;
            foreach(var layer in Layers.Where(l=>l==Ground || l.Mesh is Model))
                foreach(var t in layer.Faces)
                    if(OnStrip(g.Position,forward,t,layer.Original,220,length,180))Lock(layer,t);
        }
    }
    // Different material passes occasionally round the same seam to
    // slightly different coordinates. Share the displacement, never the
    // native position, UV, normal, slot or index.
    void JoinSeams(){
        var order=Nodes.OrderBy(n=>n.Point.X).ToArray();
        var ids=Nodes.Select(n=>n.Index).ToArray();
        for(int i=0;i<order.Length;i++){
            var a=order[i];
            for(int j=i+1;j<order.Length && order[j].Point.X<=a.Point.X+4;j++){
                var b=order[j];var span=a.Point-b.Point;
                if(span.Dot(span)>16)continue;
                int u=a.Index,v=b.Index;
                while(ids[u]!=u)u=ids[u];
                while(ids[v]!=v)v=ids[v];
                if(u!=v)ids[Math.Max(u,v)]=Math.Min(u,v);
            }
        }
        for(int i=0;i<ids.Length;i++) {
            ids[i]=ids[ids[i]];
            if(i==ids[i])continue;
            var a=Nodes[ids[i]];var b=Nodes[i];
            a.Locked|=b.Locked;b.Locked=true;
            a.Lower=Math.Max(a.Lower,b.Lower);
            a.Upper=Math.Min(a.Upper,b.Upper);
        }
        foreach(var layer in Layers)for(int i=0;i<layer.Ids.Length;i++)layer.Ids[i]=ids[layer.Ids[i]];
    }
    bool Domain(V p) {
        float x=p.X,y=p.Y,z=p.Z;
        switch(Number) {
            case 2: return y> -780 && y<2400 && !(x> -1220 && x<1850 && z>120 && z<4500);
            case 3: return y> -920 && y<1700;
            case 4: return y> -2840 && y<3800 && !(x> -550 && x<2400 && z> -1830 && z<600);
            case 6: return y> -500 && y<2900;
            case 7: return (y>1350 && y<3240 && z>1620) || (y>6650 && y<8600 && z< -2700);
            case 8: return y>380 && y<4200;
            case 9: return y> -1450 && y<3700 && !(y< -500 && z< -2910) && !(x>100 && x<1150 && z> -1250 && z< -330);
            default: return false;
        }
    }
    static double Smooth(double t) {return t<0?0:t>1?1:t*t*(3-2*t);}
    public double Ideal(V p) {
        double x=p.X,y=p.Y,z=p.Z;
        switch(Number) {
            case 2: return .78*((y<420?0:902)-y);
            case 3: return .76*(241+.013*x-y);
            case 4: {
                // Two broad shoulders around the intact, breakable stone span.
                double bank=Smooth((x-1250)/1700)*Smooth((-z-1350)/940);
                double north=Smooth((-z-590)/1870)*Smooth((2030-x)/1620);
                double west=Smooth((-x-1520)/2480);
                double south=Smooth((z-600)/2240)*Smooth((x+2650)/3690);
                double level=-400-623*west+180*south-1390*north+bank*(925+410*Smooth((x-3680)/1500));
                double court=Smooth((z+650)/1300)*Smooth((3890-z)/1340)*Smooth((x+5150)/1000)*Smooth((2050-x)/1200);
                double ramp=-448+.122*(Math.Min(920,x)+420)+.021*(z-1250);
                level+=(ramp-level)*court;
                return .96*(level-y);
            }
            case 6: return .75*(y<260?25-y:790-.052*x-.041*z-y);
            case 7: return .8*((y<2400?1820:y<5000?2785:7420)-y);
            case 8: return .8*((y<1600?1190:y<2220?1890:2590)-y);
            case 9: return .8*((y>1470?2310:45)-y);
            default: return 0;
        }
    }
    public double[] Solution;
    double lastPosition=double.NaN;
    public void Position(double strength) {
        if(Lighting!=null && strength!=lastPosition)Lighting.Invalidate();
        lastPosition=strength;
        Bin.Check(strength>=0 && strength<=1,"Strength must be in range.");
        foreach(var l in Layers)for(int i=0;i<l.Ids.Length;i++) {
            var p=l.Mesh.Original[i];
            p.Y=(float)(p.Y+Solution[l.Ids[i]]*strength);
            l.Mesh.Points[i]=p;
        }
    }
}
}
