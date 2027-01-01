using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
struct V {
    public float X,Y,Z;
    public V(float x,float y,float z){X=x;Y=y;Z=z;}
    public static V Read(byte[] d,int o) { return new V(Bin.F(d,o),Bin.F(d,o+4),Bin.F(d,o+8)); }
    public void Write(byte[] d,int o) { Bin.Set(d,o,X);Bin.Set(d,o+4,Y);Bin.Set(d,o+8,Z); }
    public static V operator +(V a,V b){return new V(a.X+b.X,a.Y+b.Y,a.Z+b.Z);}
    public static V operator -(V a,V b){return new V(a.X-b.X,a.Y-b.Y,a.Z-b.Z);}
    public static V operator *(V a,float b){return new V(a.X*b,a.Y*b,a.Z*b);}
    public float Dot(V b){return X*b.X+Y*b.Y+Z*b.Z;}
    public V Cross(V b){return new V(Y*b.Z-Z*b.Y,Z*b.X-X*b.Z,X*b.Y-Y*b.X);}
    public float Length{get{return (float)Math.Sqrt(Dot(this));}}
    public V Unit{get{float l=Length;return l>1e-7f?this*(1/l):new V();}}
    public float DistanceXZ(V b){float x=X-b.X,z=Z-b.Z;return (float)Math.Sqrt(x*x+z*z);}
    public static V Min(V a,V b){return new V(Math.Min(a.X,b.X),Math.Min(a.Y,b.Y),Math.Min(a.Z,b.Z));}
    public static V Max(V a,V b){return new V(Math.Max(a.X,b.X),Math.Max(a.Y,b.Y),Math.Max(a.Z,b.Z));}
    public override string ToString(){return string.Format("{0:0.00}   {1:0.00}   {2:0.00}",X,Y,Z);}
}
struct Tri {
    public int A,B,C,Part;
    public Tri(int a,int b,int c,int part){A=a;B=b;C=c;Part=part;}
    public int this[int i]{get{return i==0?A:i==1?B:C;}}
    public V Cross(V[] p){return (p[B]-p[A]).Cross(p[C]-p[A]);}
    public V Low(V[] p){return V.Min(p[A],V.Min(p[B],p[C]));}
    public V High(V[] p){return V.Max(p[A],V.Max(p[B],p[C]));}
    public bool Changed(V[] p,V[] q){return !p[A].Equals(q[A]) || !p[B].Equals(q[B]) || !p[C].Equals(q[C]);}
    public bool Project(V[] p,V point,out V w) {
        V b=p[B]-p[A],c=p[C]-p[A],r=point-p[A];w=new V();
        float det=b.X*c.Z-b.Z*c.X;
        if(det>=-1e-6f)return false;
        float u=(r.X*c.Z-r.Z*c.X)/det,v=(b.X*r.Z-b.Z*r.X)/det;
        w=new V(1-u-v,u,v);
        return w.X>=-0.00002f && u>=-0.00002f && v>=-0.00002f;
    }
    public float Y(V[] p,V w){return p[A].Y*w.X+p[B].Y*w.Y+p[C].Y*w.Z;}
}
class Mesh {
    public byte[] Bytes;
    public Entry Member;
    public V[] Original,Points;
    public Tri[] Faces;
    public void Reset(){Points=(V[])Original.Clone();}
    public int Changes { get {int n=0;for(int i=0;i<Points.Length;i++)if(!Points[i].Equals(Original[i]))n++;return n;} }
    protected virtual int[] Candidates(V p){return null;}
    // Use double precision for the support lookup on the layered Steppe
    // surfaces. Near-coincident floors can trade places after float rounding.
    public int Support(V point,float maximum,out V weights) {
        double best=maximum;
        int winner=-1;
        weights=new V();
        var subset=Candidates(point);
        for(int k=0;k<(subset==null?Faces.Length:subset.Length);k++) {
            int id=subset==null?k:subset[k];
            var t=Faces[id];var a=Original[t.A];var b=Original[t.B];var c=Original[t.C];
            double bx=(double)b.X-a.X,bz=(double)b.Z-a.Z,cx=(double)c.X-a.X,cz=(double)c.Z-a.Z;
            double dx=(double)point.X-a.X,dz=(double)point.Z-a.Z;
            double det=bx*cz-cx*bz;
            if(det>=-1e-6)continue;
            double u=(dx*cz-dz*cx)/det,v=(bx*dz-bz*dx)/det,w=1-u-v;
            if(Math.Min(w,Math.Min(u,v))< -0.00002)continue;
            double y=a.Y+u*((double)b.Y-a.Y)+v*((double)c.Y-a.Y);
            double error=Math.Abs(point.Y-y);
            if(error>=best)continue;
            winner=id;best=error;
            weights=new V((float)w,(float)u,(float)v);
            if(error<0.0001)break;
        }
        return winner;
    }
    public int Closest(V point,float limit,out V weights) {
        int best=-1;weights=new V();
        int[] subset=Candidates(point);
        for(int k=0;k<(subset==null?Faces.Length:subset.Length);k++) {
            int j=subset==null?k:subset[k];
            var t=Faces[j];V w;
            if(!t.Project(Original,point,out w))continue;
            float dist=Math.Abs(t.Y(Original,w)-point.Y);
            if(dist<limit){limit=dist;best=j;weights=w;if(dist<0.0001f)break;}
        }
        return best;
    }
}
sealed partial class Collision:Mesh {
    int[][] cells;
    protected override int[] Candidates(V p) {
        return cells==null?null:cells[Cell(p.Z)*66+Cell(p.X)];
    }
    public int FaceAt,VertAt,Parts,Links,Grid,Boxes;
    public V[] Normals;
    public Collision(byte[] d,Entry entry) {
        Bytes=d;Member=entry;
        Bin.Check(d.Length>=144 && Bin.U(d,0)==0xff434253,"Unknown SBC header");
        Parts=Bin.H(d,16);Links=Bin.I(d,20);
        int nf=Bin.I(d,24),nv=Bin.I(d,28);
        checked {
            FaceAt=72+Parts*72+Links*10;
            VertAt=FaceAt+nf*32;
            Grid=VertAt+nv*16+Bin.H(d,18)*32+40;
            Bin.Check(Parts>0 && nf>0 && nv>0 && Links>=0 && VertAt+nv*16<=d.Length,"SBC range");
        }
        Original=new V[nv]; Normals=new V[nf]; Faces=new Tri[nf];
        for(int j=0;j<nv;j++)Original[j]=V.Read(d,VertAt+j*16);
        int face=0;
        for(int j=0;j<Parts;j++) {
            int a=72+j*72+52,start=Bin.I(d,a),count=Bin.I(d,a+4),v=Bin.I(d,a+8),size=Bin.I(d,a+12);
            Bin.Check(start==face && count>=0 && count<=nf-face && v>=0 && size>=0 && size<=nv-v,"SBC local domain");
            for(;face<start+count;face++) {
                int f=FaceAt+face*32;
                var t=new Tri(v+Bin.H(d,f+12),v+Bin.H(d,f+14),v+Bin.H(d,f+16),j);
                Bin.Check(Math.Max(t.A,Math.Max(t.B,t.C))<v+size,"SBC local index");
                Normals[face]=V.Read(d,f); Faces[face]=t;
                Bin.Check(Math.Abs(t.Cross(Original).Unit.Dot(Normals[face])-1)<0.0001f,"SBC normal mismatch at "+face);
            }
        }
        Bin.Check(face==nf,"Unaccounted SBC faces");Reset();
    }
    static int Cell(float x) { return Math.Max(0,Math.Min(65,(int)((x+10000)*66/20000))); }
    // For the two qualified streams the directed edge marker matches the distance
    // of the neighboring opposite vertex to the current face plane. Zero is special.
    byte Edge(int j,int k,int opposite,V[] p) {
        var t=Faces[j];
        float side=t.Cross(p).Unit.Dot(p[opposite]-p[t[k]]);
        return (byte)(side>5?4:2);
    }
    public int CheckEdges(byte[] output) {
        if(SteppeLayout)return CheckSteppeEdges(output);
        var sides=new Dictionary<long,List<int>>();
        int count=0;
        for(int i=0;i<Faces.Length;i++)for(int k=0;k<3;k++) {
            int a=Faces[i][k],b=Faces[i][(k+1)%3];
            long key=((long)Math.Min(a,b)<<32)+(uint)Math.Max(a,b);
            if(!sides.ContainsKey(key))sides[key]=new List<int>();
            sides[key].Add(i*3+k);
        }
        foreach(var edge in sides.Values)foreach(int id in edge) {
            int i=id/3,k=id%3,o=FaceAt+i*32+24+k;
            bool changed=Faces[i].Changed(Original,Points);
            if(Bytes[o]==0) {
                Bin.Check(output==null || !changed,"Protected boundary at "+Member.Leaf+" face "+i);
                continue;
            }
            Bin.Check(edge.Count==2,"Ambiguous shared edge");
            int peer=edge[0]==id?edge[1]:edge[0];
            int opposite=Faces[peer/3][(peer%3+2)%3];
            Bin.Check(Edge(i,k,opposite,Original)==Bytes[o],"Unsupported edge marker at "+i);
            count++;
            if(output!=null && (changed || Original[opposite].Y!=Points[opposite].Y))
                output[o]=Edge(i,k,opposite,Points);
        }
        return count;
    }
    // Only the pinned, single-part m01 ground and shell layouts are writable.
    public void CheckIndex() {
        if(SteppeLayout){CheckSteppeIndex();return;}
        var d=Bytes;
        Bin.Check(Parts==1 && Links==Faces.Length && Bin.Name(d,Grid-40,4)=="grco" &&
            Bin.H(d,Grid)==66 && Bin.H(d,Grid+2)==66 && Bin.H(d,Grid+4)==257,"Unqualified ground grid");
        int table=Grid+6,pool=table+66*66*8+4,count=Bin.I(d,pool-4);
        Boxes=checked(pool+count*2);
        Bin.Check(count>0 && Boxes+28L*Links+176==d.Length && Bin.Name(d,d.Length-176,4)=="BVHC","SBC grid tail");
        var expected=new List<int>[66*66];
        for(int i=0;i<expected.Length;i++)expected[i]=new List<int>();
        for(int j=0;j<Links;j++) {
            int box=Boxes+j*28;
            Bin.Check(Bin.I(d,box+12)==j && Bin.H(d,144+10*j)==j,"Non-identity ground link");
            V lo=V.Read(d,box),hi=V.Read(d,box+16);
            V dl=Faces[j].Low(Original)-lo,dh=hi-Faces[j].High(Original);
            foreach(float x in new[]{dl.X,dl.Y,dl.Z,dh.X,dh.Y,dh.Z})
                Bin.Check(Math.Min(Math.Abs(x-1),Math.Abs(x-2))<0.002f,"Unknown SBC padding");
            for(int z=Cell(lo.Z);z<=Cell(hi.Z);z++)
                for(int x=Cell(lo.X);x<=Cell(hi.X);x++)expected[z*66+x].Add(j);
        }
        int total=0;
        for(int i=0;i<expected.Length;i++) {
            int n=Bin.I(d,table+i*8),offset=Bin.I(d,table+i*8+4);
            Bin.Check(n==expected[i].Count && offset>=0 && offset<=count-n,"Grid occupancy mismatch at cell "+i);
            var actual=new HashSet<int>();
            for(int j=0;j<n;j++)actual.Add(Bin.H(d,pool+2*(offset+j)));
            Bin.Check(actual.SetEquals(expected[i]),"Grid links mismatch at cell "+i);total+=n;
        }
        Bin.Check(count==total,"Grid pool length");
        if(cells==null)cells=expected.Select(list=>list.ToArray()).ToArray();
        foreach(int offset in new[]{40,72,Grid-32,d.Length-160}) {
            V lo=V.Read(d,offset),hi=V.Read(d,offset+16);
            Bin.Check(lo.X==-10000 && lo.Z==-10000 && hi.X==10000 && hi.Z==10000 &&
                lo.Y==Original.Min(v=>v.Y) && hi.Y==Original.Max(v=>v.Y),"Unknown part bounds");
        }
    }
    public bool TiltAllowed(int j,V normal) {
        bool oldSteep=Normals[j].Y<0.62f;
        // A thin pre-existing shell face can steepen slightly on a negative stroke.
        // Limit that case by both angular change and retained vertical component.
        bool smallTilt=normal.Y>=0.78f*Normals[j].Y && normal.Dot(Normals[j])>0.99863f;
        return normal.Y>0 && (oldSteep ? (normal.Y>=Normals[j].Y && normal.Dot(Normals[j])>0.98f) || smallTilt :
            normal.Y>=0.62f && normal.Dot(Normals[j])>0.88f);
    }
    public byte[] Encode() {
        CheckIndex();
        var d=(byte[])Bytes.Clone();
        float low=Bin.F(d,44),high=Bin.F(d,60);
        for(int i=0;i<Points.Length;i++)if(Points[i].Y!=Original[i].Y) {
            Bin.Check(Points[i].Y>low && Points[i].Y<high && Original[i].Y>low && Original[i].Y<high,"Edit would change global SBC bounds");
            Bin.Set(d,VertAt+i*16+4,Points[i].Y);
        }
        for(int j=0;j<Faces.Length;j++) {
            var t=Faces[j];if(!t.Changed(Original,Points))continue;
            var normal=t.Cross(Points).Unit;
            Bin.Check(TiltAllowed(j,normal),"Steep or inverted SBC face "+j);
            normal.Write(d,FaceAt+j*32);
            int box=SteppeLayout?FaceBoxes[j]:Boxes+j*28;
            float padLow=(float)Math.Round(t.Low(Original).Y-Bin.F(d,box+4));
            float padHigh=(float)Math.Round(Bin.F(d,box+20)-t.High(Original).Y);
            Bin.Set(d,box+4,t.Low(Points).Y-padLow);
            Bin.Set(d,box+20,t.High(Points).Y+padHigh);
        }
        CheckEdges(d);
        var check=new Collision(d,Member){SteppeLayout=SteppeLayout};check.CheckIndex();check.CheckEdges(null);
        Bin.Check(check.Original.SequenceEqual(Points),"SBC reparse mismatch");
        return d;
    }
}
}
