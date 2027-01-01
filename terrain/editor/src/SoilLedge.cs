using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Stations along the chord of the long lower ledge in Area 02. The
// ordinates are the offsets into the landing. Rise is relative to the
// low sheet, so a sloping meadow still has the same take-off height.
static class SoilLedge {
    internal const int End=8;
    internal static readonly float[] Run={0,.1317512f,.2670355f,.3999726f,.5616518f,.6811968f,.7684091f,.8805728f,1};
    internal static readonly float[] Inset={0,.0662485f,.1283187f,.1936184f,.2026739f,.1703974f,.1266477f,.0580613f,0};
    internal static readonly float[] Lift={0,69.7474f,85.72859f,100,100,100,100,76.43927f,0};
    // Ease the top into the bank behind it without changing the front.
    internal static readonly float[] Landing={0,50,70,89,96,91,79,67,0};
    static readonly byte[] body={4,0,0,2,1,0,0,0,0,4,0,0};
    static readonly byte[] tip={6,0,0,2,1,0,0,0,0,4,0,0};
    static readonly byte[] cap={247,4,0,2,0,0,0,0,1,0,1,0};
    // Keep each target's opaque bytes. The action headers match the
    // two native wall layers. A tip closes to a point at ground height.
    internal static byte[] Actions(Collision c,int wall,int rail,bool includeCap){
        var raw=c.Bytes;
        int attr=c.VertAt+16*c.Original.Length;
        byte[][] headers=includeCap?new[]{body,cap,tip}:new[]{body,tip};
        var extra=new byte[32*headers.Length];
        for(int j=0;j<headers.Length;j++){
            int template=headers[j]==cap?rail:wall;
            Buffer.BlockCopy(raw,attr+32*template,extra,32*j,32);
            Buffer.BlockCopy(headers[j],0,extra,32*j,12);
        }
        return extra;
    }
    internal static void Walls(StepSbc fit,int template,int cap,V[] low,V[] high){
        var c=fit.Source;
        int start=Bin.H(c.Bytes,18);
        if(fit.Actions.Length==0)fit.Actions=SoilLedge.Actions(c,template,cap,false);
        int attr=c.VertAt+16*c.Original.Length;
        Bin.Check(c.Bytes[attr+32*template]==4 && c.Bytes[attr+32*cap]==247,"Unexpected ledge slots");
        var up=new V(0,200,0);
        int bottom=0,lip=0,rim=0,top=0;
        for(int i=0;i<=End;i++){
            V q=low[i],p=high[i];
            bool end=i==0 || i==End;
            int a=fit.Add(end?q:q-up),b=end?a:fit.Add(p);
            int r=fit.Add(p),h=fit.Add(p+up);
            if(i>0){
                int body=start+((i==1 || end)?1:0);
                if(bottom!=lip)fit.Face(bottom,lip,b,body);
                if(a!=b)fit.Face(bottom,b,a,body);
                fit.Face(rim,r,h,cap);fit.Face(rim,h,top,cap);
            }
            bottom=a;lip=b;rim=r;top=h;
        }
    }
    internal static void Face(SurfacePatch face,bool stone,V[] low,V[] high){
        int last=0;float u=0;
        for(int i=0;i<=End;i++){
            V q=low[i],p=high[i];
            if(i>0)u+=p.DistanceXZ(high[i-1])/(stone?740:620);
            int k=face.Vertex(q-new V(0,stone?10:4,0),new V(u,-.66f,0),
                stone?new V(39,28,26):new V(37,39,31));
            face.Vertex(p,new V(u,-.66f+(p.Y-q.Y+5)/470,0),
                stone?new V(76,59,50):new V(72,74,64));
            if(i>0)face.Quad(last,last+1,k+1,k);
            last=k;
        }
    }
}

