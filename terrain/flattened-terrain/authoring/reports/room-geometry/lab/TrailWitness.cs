using System;
using System.Linq;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Globalization;

namespace Terrain {
    // A diagnostic raster of the ARC geometry. It has no access to the running title.
    static class TrailWitness {
        struct P {
            public V pos,uv,detail,light;
            public static P Mix(P a,P b,float w){
                return new P{pos=a.pos*(1-w)+b.pos*w,uv=a.uv*(1-w)+b.uv*w,
                    detail=a.detail*(1-w)+b.detail*w,light=a.light*(1-w)+b.light*w};
            }
        }
        const float near=15;
        static int w,h;
        static int[] image,idmap;
        static float[] z;
        static V eye,fwd,right,up;
        static float lens;
        static int piece;
        static bool two;
        static int Chan(float c){return Math.Min(255,Math.Max(0,(int)c));}
        static int Tint(int rgb,V light,float depth){
            float fog=Math.Min(.84f,Math.Max(0,(depth-1350)/26000f));
            float s=(1-fog)/123f;
            return (Chan(((rgb>>16)&255)*s*light.X+168*fog)<<16)|
                (Chan(((rgb>>8)&255)*s*light.Y+144*fog)<<8)|Chan((rgb&255)*s*light.Z+116*fog);
        }
        static int Blend(int a,int b,float t) {
            float k=1-t;
            return (Chan(((a>>16)&255)*k+((b>>16)&255)*t)<<16)|
                (Chan(((a>>8)&255)*k+((b>>8)&255)*t)<<8)|Chan((a&255)*k+(b&255)*t);
        }
        static P Screen(P a) {
            float iz=1f/a.pos.Z;
            a.pos=new V(a.pos.X*iz*lens+w*.5f,h*.5f-a.pos.Y*iz*lens,iz);
            a.uv=a.uv*iz;a.detail=a.detail*iz;a.light=a.light*iz;
            return a;
        }
        static void Raster(P a,P b,P c,Texture tex,Texture mix){
            a=Screen(a);b=Screen(b);c=Screen(c);
            V A=a.pos,B=b.pos,C=c.pos;
            float dx=B.X-A.X,dy=B.Y-A.Y,ex=C.X-A.X,ey=C.Y-A.Y;
            float area=dx*ey-dy*ex;
            if(Math.Abs(area)<1e-6)return;
            int x0=Math.Max(0,(int)Math.Min(A.X,Math.Min(B.X,C.X)));
            int y0=Math.Max(0,(int)Math.Min(A.Y,Math.Min(B.Y,C.Y)));
            int x1=Math.Min(w-1,(int)Math.Max(A.X,Math.Max(B.X,C.X)));
            int y1=Math.Min(h-1,(int)Math.Max(A.Y,Math.Max(B.Y,C.Y)));
            if(x0>x1||y0>y1)return;
            float inv=1f/area;
            for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
                float u=((x+.5f-A.X)*ey-(y+.5f-A.Y)*ex)*inv;
                float v=((y+.5f-A.Y)*dx-(x+.5f-A.X)*dy)*inv;
                float t=1f-u-v;
                if(t<-.00001f||u<-.00001f||v<-.00001f)continue;
                int k=x+y*w;
                float iz=t*A.Z+u*B.Z+v*C.Z;
                if(iz<=z[k])continue;
                float dist=1f/iz;
                var uv=(a.uv*t+b.uv*u+c.uv*v)*dist;
                int px=tex==null?0x91897c:tex.Get(uv.X,uv.Y);
                if(px==-1)continue;
                if(mix!=null){
                    var q=(a.detail*t+b.detail*u+c.detail*v)*dist;
                    int top=mix.Get(q.X,q.Y);
                    if(top!=-1)px=Blend(px,top,Math.Min(1,Math.Max(0,q.Z/255f)));
                }
                image[k]=Tint(px,(a.light*t+b.light*u+c.light*v)*dist,dist);
                z[k]=iz;
                idmap[k]=piece;
            }
        }
        static void Draw(Model m,SurfaceLayers layers,int label){
            var p=new P[m.Points.Length];
            int groupIndex=0;for(int i=0;i<p.Length;i++){while(i>=m.Groups[groupIndex].Start+m.Groups[groupIndex].Count)groupIndex++;
                var q=m.Points[i]-eye;
                int a=m.Offset[i];
                var light=new V(125,125,125);
                if(m.Groups[groupIndex].Stride>=28)light=new V(m.Bytes[a+24],m.Bytes[a+25],m.Bytes[a+26]);
                p[i]=new P{pos=new V(right.Dot(q),up.Dot(q),fwd.Dot(q)),uv=m.UV[i],light=light};
            }
            var t=new P[4];
            for(int j=0;j<m.Faces.Length;j++){
                var tri=m.Faces[j];
                var part=m.Groups[tri.Part];
                if(!two&&tri.Cross(m.Points).Dot(eye-m.Points[tri.A])<=0)continue;
                SurfaceLayers.Detail d;
                if(!layers.Include(j,m.Points,out d))continue;
                if(part.Texture==null)continue;
                var a=p[tri.A];var b=p[tri.B];var c=p[tri.C];
                if(d!=null){a.detail=d.A;b.detail=d.B;c.detail=d.C;}
                if(Math.Max(a.pos.Z,Math.Max(b.pos.Z,c.pos.Z))<=near)continue;
                int n=0;
                for(int z=0;z<3;z++){
                    var s=z==0?a:z==1?b:c;
                    var r=z==0?b:z==1?c:a;
                    if(s.pos.Z>=near)t[n++]=s;
                    if((s.pos.Z<near)!=(r.pos.Z<near)) t[n++]=P.Mix(s,r,(near-s.pos.Z)/(r.pos.Z-s.pos.Z));
                }
                piece=label*100000000+tri.Part*100000+j;
                for(int q=2;q<n;q++)Raster(t[0],t[q-1],t[q],part.Texture,d==null?null:d.Map);
            }
        }
        static V Read(string[] v,int j) {
            return new V(float.Parse(v[j]),float.Parse(v[j+1]),float.Parse(v[j+2]));
        }
        // Count frontmost samples in the software projection, keeping the sky
        // distinct from gaps beneath a downward viewing ray. Hash all nearby
        // geometry including triangle, material color and depth for A/B replay.
        static void Field(string name) {
            int open=0,deep=0,down=0,miss=0,low=0,seated=0,ruin=0,plant=0,nearby=0;
            float closest=1e8f;
            byte[] samples=new byte[12*w*h];
            for(int y=0;y<h;y++) {
                float pitch=fwd.Y+(h*.5f-y-.5f)*up.Y/lens;
                for(int x=0;x<w;x++) {
                    int t=x+y*w,part=idmap[t]/100000;
                    if(pitch<-.2f){
                        down++;
                        if(z[t]<=0)miss++;
                        else if(z[t]<1/6000f)deep++;
                    }
                    if(z[t]<=0)open++;
                    if(part==4011||part==4023){
                        if(part==4011)ruin++;
                        else plant++;
                        if(pitch<-.2f)low++;
                        seated++;
                        closest=Math.Min(closest,1f/z[t]);
                    }
                    if(z[t]>1/4500f){
                        nearby++;
                        Buffer.BlockCopy(idmap,t*4,samples,12*t,4);
                        Buffer.BlockCopy(image,t*4,samples,12*t+4,4);
                        Buffer.BlockCopy(z,t*4,samples,12*t+8,4);
                    }
                }
            }
            using(var hash=System.Security.Cryptography.SHA256.Create()) {
                string key=BitConverter.ToString(hash.ComputeHash(samples)).Replace("-","");
                Console.WriteLine("FIELD {0} {1} {2} {3} {4} {5} {6} {7} {8} {9} {10} {11}",
                    name,open,down,miss,deep,seated,ruin,plant,low,(int)closest,nearby,key);
            }
        }
        // Keep the live preview and the still renderer on identical member selection.
        internal static void Open(string dir,int room,bool stock,out int[] labels,out List<Model> scenes,out List<SurfaceLayers> layers) {
            var arc=new Arc(File.ReadAllBytes(Path.Combine(dir,"room"+room+".arc")));
            var common=new Arc(File.ReadAllBytes(Path.Combine(dir,"common.arc")));
            scenes=new List<Model>();
            layers=new List<SurfaceLayers>();
            string[] names=File.ReadAllLines(Path.Combine(dir,"preview.txt"));
            labels=Enumerable.Range(1,names.Length).ToArray();
            foreach(int i in labels){
                string key=names[i-1];
                var e=arc.Find(Entry.MOD,key);
                var m=new Model(arc.Raw(e),e);
                m.Materials(arc,true);
                foreach(var p in m.Groups)if(p.TextureName!=null && p.Texture==null){
                    var fallback=common.Entries.FirstOrDefault(r=>r.Name==p.TextureName&&r.Type==Entry.TEX);
                    if(fallback!=null)p.Texture=Texture.Decode(common.Raw(fallback))??Texture.DecodeRgb(common.Raw(fallback));
                }
                // Use the original editor preview rules for each physical terrain set,
                // including relocated instances that have their own cache keys.
                m.Rules=AreaRules.Get(key.Substring(0,6));
                scenes.Add(m);layers.Add(new SurfaceLayers(m));
                Console.WriteLine("layers {0}",layers.Last().Count);
                Console.WriteLine("{0} materials {1}/{2}",key,m.Groups.Count(g=>g.Texture!=null),m.Groups.Length);
                foreach(var part in m.Groups)if(part.TextureName!=null&&part.Texture!=null){
                    var file=arc.Entries.FirstOrDefault(entry=>entry.Name==part.TextureName&&entry.Type==Entry.TEX);
                    if(file!=null){
                        var raw=arc.Raw(file);
                        if(raw[13]==12&&part.TextureName.IndexOf("water",StringComparison.OrdinalIgnoreCase)<0)part.Texture=Texture.Decode(raw,true);
                    }
                }
            }
        }
        public static int Main(string[] a) {
            CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
            string dir=a[0];
            int room=int.Parse(a[1]);
            w=int.Parse(a[2]);h=w*3/5;
            lens=h*.5f/(float)Math.Tan(Math.PI*55/360);
            two=a.Contains("both");
            int[] labels;
            List<Model> scenes;
            List<SurfaceLayers> layers;
            Open(dir,room,a.Contains("stock"),out labels,out scenes,out layers);
            foreach(string s in File.ReadAllLines(Path.Combine(dir,"views.csv"))){
                string[] f=s.Split(',');
                if(int.Parse(f[0])!=room || (a.Length>3 && !a.Skip(3).Any(x=>x=="all" || f[1].Contains(x))))continue;
                eye=Read(f,2);fwd=Read(f,5).Unit;
                right=fwd.Cross(new V(0,1,0)).Unit;up=right.Cross(fwd).Unit;
                image=new int[w*h];idmap=new int[w*h];z=new float[w*h];
                for(int j=0;j<w*h;j++)image[j]=0x5e7f91;
                for(int j=0;j<scenes.Count;j++) Draw(scenes[j],layers[j],labels[j]);
                string output=Path.Combine(dir,room+"-"+f[1]+(two?"-both":""));
                if(a.Contains("fieldtrace")) {
                    Field(f[1]);continue;
                }
                if(a.Contains("skytrace")) {
                    var counts = new Dictionary<int,int>();
                    foreach (int id in idmap) {
                        if (id/100000!=4011 && id/100000!=4023)continue;
                        int j=id%100000;
                        counts[j]=counts.ContainsKey(j)?counts[j]+1:1;
                    }
                    Console.WriteLine("SKY "+f[1]+" "+String.Join(" ",counts.OrderBy(pair=>pair.Key).Select(pair=>pair.Key+"/"+pair.Value)));
                    continue;
                }
                using(var b=new Bitmap(w,h,PixelFormat.Format24bppRgb)){
                    using(var t=new Bitmap(w,h,PixelFormat.Format32bppRgb)){
                        var bits=t.LockBits(new Rectangle(0,0,w,h),ImageLockMode.WriteOnly,t.PixelFormat);
                        Marshal.Copy(image,0,bits.Scan0,w*h);
                        t.UnlockBits(bits);
                        using(var g=Graphics.FromImage(b))g.DrawImageUnscaled(t,0,0);
                    }
                    if(a.Contains("jpeg")){
                        var codec=ImageCodecInfo.GetImageEncoders().First(v=>v.FormatID==ImageFormat.Jpeg.Guid);
                        using(var pars=new EncoderParameters(1)){
                            pars.Param[0]=new EncoderParameter(System.Drawing.Imaging.Encoder.Quality,94L);
                            b.Save(output+".jpg",codec,pars);
                        }
                    }else b.Save(output+".png",ImageFormat.Png);
                }
                if(a.Contains("ids")){
                    using(var writer=new BinaryWriter(File.Open(output+".bin",FileMode.Create)))
                        foreach(int item in idmap)writer.Write(item);
                }
            }
            return 0;
        }
    }
}
