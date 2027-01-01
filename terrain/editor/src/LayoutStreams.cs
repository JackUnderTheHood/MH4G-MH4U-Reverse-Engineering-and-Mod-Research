using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class Collision {
    // The field writer receives a coordinated multi-layer solution. The brush
    // writer keeps its own narrower index and fixed-endpoint rules.
    internal byte[] EncodeField(bool eastLip=false,bool levelRoom=false,bool terrace=false,bool bridgeCamera=false,bool seaway=false,bool areaSet=false) {
        Bin.Check(SteppeLayout && FaceBoxes!=null && Bin.I(Bytes,4)==2010091000,
            "Unverified field stream "+Member.Leaf);
        if(areaSet)Bin.Check(levelRoom && !eastLip && !terrace && !bridgeCamera && !seaway &&
            AreaCatalog.Layer(Member.Leaf),"Unexpected area collision");
        else if(seaway)Bin.Check(levelRoom && !eastLip && !terrace && !bridgeCamera && Parts==1 &&
            SeawayRoom.LayerNames.Any(key=>Member.Leaf=="m04a03d-a-"+key || Member.Leaf=="m04a09d-a-"+key),"Unexpected Seaway stream");
        else if(terrace)Bin.Check(levelRoom && !eastLip && TerraceStream(Member.Leaf),"Unexpected terrace stream");
        else if(levelRoom)Bin.Check(!eastLip && (Member.Leaf.StartsWith("m01a04d-a-") ||
            Member.Leaf=="m01a07d-a-w00" || Member.Leaf=="m01a07d-a-w00-shell"),"Unexpected level layer");
        var d=(byte[])Bytes.Clone();
        if(terrace || seaway || areaSet)ExpandTerraceBounds(d,bridgeCamera);
        for(int k=0;k<Parts;k++) {
            int rec=72+k*72;
            bool frozen=Bin.I(Bytes,rec+68)!=0;
            bool rock=frozen && areaSet && AreaFit.RigidRock(this,k);
            int start=Bin.I(Bytes,rec+60),end=start+Bin.I(Bytes,rec+64);
            for(int i=start;i<end;i++){
                var p=Points[i];var q=Original[i];
                Bin.Check(p.X==q.X && p.Z==q.Z && p.Y>=Bin.F(d,rec+4) && p.Y<=Bin.F(d,rec+20)
                    && (!frozen || rock || p.Y==q.Y || (terrace && (Member.Leaf.StartsWith("m01a04d-a-") || UnderstoryPart(k,p,q))) || (eastLip && Causeway.IsCap(this,i) && p.Y==q.Y-155)),"Outside active SBC part on "+Member.Leaf+" vertex "+i);
                if(p.Y!=q.Y)Bin.Set(d,VertAt+16*i+4,p.Y);
            }
        }
        int first=72+Parts*72;
        for(int k=0;k<Parts;k++) {
            int rec=72+k*72;
            int start=Bin.I(Bytes,rec+44),end=start+Bin.I(Bytes,rec+48),baseFace=Bin.I(Bytes,rec+52);
            for(int i=start;i<end;i++){
                int at=first+10*i;
                int a=baseFace+Bin.H(Bytes,at),b=Bin.H(Bytes,at+2),box=FaceBoxes[a];
                var t=Faces[a];
                float oldLo=t.Low(Original).Y,oldHi=t.High(Original).Y;
                float lo=t.Low(Points).Y,hi=t.High(Points).Y;
                if(b!=65535){
                    var other=Faces[baseFace+b];
                    oldLo=Math.Min(oldLo,other.Low(Original).Y);oldHi=Math.Max(oldHi,other.High(Original).Y);
                    lo=Math.Min(lo,other.Low(Points).Y);hi=Math.Max(hi,other.High(Points).Y);
                }
                if(lo!=oldLo)Bin.Set(d,box+4,lo-(float)Math.Round(oldLo-Bin.F(Bytes,box+4)));
                if(hi!=oldHi)Bin.Set(d,box+20,hi+(float)Math.Round(Bin.F(Bytes,box+20)-oldHi));
            }
        }
        for(int i=0;i<Faces.Length;i++){
            var t=Faces[i];
            if(!t.Changed(Original,Points))continue;
            var normal=t.Cross(Points).Unit;
            // A plane can replace a steep positive face. XZ is invariant.
            // Strictly positive projected area prevents a floor inversion.
            bool level=levelRoom && normal.Length>.9999f &&
                normal.Dot(Normals[i])>0 &&
                (Normals[i].Y*normal.Y>0 || (Normals[i].Y==0 && normal.Dot(Normals[i])>.99f));
            Bin.Check(level || normal.Dot(Normals[i])>.64f,"Unsafe turn on "+Member.Leaf+" face "+i);
            normal.Write(d,FaceAt+32*i);
        }
        CheckSteppeEdges(d,false);
        var check=InspectField(d,Member);
        Bin.Check(check.Original.SequenceEqual(Points) && check.Faces.SequenceEqual(Faces),"SBC field reparse");
        return d;
    }
    internal static Collision InspectField(byte[] bytes,Entry e) {
        var result=new Collision(bytes,e){SteppeLayout=true};
        result.CheckIndex();result.CheckEdges(null);
        return result;
    }
}
static class FieldStreams {
    public static void U16(byte[] d,int o,int value) {
        Bin.Check(value>=0 && value<=65535,"Value outside the native 16-bit range");
        d[o]=(byte)value;d[o+1]=(byte)(value>>8);
    }
    public static void Normal(byte[] d,int o,V unit) {
        Bin.Check(Math.Abs(unit.Length-1)<.001,"Invalid packed normal");
        for(int j=0;j<3;j++)d[o+j]=unchecked((byte)(sbyte)Math.Round(127*(j==0?unit.X:j==1?unit.Y:unit.Z)));
    }
    static void Sphere(byte[] d,int center,V p) {
        float radius=(p-V.Read(d,center)).Length;
        if(radius>Bin.F(d,center+12)+.002f)Bin.Set(d,center+12,radius+.02f);
    }
    public static void Include(byte[] d,int o,V p) {
        int count=Bin.I(d,32);
        bool chamber=count==4 && Bin.I(d,48)==256 && Bin.H(d,8)==46 &&
            Bin.I(d,128)==0 && Bin.I(d,160)==40 && Bin.I(d,192)==42 && Bin.I(d,224)==44;
        bool post=count==3 && Bin.H(d,8)==4 && Bin.I(d,48)==224 && Bin.I(d,128)==0 &&
            Bin.I(d,160)==1 && Bin.I(d,192)==2 && (d.Length==9746 || d.Length==9774);
        bool palms=(count==8 && Bin.H(d,8)==130 || count==6 && Bin.H(d,8)==129) &&
            Bin.I(d,48)==128+32*count && Bin.I(d,128)==0 && Bin.I(d,160)==40;
        Bin.Check(o+144<=Bin.I(d,56) && Bin.I(d,44)==128 &&
            ((count==1 && Bin.I(d,48)==160) || chamber || palms || post),
            "Unsupported MOD group table");
        V.Min(V.Read(d,80),p).Write(d,80);
        V.Max(V.Read(d,96),p).Write(d,96);
        Sphere(d,64,p);Sphere(d,144,p);
        V.Min(V.Read(d,o+32),p).Write(d,o+32);
        V.Max(V.Read(d,o+48),p).Write(d,o+48);
        Sphere(d,o+16,p);
        V relative=p-V.Read(d,o+112);
        for(int j=0;j<3;j++) {
            int addr=o+128+j*4;
            float reach=Math.Abs(V.Read(d,o+64+j*16).Dot(relative));
            if(reach>Bin.F(d,addr)+.002f)Bin.Set(d,addr,reach+.02f);
        }
    }
    public static byte[] EncodeModel(Model m,bool levelRoom=false,bool terrace=false,bool seaway=false,bool areaSet=false) {
        if(areaSet)Bin.Check(levelRoom && !terrace && !seaway && (AreaFit.IsPost(m.Member.Leaf) || AreaFit.IsFollower(m.Member.Leaf) ||
            AreaCatalog.Codes.Any(code=>m.Member.Leaf==AreaCatalog.Name(code/100,code%100)+"d")),"Unexpected area MOD");
        else if(seaway)Bin.Check(levelRoom && !terrace && (m.Member.Leaf=="m04a03d" || m.Member.Leaf=="m04a09d"),"Unexpected Seaway model");
        else if(terrace)Bin.Check(levelRoom && (new[]{"m01a04d","k00m00","k01m00","m01a06d","m01a07d","m01a07d-light",
            "m01a07d-nolight","m01a08d","m01a09d","m01a09d-nolight","m01a09d-c00","m01a09d-s01_LODx_","m01a09d-s02_LODx_"}).Contains(m.Member.Leaf),"Unexpected terrace MOD");
        else if(levelRoom)Bin.Check(m.Member.Leaf=="m01a04d" || m.Member.Leaf.StartsWith("m01a07d"),"Unexpected level model");
        var d=(byte[])m.Bytes.Clone();
        bool mount=areaSet && (m.Member.Leaf=="m05a03d" || m.Member.Leaf=="m05a05d" || m.Member.Leaf=="m05a05d-a03");
        bool shelf=areaSet && (m.Member.Leaf=="m17a10d" || m.Member.Leaf=="m18a10d");
        V[] before=new V[m.Points.Length],after=new V[m.Points.Length];
        bool[] changed=new bool[m.Points.Length];
        foreach(var t in m.Faces) {
            V a=t.Cross(m.Original),b=t.Cross(m.Points);
            bool dirty=t.Changed(m.Original,m.Points);
            if(dirty && a.Length>.001f){
                bool level=levelRoom && b.Length>.000001f && a.Dot(b)>0;
                Bin.Check(level || a.Unit.Dot(b.Unit)>.64,"Folded MOD face in "+m.Member.Leaf+" part "+t.Part+" at "+t.A);
            }
            for(int j=0;j<3;j++){
                int id=t[j];
                before[id]+=a;after[id]+=b;
                changed[id]|=dirty;
            }
        }
        foreach(var group in m.Groups)for(int i=group.Start;i<group.Start+group.Count;i++) {
            var p=m.Points[i];var q=m.Original[i];
            Bin.Check((p.X==q.X || (shelf && p.Y==q.Y && Math.Abs(p.X-q.X)<1650)) && (p.Z==q.Z || (mount && Math.Abs(p.Z-q.Z)<1650)) && !Single.IsNaN(p.Y) && !Single.IsInfinity(p.Y),"Unexpected MOD displacement");
            if(!changed[i] && p.Equals(q))continue;
            Bin.Check(group.Stride==24 || group.Stride==28 || group.Stride==32,"Unqualified vertex stride");
            if(!p.Equals(q)){
                bool palm=areaSet && (m.Member.Leaf=="m17a03d" || m.Member.Leaf=="m18a03d");
                Bin.Check(Bin.I(d,32)==1 || palm || (areaSet && (m.Member.Leaf=="m02a06d" || AreaFit.IsPost(m.Member.Leaf)) &&
                    (Bin.I(d,Bin.I(d,52)+48*Array.IndexOf(m.Groups,group)+4)&4095)==0),"Moved a switch model");
                if(shelf)Bin.Set(d,m.Offset[i],p.X);else Bin.Set(d,m.Offset[i]+4,p.Y);
                if(mount && p.Z!=q.Z)Bin.Set(d,m.Offset[i]+8,p.Z);
                Include(d,group.Box,p);
                if(palm){
                    int id=Bin.I(d,Bin.I(d,52)+48*Array.IndexOf(m.Groups,group)+4)&4095;
                    if(id!=0){
                        int address=160+32*(id-40);
                        Bin.Check(id>=40 && address<Bin.I(d,48) && Bin.I(d,address)==id,"Unexpected palm group");
                        Sphere(d,address+16,p);
                    }
                }
            }
            V a=before[i].Unit,b=after[i].Unit,axis=a.Cross(b),n=m.Normals[i];
            // Some paired/back-facing and decorative records do not carry a
            // usable unit vector. Keep their native bytes in that case.
            if(a.Dot(b)>(levelRoom?-.995:.01) && Math.Abs(n.Length-1)<.03 && axis.Length>.000001f){
                var rotated=Model.Rotate(a,b,n);
                Normal(d,m.Offset[i]+12,rotated);
            }
        }
        var check=new Model(d,m.Member);
        Bin.Check(check.Original.SequenceEqual(m.Points) && check.Faces.SequenceEqual(m.Faces),"MOD field reparse");
        return d;
    }
}
}
