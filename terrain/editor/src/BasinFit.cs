using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LayoutSolver {
    readonly bool basinFit;
    public static void FitBasin(FieldLayout plan){
        var fit=new LayoutSolver(plan,true);
        fit.ResolveBasin();
    }
    LayoutSolver(FieldLayout layout,bool basin) {
        basinFit=basin;plan=layout;
        var g=plan.Ground;var h=plan.Shell;var m=plan.Surface;var c=plan.Camera;
        nodes=plan.Nodes.Select(n=>new LayoutNode{Index=n.Index,Point=n.Point,Lower=-1200,Upper=9000}).ToArray();
        x=new double[nodes.Length];weight=nodes.Select(n=>3.0).ToArray();
        foreach(var layer in new[]{m,c,h,g})for(int i=0;i<layer.Ids.Length;i++){
            int id=layer.Ids[i];
            x[id]=(double)layer.Mesh.Points[i].Y-layer.Original[i].Y;
            if(layer==g)weight[id]=1;
        }
        foreach(var layer in new[]{g,h,c}){
            var collision=(Collision)layer.Mesh;
            for(int j=0;j<collision.Parts;j++){
                int rec=72+72*j;
                int start=Bin.I(collision.Bytes,rec+60),count=Bin.I(collision.Bytes,rec+64);
                for(int i=start;i<start+count;i++){
                    var v=nodes[layer.Ids[i]];
                    v.Lower=Math.Max(v.Lower,Bin.F(collision.Bytes,rec+4)-layer.Original[i].Y);
                    v.Upper=Math.Min(v.Upper,Bin.F(collision.Bytes,rec+20)-layer.Original[i].Y);
                    if(Bin.I(collision.Bytes,rec+68)!=0)v.Locked=true;
                }
            }
        }
        foreach(var gate in plan.Gates.Where(r=>r.Arrival && r.Peer!=9))foreach(int i in gate.Faces)
            for(int k=0;k<3;k++)nodes[g.Ids[g.Faces[i][k]]].Locked=true;
        foreach(var i in g.Ids.Distinct()){
            V p=nodes[i].Point;
            if(x[i]>50 && p.X<2450 && p.X> -2150 && p.Z> -5700 && p.Z<2650)
                nodes[i].Upper=Math.Min(nodes[i].Upper,x[i]+5);
        }
        V bridgeWeights;
        int lower=g.Mesh.Support(new V(1234.60f,-1051.94f,-476.20f),10,out bridgeWeights);
        Bin.Check(lower>=0,"Missing lower bridge floor");
        for(int k=0;k<3;k++)nodes[g.Ids[g.Faces[lower][k]]].Locked=true;
        foreach(var v in nodes)if(v.Locked)x[v.Index]=0;
        RimDirections(g,.9998,.02f);
        RimDirections(m,.998,.055f);
        foreach(var t in g.Faces){
            var f=Gradient.Of(t,g.Original);
            if(f.Area<100 || Bin.I(g.Mesh.Bytes,72+72*t.Part+68)!=0)continue;
            double slope=Math.Sqrt(f.SlopeX*f.SlopeX+f.SlopeZ*f.SlopeZ);
            var center=(g.Original[t.A]+g.Original[t.B]+g.Original[t.C])*(1f/3);
            double limit=Math.Max(center.X> -900 && center.X<2450 && center.Z> -2100 && center.Z<650?1.86:1.36,slope+.04);
            for(int k=0;k<6;k++){
                double a=Math.Cos(Math.PI*k/6),b=Math.Sin(Math.PI*k/6);
                double value=a*f.SlopeX+b*f.SlopeZ;
                V q=f.X*(float)a+f.Z*(float)b;
                Add(g,t,q.X,q.Y,q.Z);
                Store(-limit-value,limit-value,"basin grade");
            }
        }
        Compare(g,g,0,5000,true);
        Compare(h,h,0,5000,true);
        Compare(c,c,0,5000,true);
        Compare(g,c,0,6000,true);
        Compare(g,m,14,17,false);
        Compare(g,m,78,21,false,true);
        Compare(g,h,35,165,false);
        foreach(var layer in new[]{g,h,c,m})foreach(var face in layer.Faces) {
            var v=layer.Original;
            var n=face.Cross(v);
            if(n.Y!=0 || n.Length<.001)continue;
            var a=v[face.A];var b=v[face.B];var c1=v[face.C];
            var axis=n.Unit;
            Add(layer,face,axis.X*(b.Z-c1.Z)+axis.Z*(c1.X-b.X),
                axis.X*(c1.Z-a.Z)+axis.Z*(a.X-c1.X),axis.X*(a.Z-b.Z)+axis.Z*(b.X-a.X));
            Store(-.999*n.Length,double.PositiveInfinity,"upright");
        }
        SeamTies(m);
        Bounds();
        var fixedY=new HashSet<int>();
        for(int i=0;i<g.Faces.Length;i++){
            int slot=FieldLayout.Slot((Collision)g.Mesh,i);
            if(slot!=15 && slot!=2 && slot!=9)continue;
            for(int k=0;k<3;k++){
                int j=g.Faces[i][k];var p=g.Original[j];
                if((p.X>450 && (p.X>700 || p.Z> -3550)) || (p.Z> -2010 && (p.X>55 || p.Z> -1510)) || g.Mesh.Points[j].Y!=LevelDesign.BasinY)continue;
                fixedY.Add(g.Ids[j]);
            }
        }
        foreach(int i in g.Ids.Distinct()){
            V p=nodes[i].Point;
            if(x[i]>80 && !nodes[i].Locked && p.X<1400 && p.X> -1950 && p.Z> -5400 &&
                (p.Z< -3050 || (p.X< -900 && p.Z<1900))){
                Add(i,1);Store(0,0,"shelf");
                var row=rows[rows.Count-1];row.Low=(x[i]-(p.X< -900?7:24))*row.Scale;row.High=(x[i]+4)*row.Scale;
            }
        }
        // Cap the exposed step where the upper terrace meets the old ford.
        // The lower sheet must still stay below the camera and upper sheet.
        int joins=0;
        foreach(var col in Enumerable.Range(0,g.Ids.Length).GroupBy(i=>new V(g.Original[i].X,0,g.Original[i].Z))){
            if(col.Key.X<650 || col.Key.X>1130 || col.Key.Z> -2540 || col.Key.Z< -3590 || col.Count()<2)continue;
            int a=col.OrderBy(i=>g.Original[i].Y).First(),b=col.OrderBy(i=>g.Original[i].Y).Last();
            double old=(double)g.Original[b].Y-g.Original[a].Y;
            if(old<200)continue;
            Add(g.Ids[b],1);Add(g.Ids[a],-1);Store(0,0,"ford");
            var edge=rows[rows.Count-1];
            edge.Low=(old*.01-old)*edge.Scale;edge.High=(11-old)*edge.Scale;
            joins++;
        }
        Bin.Check(joins==5,"Unexpected eastern ford seams");
        foreach(int i in fixedY){
            Bin.Check(!nodes[i].Locked,"Pinned landing conflicts with a platform");
            Add(i,1);Store(0,0,"arrival");
            var row=rows[rows.Count-1];row.Low=row.High=(LevelDesign.BasinY-nodes[i].Point.Y)*row.Scale;
        }
    }
    void RelaxLevel(){
        var all=rows.ToArray();
        var active=new List<Row>();
        var goal=(double[])x.Clone();
        var last=(double[])x.Clone();
        for(int pass=0;pass<32001;pass++){
            double worst=0;
            if(pass<240){
                double rate=.09*Math.Pow(1-pass/240.0,2);
                for(int i=0;i<x.Length;i++)x[i]+=(goal[i]-x[i])*rate;
            }
            if(pass%25==0 || pass<245){
                if(pass==250)last=(double[])x.Clone();
                if(pass>=275)for(int i=0;i<x.Length;i++){
                    double v=x[i];x[i]+=.85*(x[i]-last[i]);last[i]=v;
                }
                active.Clear();
                foreach(var row in all){
                    double error=row.Project(x);
                    if(error>0)active.Add(row);
                    if(error>worst){worst=error;Dominant=row.Kind;}
                }
            }else foreach(var row in active)worst=Math.Max(worst,row.Project(x));
            Passes++;Residual=worst;
            if(pass%25==0 && pass>270 && worst<.00015)break;
        }
        Bin.Check(Residual<.001 && rows.All(r=>Math.Abs(r.Error(x))<.002),
            "Unresolved level constraints on "+Dominant+" residual "+Residual);
        plan.LevelPasses+=Passes;plan.LevelResidual=Math.Max(plan.LevelResidual,Residual);
    }
    void ResolveBasin(){
        RelaxLevel();
        foreach(var v in nodes)x[v.Index]=v.Locked?0:Math.Max(v.Lower,Math.Min(v.Upper,x[v.Index]));
        foreach(var layer in new[]{plan.Ground,plan.Camera,plan.Shell,plan.Surface})
            for(int i=0;i<layer.Ids.Length;i++)layer.Mesh.Points[i].Y=(float)(layer.Original[i].Y+x[layer.Ids[i]]);
    }
}
}
