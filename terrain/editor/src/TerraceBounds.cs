using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    static bool TerraceStream(string leaf) {
        return new[]{"m01a04d","m01a06d","m01a07d","m01a08d","m01a09d"}.Any(n=>
            new[]{"g00","w00","g00-shell","w00-shell","cam"}.Any(k=>leaf==n+"-a-"+k));
    }

    // The reviewed grids are 2D. All XZ references can be preserved on
    // these grades. Extend the height envelope on every enclosing BVHC
    // lane, including duplicates and ancestors of a moving switch part.
    void ExpandTerraceBounds(byte[] d,bool bridgeCamera) {
        int grid=Grid-40;
        var envelopes=new List<Tuple<V,V,float,float>>();
        float bottom=Bin.F(d,44),top=Bin.F(d,60);
        for(int j=0;j<Parts;j++){
            int at=72+72*j;
            V lo=V.Read(Bytes,at),hi=V.Read(Bytes,at+16);
            int start=Bin.I(d,at+60),end=start+Bin.I(d,at+64);
            float lower=lo.Y,upper=hi.Y;
            if(bridgeCamera && Bin.I(d,at+68)==0){
                Bin.Check(Member.Leaf=="m01a04d-a-cam","Unknown bridge camera");
                // Reserve headroom for the abutments inserted after this pass.
                upper=Math.Max(upper,760);
            }
            for(int i=start;i<end;i++){
                lower=Math.Min(lower,Points[i].Y);upper=Math.Max(upper,Points[i].Y);
            }
            Bin.Check(Bin.Name(d,grid,4)=="grco" && V.Read(Bytes,grid+8).Equals(lo) &&
                V.Read(Bytes,grid+24).Equals(hi),"Grid envelope mismatch");
            if(lower<lo.Y || upper>hi.Y){
                envelopes.Add(Tuple.Create(lo,hi,lower,upper));
                Bin.Set(d,at+4,lower);Bin.Set(d,at+20,upper);
                Bin.Set(d,grid+12,lower);Bin.Set(d,grid+28,upper);
                bottom=Math.Min(bottom,lower);top=Math.Max(top,upper);
            }
            int count=grid+46+8*Bin.H(d,grid+40)*Bin.H(d,grid+42);
            grid=count+4+2*Bin.I(d,count)+28*Bin.I(d,at+48);
        }
        Bin.Check(Bin.Name(d,grid,4)=="BVHC" && grid+64+112*Bin.I(d,grid+48)==d.Length,"Unknown part tree");
        Bin.Set(d,44,bottom);Bin.Set(d,60,top);Bin.Set(d,grid+20,bottom);Bin.Set(d,grid+36,top);
        foreach(var limit in envelopes) {
            bool exact=false;
            for(int block=grid+64;block<d.Length;block+=112)for(int lane=block+16;lane<block+32;lane+=4){
                V a=new V(Bin.F(Bytes,lane),Bin.F(Bytes,lane+16),Bin.F(Bytes,lane+32));
                V b=new V(Bin.F(Bytes,lane+48),Bin.F(Bytes,lane+64),Bin.F(Bytes,lane+80));
                if(!V.Min(a,limit.Item1).Equals(a) || !V.Max(b,limit.Item2).Equals(b))continue;
                exact|=a.Equals(limit.Item1) && b.Equals(limit.Item2);
                Bin.Set(d,lane+16,Math.Min(Bin.F(d,lane+16),limit.Item3));
                Bin.Set(d,lane+64,Math.Max(Bin.F(d,lane+64),limit.Item4));
            }
            Bin.Check(exact,"Unresolved height lane on "+Member.Leaf);
        }
    }
}

sealed partial class LevelDesign {
    // With fixed XZ, the area vector projected onto its original normal
    // is affine in the three elevations. Project only the exceptional
    // skinny triangles back into its positive half space.
    sealed class Turn {
        public int A,B,C;
        public double X,Y,Z,Need;
    }
    internal static void KeepFacing(Mesh m,HashSet<V> pinned=null,Dictionary<V,V> joins=null,double margin=.0015,HashSet<V> fitted=null){
        var ids=new Dictionary<V,int>();
        var index=new int[m.Points.Length];
        var y=new double[index.Length];
        for(int i=0;i<index.Length;i++){
            int j;
            V key;
            if(joins==null || !joins.TryGetValue(m.Original[i],out key))key=m.Original[i];
            if(!ids.TryGetValue(key,out j)){
                j=ids.Count;ids[key]=j;y[j]=m.Points[i].Y;
            }
            index[i]=j;
        }
        var fixedY=pinned==null && fitted==null?null:new bool[index.Length];
        // Contacts on the new floor are fixed at their fitted Y. Pins on
        // unchanged scenery retain their source coordinates instead.
        if(fitted!=null)foreach(var entry in ids)if(fitted.Contains(entry.Key))fixedY[entry.Value]=true;
        if(pinned!=null)foreach(var p in pinned){
            int j=ids[p];fixedY[j]=true;y[j]=p.Y;
        }
        var tests=new List<Turn>();
        foreach(var t in m.Faces){
            V n=t.Cross(m.Original);
            if(n.Length<.001)continue;
            V a=m.Original[t.A],b=m.Original[t.B],c=m.Original[t.C];
            V g=new V(n.X*(b.Z-c.Z)+n.Z*(c.X-b.X),n.X*(c.Z-a.Z)+n.Z*(a.X-c.X),n.X*(a.Z-b.Z)+n.Z*(b.X-a.X));
            double len=g.Length;
            if(len<1e-8)continue;
            double goal=margin*n.Dot(n)-n.Y*n.Y;
            // Use an absolute margin as well when cancellation costs a ULP.
            tests.Add(new Turn{A=index[t.A],B=index[t.B],C=index[t.C],
                X=g.X/len,Y=g.Y/len,Z=g.Z/len,Need=goal/len+.002});
        }
        for(int pass=0;pass<1400;pass++){
            double peak=0;
            foreach(var t in tests){
                double gap=t.Need-(t.X*y[t.A]+t.Y*y[t.B]+t.Z*y[t.C]);
                if(gap<=0)continue;
                if(fixedY==null){y[t.A]+=gap*t.X;y[t.B]+=gap*t.Y;y[t.C]+=gap*t.Z;}
                else {
                    // Project onto the free coordinates only. A repeated
                    // vertex on the suspended sheet must stay exactly fixed.
                    double a=fixedY[t.A]?0:t.X,b=fixedY[t.B]?0:t.Y,c=fixedY[t.C]?0:t.Z;
                    double d=a*a+b*b+c*c;if(d<1e-12)continue;
                    double amount=gap/d;
                    y[t.A]+=amount*a;y[t.B]+=amount*b;y[t.C]+=amount*c;
                }
                peak=Math.Max(peak,gap);
            }
            if(peak<.00006)break;
        }
        for(int i=0;i<index.Length;i++)m.Points[i].Y=(float)y[index[i]];
    }
}
}
