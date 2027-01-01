using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed class Part {
    public int Start,Count,Stride,Stream,Box,Material,Base,IndexStart,IndexCount;
    public string Name,TextureName;
    public Texture Texture;
}
sealed class Model:Mesh {
    public AreaRules Rules;
    public TerrainLighting Lighting;
    public Part[] Groups;
    public V[] Normals,UV;
    public int[] Offset;
    public Model(byte[] d,Entry e) {
        Bytes=d;Member=e;
        Bin.Check(d.Length>=128 && Bin.I(d,0)==0x444f4d && d[4]==230 && Bin.H(d,6)==0,"Expected static MOD E6");
        int nv=Bin.I(d,12),parts=Bin.H(d,8),mats=Bin.H(d,10),names=Bin.I(d,48);
        int table=Bin.I(d,52),vb=Bin.I(d,56),ib=Bin.I(d,60);
        Bin.Check(nv>0 && parts>0 && names>=0 && names+128L*mats<=table && table+48L*parts+4<=vb &&
            vb+(long)Bin.I(d,24)==ib && ib<=d.Length && 24L*nv<=ib-vb,"Empty or unsupported MOD streams");
        Groups=new Part[parts];Original=new V[nv];Normals=new V[nv];Offset=new int[nv];UV=new V[nv];
        var faces=new List<Tri>();int next=0;
        for(int i=0;i<parts;i++) {
            int a=table+48*i;
            var part=new Part{Count=Bin.H(d,a+2),Start=next,Stride=d[a+10],Base=Bin.I(d,a+12),Material=(Bin.I(d,a+4)>>12)&4095,
                IndexStart=Bin.I(d,a+24),IndexCount=Bin.I(d,a+28),Box=table+48*parts+4+i*144};
            Bin.Check(part.Material<mats && part.Count<=nv-next && part.Stride>=24 && part.Stride<=48 &&
                 part.Base>=0 && part.IndexStart>=0 && part.IndexCount>=0 &&
                 ib+2L*part.IndexStart+2L*part.IndexCount<=d.Length,"Unsupported MOD part "+i);
            part.Name=Bin.Name(d,names+128*part.Material,128);
            part.Stream=checked(vb+Bin.I(d,a+16)+part.Base*part.Stride);
            Bin.Check(part.Stream>=vb && part.Stream+part.Count*part.Stride<=ib,"MOD vertex span");
            for(int k=0;k<part.Count;k++,next++) {
                int v=part.Stream+k*part.Stride;Offset[next]=v;
                Original[next]=V.Read(d,v);
                Normals[next]=new V((sbyte)d[v+12],(sbyte)d[v+13],(sbyte)d[v+14])*(1/127f);
                UV[next]=new V(Bin.F(d,v+16),Bin.F(d,v+20),0);
            }
            int x=0,y=0;
            for(int k=0;k<part.IndexCount;k++) {
                int z=Bin.H(d,ib+2*(part.IndexStart+k))-part.Base;
                Bin.Check(z>=0 && z<part.Count,"MOD strip vertex outside part");
                z+=part.Start;
                if(k>=2 && x!=y && y!=z && x!=z) faces.Add(k%2==0?new Tri(x,y,z,i):new Tri(z,y,x,i));
                x=y;y=z;
            }
            Groups[i]=part;
        }
        Bin.Check(next==nv && faces.Count>0,"MOD vertex or triangle count mismatch");
        Faces=faces.ToArray();Reset();
    }
    public void Materials(Arc arc,bool albedo=false) {
        Entry e=arc.Find(Entry.MRL,Member.Leaf);if(e==null)return;
        var r=arc.Raw(e);
        if(r.Length<28 || Bin.I(r,0)!=0x4c524d || Bin.I(r,4)!=32)return;
        int m=Bin.I(r,24),n=Bin.I(r,8),textures=Bin.I(r,20);
        if(m<0 || textures<0 || m+60L*n>r.Length || textures+76L*Bin.I(r,12)>m)return;
        var cache=new Dictionary<string,Texture>();
        foreach(var group in Groups) {
            uint key=Bin.Crc(group.Name);
            for(int i=0;i<n;i++) {
                int rec=m+60*i;
                if(Bin.U(r,rec+4)!=key)continue;
                int a=Bin.I(r,rec+52);
                if(a<0 || a>r.Length-32 || r[a+24]%16!=3)continue;
                int idx=Bin.I(r,a+28)-1;
                if(idx<0 || idx>=Bin.I(r,12))continue;
                int t=textures+idx*76;
                if(Bin.U(r,t)!=Entry.TEX)continue;
                string path=Bin.Name(r,t+12,64);
                // A reflection pass can bind a cube map before its colour map.
                // Only use the neighbouring binding for the set preview.
                if(albedo && path.EndsWith("_CM",StringComparison.OrdinalIgnoreCase) &&
                    a<=r.Length-44 && (r[a+36]&15)==3){
                    int next=Bin.I(r,a+40)-1;
                    if(next>=0 && next<Bin.I(r,12) && Bin.U(r,textures+76*next)==Entry.TEX){
                        var diffuse=Bin.Name(r,textures+76*next+12,64);
                        if(diffuse.IndexOf("_BM",StringComparison.OrdinalIgnoreCase)>=0)path=diffuse;
                    }
                }
                group.TextureName=path;
                if(!cache.ContainsKey(path)) {
                    var member=arc.Entries.FirstOrDefault(x=>x.Name==path && x.Type==Entry.TEX);
                    byte[] data=member==null?null:arc.Raw(member);
                    bool foliage=albedo && Member.Leaf=="m05a03d" &&
                        (path.EndsWith("_tuta01_BM") || path.EndsWith("_tuta04_BM"));
                    cache[path]=data==null?null:Texture.Decode(data,foliage)??(albedo?Texture.DecodeRgb(data):null);
                }
                group.Texture=cache[path];break;
            }
        }
    }
    // Both geometry writers and the light receiver filter use the same
    // rotation from pre-edit to post-edit area-weighted face normals.
    internal static V Rotate(V a,V b,V n){
        V v=a.Cross(b);
        return (n+v.Cross(n)+v.Cross(v.Cross(n))*(1/(1+a.Dot(b)))).Unit;
    }
    public byte[] Encode() {
        // Some pinned m01 streams have one or two more declared records than
        // distinct-index strip triangles. Preserve the header and index bytes.
        Bin.Check(Rules==null?Faces.Length==Bin.I(Bytes,20):
            Faces.Length==Rules.FaceCount && Bin.I(Bytes,20)==Rules.Declared,"Unqualified MOD triangle count");
        var data=(byte[])Bytes.Clone();
        var before=new V[Points.Length];var after=new V[Points.Length];var dirty=new bool[Points.Length];
        foreach(var t in Faces) {
            V a=t.Cross(Original),b=t.Cross(Points);
            bool changed=t.Changed(Original,Points);
            if(changed)Bin.Check(a.Unit.Dot(b.Unit)>0.82f && b.Y>0,"Invalid visual face in part "+t.Part);
            for(int j=0;j<3;j++) {int k=t[j];before[k]+=a;after[k]+=b;dirty[k]|=changed;}
        }
        for(int i=0;i<Points.Length;i++)if(dirty[i]) {
            Bin.Set(data,Offset[i]+4,Points[i].Y);
            // Rotate the authored shading normal by the area-weighted change in surface orientation.
            V a=before[i].Unit,b=after[i].Unit,n=Normals[i];
            Bin.Check(a.Dot(b)>0.8f && Math.Abs(n.Length-1)<0.03,"Unsupported shading normal");
            V rotated=Rotate(a,b,n);
            for(int j=0;j<3;j++)data[Offset[i]+12+j]=unchecked((byte)(sbyte)Math.Round(127*(j==0?rotated.X:j==1?rotated.Y:rotated.Z)));
        }
        foreach(var p in Groups) {
            if(!Enumerable.Range(p.Start,p.Count).Any(i=>dirty[i]))continue;
            int o=p.Box;
            Bin.Check(o+144<=Bin.I(data,56) && (p.Stride==28||p.Stride==32),"Unknown MOD bounds");
            V lo=V.Read(data,o+32),hi=V.Read(data,o+48),center=V.Read(data,o+16),origin=V.Read(data,o+112);
            float radius=Bin.F(data,o+28);
            for(int i=p.Start;i<p.Start+p.Count;i++) {
                V point=Points[i];
                lo=V.Min(lo,point);hi=V.Max(hi,point);
                radius=Math.Max(radius,(point-center).Length);
                for(int j=0;j<3;j++) {
                    int addr=o+128+j*4;
                    float reach=Math.Abs(V.Read(data,o+64+j*16).Dot(point-origin));
                    if(reach>Bin.F(data,addr)+0.002f)Bin.Set(data,addr,reach+0.01f);
                }
                Bin.Check(point.Y>=Bin.F(data,84) && point.Y<=Bin.F(data,100) &&
                    (point-V.Read(data,64)).Length<=Bin.F(data,76)+0.02f,"Outside MOD global bounds");
            }
            lo.Write(data,o+32);hi.Write(data,o+48);
            if(radius>Bin.F(data,o+28)+0.002f)Bin.Set(data,o+28,radius+0.01f);
        }
        if(Lighting!=null)Lighting.Write(data);
        var check=new Model(data,Member);
        Bin.Check(check.Original.SequenceEqual(Points) && check.Faces.SequenceEqual(Faces),"MOD reparse mismatch");
        return data;
    }
}
sealed class Texture {
    public int Width,Height;
    public int[] Pixels;
    public byte[] Cutout;
    public Texture Coarser;
    static readonly int[] Steps={2,8,5,17,9,29,13,42,18,60,24,80,33,106,47,183};
    static int Byte(int x){return Math.Min(255,Math.Max(0,x));}
    static int Color(int x,int delta,int side,bool differential) {
        if(!differential){int q=(x>>(side==0?4:0))&15;return q*17;}
        int y=(x>>3)+side*((delta&4)!=0?delta-8:delta);return (y<<3)|(y>>2);
    }
    // 3DS ETC1 / ETC1A4 base color. SurfaceLayers handles vertex-weighted material pairs separately.
    public static Texture Decode(byte[] d,bool foliage=false) {
        if(d.Length<24 || Bin.I(d,0)!=0x584554 || d[4]!=165 || d[12]!=1 || (d[13]!=11 && d[13]!=12))return null;
        int dims=Bin.I(d,8),w=(dims>>6)&8191,h=(dims>>19)&8191,block=d[13]==11?8:16;
        int offset=16+(dims&63)*4;
        if(w<8 || h<8 || w%8!=0 || h%8!=0 || offset+w*h*(long)block/16>d.Length || w*h>4194304)return null;
        var tex=new Texture{Width=w,Height=h,Pixels=new int[w*h]};
        if(foliage && block==16)tex.Cutout=new byte[w*h];
        for(int y=0;y<h;y+=8)for(int x=0;x<w;x+=8)for(int q=0;q<4;q++,offset+=block) {
            int k=offset+block-8,low=Bin.I(d,k),f=d[k+4];
            bool diff=(f&2)!=0;
            for(int side=0;side<2;side++) {
                int index=2*((f>>(side==0?5:2))&7);
                int r=Color(d[k+7],d[k+7]&7,side,diff),g=Color(d[k+6],d[k+6]&7,side,diff),b=Color(d[k+5],d[k+5]&7,side,diff);
                for(int j=0;j<16;j++) {
                    int u=j/4,v=j%4;
                    if(((f&1)!=0?v:u)/2!=side)continue;
                    int add=Steps[index+((low>>j)&1)]*((low&(1<<(16+j)))==0?1:-1);
                    int pixel=(y+(q/2)*4+v)*w+x+(q%2)*4+u;
                    if(tex.Cutout!=null)tex.Cutout[pixel]=(byte)(17*((d[offset+j/2]>>((j&1)*4))&15));
                    tex.Pixels[pixel]=Byte(r+add)*65536+Byte(g+add)*256+Byte(b+add);
                }
            }
        }
        return Mips(tex);
    }
    // Some Volcanic Hollow lava surfaces use an uncompressed RGB8 map.
    // Decode the first tiled level for the static set preview only.
    internal static Texture DecodeRgb(byte[] d){
        if(d.Length<20 || Bin.I(d,0)!=0x584554 || d[4]!=165 || d[12]!=1 || d[13]!=17 || Bin.I(d,16)!=0)return null;
        int dims=Bin.I(d,8),w=(dims>>6)&8191,h=(dims>>19)&8191,count=dims&63;
        if(count<1 || count>16 || w<8 || h<8 || w%8!=0 || h%8!=0 || w*h>4194304)return null;
        int offset=16+4*count,size=0;
        for(int k=0;k<count;k++){
            if((w>>k)<8 || (h>>k)<8 || offset>d.Length || Bin.I(d,16+4*k)!=size)return null;
            size+=3*(w>>k)*(h>>k);
        }
        if(offset+size!=d.Length)return null;
        var tex=new Texture{Width=w,Height=h,Pixels=new int[w*h]};
        for(int y=0;y<h;y+=8)for(int x=0;x<w;x+=8)for(int i=0;i<64;i++,offset+=3){
            int u=(i&1)|((i>>1)&2)|((i>>2)&4);
            int v=((i>>1)&1)|((i>>2)&2)|((i>>3)&4);
            tex.Pixels[(y+v)*w+x+u]=d[offset]|d[offset+1]<<8|d[offset+2]<<16;
        }
        return Mips(tex);
    }
    static Texture Mips(Texture tex){
        var previous=tex;
        while(previous.Width>=8 && previous.Height>=8) {
            var next=new Texture{Width=previous.Width/2,Height=previous.Height/2};
            next.Pixels=new int[next.Width*next.Height];
            if(previous.Cutout!=null)next.Cutout=new byte[next.Pixels.Length];
            for(int j=0;j<next.Height;j++)for(int i=0;i<next.Width;i++) {
                int q=2*j*previous.Width+2*i;
                var p=previous.Pixels;
                var a=previous.Cutout;
                if(a!=null)next.Cutout[j*next.Width+i]=(byte)((a[q]+a[q+1]+a[q+previous.Width]+a[q+previous.Width+1]+2)/4);
                next.Pixels[j*next.Width+i]=Mix(Mix(p[q],p[q+1],128),Mix(p[q+previous.Width],p[q+previous.Width+1],128),128);
            }
            previous.Coarser=next;previous=next;
        }
        return tex;
    }
    static int Mix(int a,int b,int t) {
        int n=256-t;
        return (((a&0xff00ff)*n+(b&0xff00ff)*t)>>8&0xff00ff) | (((a&0x00ff00)*n+(b&0x00ff00)*t)>>8&0xff00);
    }
    public int Get(float u,float v) {
        float px=u*Width-0.5f,py=v*Height-0.5f;
        int x=(int)Math.Floor(px),y=(int)Math.Floor(py);
        int s=(int)((px-x)*256),t=(int)((py-y)*256);
        x%=Width;y%=Height;
        if(x<0)x+=Width;if(y<0)y+=Height;
        int x1=x==Width-1?0:x+1,y1=y==Height-1?0:(y+1)*Width;
        y*=Width;
        if(Cutout!=null){
            int top=Cutout[y+x]*(256-s)+Cutout[y+x1]*s;
            int low=Cutout[y1+x]*(256-s)+Cutout[y1+x1]*s;
            if(top*(256-t)+low*t<128*65536)return -1;
        }
        return Mix(Mix(Pixels[y+x],Pixels[y+x1],s),Mix(Pixels[y1+x],Pixels[y1+x1],s),t);
    }
}
}
