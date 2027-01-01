using System;

namespace Terrain {
// Within each XZ overlap the original height gap is affine. Intersect that
// polygon with both height limits as well. The extrema of displacement can
// occur on a new cut edge even if no original corner lies inside the band.
sealed class ContactPolygon {
    public struct Point {
        public double B,C,V,W,Gap;
        public V Ground {get{return new V((float)(1-B-C),(float)B,(float)C);}}
        public V Other {get{return new V((float)(1-V-W),(float)V,(float)W);}}
        public double Side(int n,double cutoff) {
            switch(n) {
                case 0:return V;
                case 1:return W;
                case 2:return 1-V-W;
                case 3:return cutoff-Gap;
                default:return cutoff+Gap;
            }
        }
        public Point Lerp(Point p,double t) {
            return new Point{B=B+t*(p.B-B),C=C+t*(p.C-C),V=V+t*(p.V-V),W=W+t*(p.W-W),Gap=Gap+t*(p.Gap-Gap)};
        }
    }
    // Clipping a triangle by five half-planes produces at most eight points.
    Point[] polygon=new Point[12],scratch=new Point[12];
    public Point this[int i]{get{return polygon[i];}}
    public double ProjectedArea(int count,Tri t,V[] g) {
        double twice=0;
        for(int k=0;k<count;k++) {
            var a=polygon[k];var b=polygon[(k+1)%count];
            twice+=a.B*b.C-a.C*b.B;
        }
        return Math.Abs(twice)*Gradient.Of(t,g).Area;
    }
    public int Collect(Tri t,V[] g,Tri u,V[] other,double cutoff) {
        V a=other[u.A],b=other[u.B],c=other[u.C];
        double bx=(double)b.X-a.X,bz=(double)b.Z-a.Z,cx=(double)c.X-a.X,cz=(double)c.Z-a.Z;
        double det=bx*cz-cx*bz;
        if(det>=-1e-6 || t.Cross(g).Y<=1e-6f)return 0;
        for(int k=0;k<3;k++) {
            V p=g[t[k]];
            double x=(double)p.X-a.X,z=(double)p.Z-a.Z;
            double v=(x*cz-z*cx)/det,w=(bx*z-bz*x)/det;
            polygon[k]=new Point{B=k==1?1:0,C=k==2?1:0,V=v,W=w,
                Gap=(double)p.Y-a.Y-v*((double)b.Y-a.Y)-w*((double)c.Y-a.Y)};
        }
        int count=3;
        for(int side=0;side<5 && count>0;side++) {
            int n=0;
            Point last=polygon[count-1];
            double before=last.Side(side,cutoff);
            for(int k=0;k<count;k++) {
                var next=polygon[k];
                double now=next.Side(side,cutoff);
                if((before<0 && now>0) || (before>0 && now<0))
                    scratch[n++]=last.Lerp(next,before/(before-now));
                if(now>=0)scratch[n++]=next;
                last=next;before=now;
            }
            var temp=scratch;scratch=polygon;polygon=temp;count=n;
        }
        return count;
    }
}
}
