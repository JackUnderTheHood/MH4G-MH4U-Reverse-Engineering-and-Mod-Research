using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // A visual triangle may span several collision triangles. Checking the
    // three endpoints alone misses lifted interiors and floating aprons.
    struct Contact {
        internal int A,B,C;
        internal V W;
        internal float Floor,Tolerance;
    }
    internal static void FitContacts(Model m,AreaSurface surface,HashSet<V> fixedY,HashSet<V> seated,int code){
        var roots=new Dictionary<V,int>();
        var index=new int[m.Points.Length];
        var hold=new bool[index.Length];
        var y=new float[index.Length];
        for(int i=0;i<index.Length;i++){
            var p=m.Original[i];
            int j;
            if(!roots.TryGetValue(p,out j)){
                roots.Add(p,j=i);
                y[i]=m.Points[i].Y;
                hold[i]=fixedY.Contains(p) || seated.Contains(p);
            }
            index[i]=j;
        }
        var rows=new List<Contact>();
        foreach(var face in m.Faces){
            V n=face.Cross(m.Original);
            if(n.Y<25 || n.Y<.55f*n.Length)continue;
            int a=index[face.A],b=index[face.B],c=index[face.C];
            if(hold[a] && hold[b] && hold[c])continue;
            V u=m.Original[face.A],v=m.Original[face.B],w=m.Original[face.C];
            float width=Math.Max(u.DistanceXZ(v),Math.Max(v.DistanceXZ(w),w.DistanceXZ(u)));
            bool dense=code/100==4 || code%100==1 || code%100==4;
            int size=Math.Max(2,Math.Min(dense?80:44,(int)Math.Ceiling(width/(dense?32:58))));
            for(int j=0;j<size;j++)for(int k=0;k<size-j;k++){
                float l=(j+.32f)/size,r=(k+.32f)/size,z=1-l-r;
                V p=u*l+v*r+w*z;
                V weight;
                int f=surface.Support(p,55,out weight);
                if(f<0)continue;
                Tri t=surface.Faces[f];
                float old=t.Y(surface.Original,weight),to=t.Y(surface.Points,weight);
                float diff=Math.Abs(p.Y-old);
                float tol=Math.Max(8,diff+9);
                rows.Add(new Contact{A=a,B=b,C=c,W=new V(l,r,z),Floor=to,Tolerance=tol});
            }
        }
        var d=new double[y.Length];var weightSum=new double[y.Length];
        for(int iteration=0;iteration<36;iteration++){
            Array.Clear(d,0,d.Length);Array.Clear(weightSum,0,d.Length);
            double peak=0;
            foreach(var row in rows){
                V q=row.W;
                int a=row.A,b=row.B,c=row.C;
                double gap=row.Floor-(y[a]*q.X+y[b]*q.Y+y[c]*q.Z);
                double error=Math.Abs(gap)-row.Tolerance;
                if(error<=0)continue;
                if(hold[a])q.X=0;if(hold[b])q.Y=0;if(hold[c])q.Z=0;
                double mass=q.Dot(q);
                if(mass<.04)continue;
                double push=error*Math.Sign(gap),score=error*error;
                d[a]+=score*q.X*push;weightSum[a]+=score*q.X;
                d[b]+=score*q.Y*push;weightSum[b]+=score*q.Y;
                d[c]+=score*q.Z*push;weightSum[c]+=score*q.Z;
            }
            for(int i=0;i<y.Length;i++)if(weightSum[i]>0){
                double step=d[i]/weightSum[i];
                y[i]+=(float)(step*.72);
                peak=Math.Max(peak,Math.Abs(step));
            }
            if(peak<.025)break;
        }
        for(int i=0;i<index.Length;i++)m.Points[i].Y=y[index[i]];
        LevelDesign.KeepFacing(m,fixedY,margin:.002,fitted:seated);
    }
}
}