sealed partial class LowStep {
    // The original bank and meadow cuts keep their outer boundaries.
    // A fan covers the low side of the arc. The high edge is duplicated
    // across a vertical ribbon and joins the flat via a second row.
    sealed class Curved {
        const int End=SoilLedge.End;
        internal readonly List<V> Verts=new List<V>();
        internal readonly List<Tri> Tris=new List<Tri>();
        readonly int[] low=new int[End+1],high=new int[End+1],rear=new int[End+1];
        internal readonly int Center;
        int Add(V p){Verts.Add(p);return Verts.Count-1;}
        void Face(int a,int b,int c){
            if(a==b || b==c || c==a)return;
            var u=Verts[a];var n=(Verts[b]-u).Cross(Verts[c]-u);
            Bin.Check(n.Y>1 && n.Unit.Y>.64f,"Invalid earth ramp "+a+"/"+b+"/"+c+" "+u+" "+n.Unit.Y);
            Tris.Add(new Tri(a,b,c,0));
        }
        internal Curved(V[] ring,bool stone,bool jump=false){
            V a=ring[A],d=ring[D],edge=d-a;
            edge.Y=0;
            V back=new V(-edge.Z,0,edge.X);
            V[] rim=ring.Take(7).ToArray();
            Func<V,float,V> at=(p,h)=>{
                p.Y=(stone?a.Y:LevelDesign.MeadowBed(p)+.47f)+h;return p;
            };
            // Keep all seven attachment indices. The two low anchors
            // lie in front of the chord to ease the approach at the ends.
            rim[LowB]=at(a+edge*(stone?.24f:.22f)-back.Unit*113,0);
            rim[LowC]=at(a+edge*(stone?.71f:.82f)-back.Unit*113,0);
            rim[E]=at(a+back.Unit*(stone?435:442),0);
            // Narrow only the return at the west bank to clear the wider bridge approach.
            rim[F]=at(d+back.Unit*(stone?408:431)-edge.Unit*(stone && d.X<0?(jump?156:24):0),0);
            Verts.AddRange(rim);
            low[0]=high[0]=A;low[End]=high[End]=D;
            rear[0]=E;rear[End]=F;
            for(int i=1;i<End;i++){
                float t=SoilLedge.Run[i],h=SoilLedge.Lift[i];
                V p=a+edge*t+back*SoilLedge.Inset[i];
                low[i]=Add(at(p,0));high[i]=Add(at(p,h));
                V q=rim[E]+(rim[F]-rim[E])*t;
                q=q-back.Unit*(q.DistanceXZ(a+edge*t)*.42f-back.Length*SoilLedge.Inset[i]*.37f);
                rear[i]=Add(at(q,SoilLedge.Landing[i]));
            }
            for(int i=0;i<End;i++){
                int anchor=i<4?LowB:LowC;
                Face(low[i],low[i+1],anchor);
                if(i==0){
                    Face(high[i],rear[i],high[i+1]);
                    Face(high[i+1],rear[i],rear[i+1]);
                }else{
                    Face(high[i],rear[i],rear[i+1]);
                    Face(high[i],rear[i+1],high[i+1]);
                }
                Face(rear[i],I,rear[i+1]);
            }
            Face(LowB,low[4],LowC);
            if(!stone){
                // Keep the surveyed G00 and shell centre at its source XZ.
                // Split the containing facet at that point. The placement
                // record still belongs to the original centre vertex.
                V p=ring[P],w;
                var v=Verts.ToArray();
                int index=Tris.FindIndex(t=>t.Project(v,p,out w));
                Bin.Check(index>=0,"Missing meadow centre");
                var tri=Tris[index];
                Bin.Check(tri.Project(v,p,out w) && Math.Min(w.X,Math.Min(w.Y,w.Z))>.04f,
                    "Meadow centre too close to a seam");
                p.Y=tri.Y(v,w);
                Center=Add(p);Tris.RemoveAt(index);
                Face(tri.A,tri.B,Center);Face(tri.B,tri.C,Center);Face(tri.C,tri.A,Center);
            }
        }
        public V[] LowRow {get{return low.Select(i=>Verts[i]).ToArray();}}
        public V[] HighRow {get{return high.Select(i=>Verts[i]).ToArray();}}
        public V[] ReturnRow {get{return rear.Select(i=>Verts[i]).ToArray();}}
        public V[] Loop {get{return Verts.Take(7).ToArray();}}
        public void Contacts(LedgeGround contact){
            for(int j=1;j<End;j++)contact.Add(Verts[low[j]],Verts[high[j]]);
        }
        public void AddFaces(StepSbc fit,List<Tri> faces,List<int> slots,int slot){
            var ids=Verts.Select(p=>fit.Add(p)).ToArray();
            foreach(var t in Tris){
                faces.Add(new Tri(ids[t.A],ids[t.B],ids[t.C],0));
                slots.Add(slot);
            }
        }
        public void Walls(StepSbc fit,int template,int cap){
            SoilLedge.Walls(fit,template,cap,low.Select(i=>Verts[i]).ToArray(),high.Select(i=>Verts[i]).ToArray());
        }
        public void Paint(SurfacePatch face,SurfacePatch top,bool stone){
            // Existing soil covers the entire low fan. Reusing it avoids
            // two nearly coincident draws (the meadow gap is under 0.06).
            var roof=Tris.Where(t=>!new[]{t.A,t.B,t.C}.Any(k=>k==LowB || k==LowC)).ToArray();
            var ids=new int[Verts.Count];
            foreach(int j in roof.SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct().OrderBy(i=>i)){
                var p=Verts[j];float h=p.Y-(stone?Verts[A].Y:LevelDesign.MeadowBed(p));
                float light=78+18*h/100+6*(float)Math.Sin(p.X*.007+p.Z*.003);
                ids[j]=stone?top.Vertex(p,new V(.6f+p.X/792,-p.Z/770,0),new V(light,light-14,light-18)):
                    top.Vertex(p,new V(19.88f+p.X/670+p.Z/3500,-33.91f-p.Z/727+p.X/5300,0),new V(light,light,light-2));
            }
            foreach(var t in roof)top.Face(ids[t.A],ids[t.B],ids[t.C]);
            SoilLedge.Face(face,stone,low.Select(i=>Verts[i]).ToArray(),high.Select(i=>Verts[i]).ToArray());
        }
    }
    Curved curve;
    internal void Contacts(LedgeGround ground){curve.Contacts(ground);}
}
}
