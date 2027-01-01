using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// Lowering the floor lengthens the ruins on both sides of the climb.
// Find each connected UV chart in the original strip. The packed vertex
// index separates seams even if the 3D positions are identical.
static class VineWalls {
    static int Root(int[] roots,int k){
        while(roots[k]!=k){roots[k]=roots[roots[k]];k=roots[k];}
        return k;
    }
    static double Cross(V a,V b){return (double)a.X*b.Y-(double)b.X*a.Y;}
    static V Derivative(Model m,IEnumerable<Tri> faces){
        V sum=new V();float weight=0;
        foreach(var t in faces){
            var n=t.Cross(m.Original);
            float area=n.Length,growth=t.Cross(m.Points).Length-area*1.26f;
            if(area<100 || growth<0 || Math.Abs(n.Y)>area*.8f)continue;
            var a=m.Original[t.A];var uv=m.UV[t.A];
            var d=((m.UV[t.B]-uv)*(m.Original[t.C]-a).Cross(n).Y+
                   (m.UV[t.C]-uv)*n.Cross(m.Original[t.B]-a).Y)*(1/n.Dot(n));
            if(d.Length>.0035f)continue;
            sum+=d*growth;weight+=growth;
        }
        return weight>15000?sum*(1/weight):new V();
    }
    static void Chart(Model m,byte[] data,Tri[] faces,double[] shifts){
        var axis=Derivative(m,faces);
        if(axis.Length<.00018f)return;
        var ids=faces.SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct().ToArray();
        foreach(var i in ids)shifts[i]=m.Points[i].Y-m.Original[i].Y;
        // A displacement parallel to one UV axis gives an affine signed
        // area for every triangle. Constrain only vertices that can move.
        // The far side of each chart retains its exact original coordinates.
        for(int pass=0;pass<96;pass++){
            bool done=true;
            foreach(var t in faces){
                V a=m.UV[t.A],b=m.UV[t.B],c=m.UV[t.C];
                double area=Cross(b-a,c-a);
                if(Math.Abs(area)<1e-8)continue;
                double x=m.Original[t.A].Y==m.Points[t.A].Y?0:Cross(axis,b-c)/area;
                double y=m.Original[t.B].Y==m.Points[t.B].Y?0:Cross(axis,c-a)/area;
                double z=m.Original[t.C].Y==m.Points[t.C].Y?0:Cross(axis,a-b)/area;
                double gap=-.35-x*shifts[t.A]-y*shifts[t.B]-z*shifts[t.C];
                if(gap<=.00001)continue;
                double d=gap/(x*x+y*y+z*z);
                shifts[t.A]+=x*d;shifts[t.B]+=y*d;shifts[t.C]+=z*d;
                done=false;
            }
            if(done)break;
        }
        Func<int,V> uv=i=>m.UV[i]+axis*(float)shifts[i];
        // Protect thin UV islands against the final rounding to float.
        foreach(var t in faces){
            double a=Cross(m.UV[t.B]-m.UV[t.A],m.UV[t.C]-m.UV[t.A]);
            if(Math.Abs(a)>.000001 && !(Cross(uv(t.B)-uv(t.A),uv(t.C)-uv(t.A))/a>.5))return;
        }
        foreach(int i in ids)if(shifts[i]!=0){
            V p=uv(i);
            Bin.Set(data,m.Offset[i]+16,p.X);Bin.Set(data,m.Offset[i]+20,p.Y);
        }
    }
    public static void Fit(Model m,byte[] data,params int[] groups){
        var roots=Enumerable.Range(0,m.Points.Length).ToArray();
        var shifts=new double[roots.Length];
        var faces=m.Faces.Where(t=>groups.Contains(t.Part)).ToArray();
        foreach(var t in faces){
            int a=Root(roots,t.A);
            roots[Root(roots,t.B)]=a;roots[Root(roots,t.C)]=a;
        }
        foreach(var chart in faces.GroupBy(t=>Root(roots,t.A)))Chart(m,data,chart.ToArray(),shifts);
    }
}
}
