using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LayoutSolver {
    // Moving one corner of a near-vertical face can turn the wall back
    // toward its original interior. Bound the new face normal in an open
    // cone, even for skinny triangles with a nonzero projection.
    void RimDirections(LayoutLayer layer,double amount,float tangent){
        var p=layer.Original;
        foreach(var face in layer.Faces){
            if(!Active(layer,face))continue;
            V v=face.Cross(p);
            double size=v.Length;
            if(size<.001)continue;
            var normal=v.Unit;
            var u=normal.Cross(Math.Abs(normal.Y)<.8f?new V(0,1,0):new V(1,0,0)).Unit;
            var w=normal.Cross(u);
            var a=p[face.A];var b=p[face.B];var c=p[face.C];
            for(int k=0;k<4;k++){
                V r=normal+(k==0?u:k==1?w:k==2?u*(-1):w*(-1))*tangent;
                Add(layer,face,r.X*(b.Z-c.Z)+r.Z*(c.X-b.X),r.X*(c.Z-a.Z)+r.Z*(a.X-c.X),
                    r.X*(a.Z-b.Z)+r.Z*(b.X-a.X));
                Store(-amount*size,double.PositiveInfinity,"wall direction");
            }
        }
    }
    LayoutSolver(Collision shell,HashSet<int> moving) {
        basinFit=true;
        int count=shell.Original.Length;
        var layer=new LayoutLayer{Mesh=shell,Ids=Enumerable.Range(0,count).ToArray()};
        nodes=new LayoutNode[count];x=new double[count];weight=new double[count];
        for(int i=0;i<count;i++){
            V p=shell.Original[i];weight[i]=1;
            nodes[i]=new LayoutNode{Index=i,Point=p,Locked=!moving.Contains(i),
                Lower=Bin.F(shell.Bytes,76)-p.Y,Upper=Bin.F(shell.Bytes,92)-p.Y};
            // Hold the inward toe of the eastern buttress below the
            // approach from 04. Its previous edge was above a lower tier.
            if(p.X>=1200 && p.X<1750 && p.Z>4800 && p.Z<=5400)
                nodes[i].Upper=Math.Min(nodes[i].Upper,920);
            x[i]=shell.Points[i].Y-p.Y;
        }
        RimDirections(layer,.93,.21f);
        Bounds();
    }
    // Project the companion rock and scenery onto positive normal cones.
    // The hidden seam with the original ground must stay buried across
    // duplicate positions in separately submitted material groups.
    static bool WestBank(V v){
        return v.X< -2110 && v.X> -2600 && v.Z>=20 && v.Z<=850 && v.Y<6200;
    }
    static bool GateArch(V v){
        return v.X>=1910 && v.X<=4550 && v.Z>= -1460 && v.Z<=950 && v.Y>=6520 && v.Y<=8900;
    }
    LayoutSolver(FieldLayout layout,IList<LayoutLayer> layers,HashSet<int> seams) {
        basinFit=true;plan=layout;
        nodes=plan.Nodes.Select(n=>new LayoutNode{Index=n.Index,Point=n.Point}).ToArray();
        x=new double[nodes.Length];weight=nodes.Select(n=>1.0).ToArray();
        foreach(var l in layers)
            for(int i=0;i<l.Ids.Length;i++)x[l.Ids[i]]=(double)l.Mesh.Points[i].Y-l.Original[i].Y;
        if(layers.Contains(plan.Surface)){
            Bin.Check(layers.Count==1,"Fit the arch backing separately");
            RimDirections(plan.Surface,.9998,.022f);
            // Allow motion on the sculpted east arch only. Lock the rest
            // to the already graded base, including the thin soil overlays.
            foreach(int i in plan.Surface.Ids.Distinct()){
                var p=nodes[i].Point;
                Add(i,1);Store(0,0,"backing");var row=rows[rows.Count-1];
                row.Low=row.High=x[i]*row.Scale;
                if(p.X>=680 && p.Z<= -370 && p.Z>= -3520){
                    row.Low=(7470-p.Y)*row.Scale;
                    row.High=(Math.Max(7994,x[i]+p.Y)-p.Y)*row.Scale;
                }
            }
            return;
        }
        foreach(var l in layers)RimDirections(l,.995,.095f);
        // Carry the underside of the 08 arch above the raised passage.
        // This mesh is not a floor seam even where its XZ matches one.
        foreach(int i in layers.SelectMany(l=>l.Ids).Distinct().OrderBy(k=>k)){
            var v=nodes[i].Point;
            if(WestBank(v)){
                Add(i,1);Store(double.NegativeInfinity,Math.Max(7780-v.Y,2670),"west rock");
            }
            if(!GateArch(v))continue;
            Add(i,1);Store(0,double.PositiveInfinity,"arch");
            var low=rows[rows.Count-1];
            low.Low=(9240-v.Y)*low.Scale;
        }
        foreach(int i in seams.OrderBy(j=>j)){
            Add(i,1);Store(0,0,"cliff seam");
            var row=rows[rows.Count-1];
            var v=nodes[i].Point;
            double h=x[i]+v.Y;
            if(GateArch(v))h=Math.Max(h,9240);
            if(WestBank(v))h=Math.Min(h,Math.Max(7780,v.Y+2670));
            row.Low=(Math.Min(h,8800)-nodes[i].Point.Y-((h<8000)?3500:120))*row.Scale;
            row.High=(Math.Max(h,7994)-nodes[i].Point.Y+(h>8100?2300:0))*row.Scale;
        }
    }
    public static void ShapeCliffs(FieldLayout layout,IList<LayoutLayer> layers,HashSet<int> seams) {
        var fit=new LayoutSolver(layout,layers,seams);
        fit.RelaxLevel();
        foreach(var l in layers)
            for(int i=0;i<l.Ids.Length;i++)
                l.Mesh.Points[i].Y=(float)(l.Original[i].Y+fit.x[l.Ids[i]]);
    }
    public static void ShapeRim(Collision shell,HashSet<int> moving) {
        var fit=new LayoutSolver(shell,moving);
        for(int i=0;i<16000;i++){
            double peak=0;
            foreach(var row in fit.rows)peak=Math.Max(peak,row.Project(fit.x));
            if(peak<.0001)break;
            Bin.Check(i<15999,"Unresolved rim constraints");
        }
        foreach(int i in moving){
            var v=fit.nodes[i];
            shell.Points[i].Y=(float)(v.Point.Y+Math.Max(v.Lower,Math.Min(v.Upper,fit.x[i])));
        }
    }
}
}
