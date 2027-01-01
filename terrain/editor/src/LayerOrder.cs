using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// A second g00 triangle can lie immediately above a brushed surface even
// when neither w00 nor cam intersects it. XZ stays fixed, so the difference
// between two face heights is affine over each common footprint.
sealed class LayerOrder {
    struct Corner {
        public int A,B;
        public ContactPolygon.Point Point;
        public bool Crossing;
    }
    readonly List<Corner> corners=new List<Corner>();
    readonly Mesh layer;
    public int Pairs {get;private set;}
    public int Samples {get{return corners.Count;}}
    public LayerOrder(Mesh mesh,Func<Tri,bool> affected,MotionLimits motion=null,Binding[] transfer=null) {
        layer=mesh;
        var p=mesh.Original;
        var faces=mesh.Faces;
        var local=faces.Select(affected).ToArray();
        var lower=faces.Select(t=>t.Low(p)).ToArray();
        var upper=faces.Select(t=>t.High(p)).ToArray();
        var clip=new ContactPolygon();
        for(int a=0;a<faces.Length;a++)if(local[a]) {
            var t=faces[a];
            for(int b=0;b<faces.Length;b++) {
                if(a==b || (b<a && local[b]) || lower[a].X>=upper[b].X || lower[b].X>=upper[a].X ||
                    lower[a].Z>=upper[b].Z || lower[b].Z>=upper[a].Z)continue;
                var u=faces[b];
                int count=clip.Collect(t,p,u,p,double.PositiveInfinity);
                if(count<3 || clip.ProjectedArea(count,t,p)<.000001)continue;
                Pairs++;
                double low=double.MaxValue,high=double.MinValue;
                for(int k=0;k<count;k++) {
                    low=Math.Min(low,clip[k].Gap);high=Math.Max(high,clip[k].Gap);
                }
                bool crossing=low<-.00001 && high>.00001;
                for(int k=0;k<count;k++) {
                    var point=clip[k];
                    corners.Add(new Corner{A=a,B=b,Point=point,Crossing=crossing});
                    if(motion==null)continue;
                    float gap=(float)Math.Abs(point.Gap);
                    // Retain half of a small original clearance, up to 120
                    // units. Exact contacts keep their original separation.
                    float room=crossing?0:Math.Max(0,gap-Math.Min(120,gap*.5f)-.003f);
                    motion.Separate(t,u,point,transfer,room,crossing);
                }
            }
        }
    }
    static double Offset(Tri t,V[] p,V[] q,double b,double c) {
        return (1-b-c)*((double)q[t.A].Y-p[t.A].Y)+b*((double)q[t.B].Y-p[t.B].Y)+c*((double)q[t.C].Y-p[t.C].Y);
    }
    public bool Fits(V[] positions) {
        var p=layer.Original;
        foreach(var corner in corners) {
            var v=corner.Point;
            double delta=Offset(layer.Faces[corner.A],p,positions,v.B,v.C)-Offset(layer.Faces[corner.B],p,positions,v.V,v.W);
            double gap=Math.Abs(v.Gap);
            if(corner.Crossing || gap<.00001) {
                if(Math.Abs(delta)>.00001)return false;
            } else if(gap+Math.Sign(v.Gap)*delta<Math.Min(120,gap*.5)-.000001)return false;
        }
        return true;
    }
    public static int Verify(Mesh mesh) {
        var order=new LayerOrder(mesh,t=>t.Changed(mesh.Original,mesh.Points));
        Bin.Check(order.Fits(mesh.Points),"Insufficient clearance between overlapping faces of "+mesh.Member.Leaf+". Reduce the stroke.");
        return order.Samples;
    }
}
sealed partial class MotionLimits {
    internal void Separate(Tri a,Tri b,ContactPolygon.Point point,Binding[] transfer,float room,bool crossing) {
        Project(a,point.Ground,transfer,1);
        Project(b,point.Other,transfer,-1);
        bool fixedGap=crossing || Math.Abs(point.Gap)<.00001;
        Store(fixedGap || point.Gap>=0?-room:float.NegativeInfinity,
            fixedGap || point.Gap<=0?room:float.PositiveInfinity,"stacked collision");
    }
}
}
