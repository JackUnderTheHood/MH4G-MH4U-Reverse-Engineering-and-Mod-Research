using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
// A second pass over the exported bed. The brush lighting solver follows
// the original collision islands. This pass joins only final, coplanar
// neighbours and can see a retired step, a fixed landing or a static rim.
sealed class AreaAmbient {
    static readonly string[] land={"rock","jimen","iwa","wall","yuka","kabe","moss","koori","huti",
        "yuki","field","iseki","suna","ganbn","akaiw","sitak","arijigok","su0","su1","iou"};
    internal static bool Solid(Model m,int index){
        var g=m.Groups[index];
        if(g.TextureName==null || !TerrainLighting.Supported(m,index))return false;
        string name=Path.GetFileName(g.TextureName).ToLowerInvariant();
        // The stretched web and the night sand floor use a second
        // diffuse suffix. Limit it to the reviewed floor materials.
        if(name.EndsWith("_bm_ctmip",StringComparison.Ordinal)){
            string room=m.Member.Leaf;
            return ((room=="m02a05d" || room=="m15a05d") &&
                       (name.EndsWith("_su03_bm_ctmip") || name.EndsWith("_su14_bm_ctmip"))) ||
                (room=="m18a07d" && (name.EndsWith("_arijigok01_bm_ctmip") || name.EndsWith("_jimen03_bm_ctmip")));
        }
        if(!name.EndsWith("_bm",StringComparison.Ordinal))return false;
        int k=name.IndexOf('_');
        if(k<0)return false;
        string tail=name.Substring(k+1);
        if((m.Member.Leaf=="m05a03d" || m.Member.Leaf=="m05a05d") && tail.StartsWith("soil",StringComparison.Ordinal))return true;
        return land.Any(prefix=>tail.StartsWith(prefix,StringComparison.Ordinal));
    }
    sealed class Receiver {
        internal V Point,Normal;
        internal float Tone,Albedo,Peak,Motion,Zone,Contact,Support,Gain,Weight,Step;
        internal bool IceWall;
        internal int Offset;
        internal byte[] Data;
        internal bool Side,Floor,First;
    }
    readonly List<Receiver> points=new List<Receiver>();
    readonly Dictionary<long,List<Receiver>> cells=new Dictionary<long,List<Receiver>>();
    const float Range=900,Cell=450;
    static int Index(float a){return (int)Math.Floor(a/Cell);}
    static long Id(int x,int z){return ((long)x<<32)|(uint)z;}
    static float Bound(float x,float limit){return Math.Max(-limit,Math.Min(limit,x));}
    static float Smooth(float x){return SeawayRoom.Fade(x);}
    static float Grey(byte[] d,int i){return .25f*(d[i]+2*d[i+1]+d[i+2]);}
    internal readonly int Detail;
    readonly float stepWeight;
    internal int Floor,Edge,Static,Extended,Eligible,Adjusted,Up,Down,PeakShift;
    internal object Report(){
        return new{method="area-ambient/1",detail=Detail,candidates=Eligible,changed=Adjusted,brighter=Up,darker=Down,
            bed=Floor,rim=Edge,scenery=Static,additional=Extended,peakShift=PeakShift};
    }
    // Positions are measured after the cut. The base coordinates of
    // secondary meshes are in local space in both the source and the ZIP.
    void Add(AreaFit fit,Model m,byte[] data,V pivot,bool side){
        var counts=m.Points.Length;
        var old=side?new Model(fit.World.Visual.Raw(m.Member),m.Member).Original:m.Original;
        var normals=new V[counts];var original=new V[counts];
        var allowed=Enumerable.Range(0,m.Groups.Length).Select(j=>Solid(m,j)).ToArray();
        foreach(var t in m.Faces)if(allowed[t.Part]){
            V n=t.Cross(m.Points),o=t.Cross(old);
            normals[t.A]+=n;normals[t.B]+=n;normals[t.C]+=n;
            original[t.A]+=o;original[t.B]+=o;original[t.C]+=o;
        }
        var tones=new Dictionary<Texture,TerrainLighting.TextureTone>();
        for(int j=0;j<allowed.Length;j++){
            if(!allowed[j] || (fit.Code==1502 && j!=30))continue;
            var g=m.Groups[j];
            if(Bin.I(m.Bytes,32)!=1 && (Bin.I(m.Bytes,Bin.I(m.Bytes,52)+48*j+4)&4095)!=0)continue;
            TerrainLighting.TextureTone material;
            if(g.Texture==null)material=new TerrainLighting.TextureTone{Mean=88,Highlight=160};
            else if(!tones.TryGetValue(g.Texture,out material))tones.Add(g.Texture,material=new TerrainLighting.TextureTone(g.Texture));
            for(int i=g.Start;i<g.Start+g.Count;i++){
                V p=m.Points[i]+pivot,normal=normals[i].Unit;
                if(normal.Y<-.32f || normal.Length<.75f)continue;
                int at=m.Offset[i]+24;
                float light=Grey(data,at);
                if(light<1 || data[at]>127 || data[at+1]>127 || data[at+2]>127)continue;
                var hit=fit.Final.At(p);
                float dy=p.Y-hit.Y;
                if(hit.Outside>520 || dy< -100 || dy>540)continue;
                if(fit.Code==1509 && fit.Physical["g00"].Material(hit.Face)==27)continue;
                if(fit.Code==209 && fit.Physical["g00"].Material(hit.Face)==6)continue;
                bool floor=normal.Y>.57f && Math.Abs(dy)<96 && hit.Outside<230;
                float contact=Smooth((520-hit.Outside)/335)*Smooth((540-Math.Abs(dy))/390);
                float motion=Smooth((m.Points[i]-old[i]).Length/52);
                if(fit.Code==1506)motion=1;
                bool first=!side && Grey(m.Lighting.Colors,at)!=Grey(m.Bytes,at);
                var row=new Receiver{Point=p,Normal=normal,Tone=light,Albedo=material.Mean,Peak=material.Highlight,
                    Motion=motion,Contact=contact,Side=side,Data=data,Offset=at,Support=hit.Y,Floor=floor,First=first,
                    IceWall=fit.Code==409 && !side && j>=1 && j<=4 && g.TextureName.Contains("_kabe04"),
                    Gain=fit.Model.Lighting.ReferenceGain,Step=Smooth((normal.Y-original[i].Unit.Y)/.7f)};
                List<Receiver> bin;long key=Id(Index(p.X),Index(p.Z));
                if(!cells.TryGetValue(key,out bin))cells.Add(key,bin=new List<Receiver>());
                bin.Add(row);points.Add(row);
            }
        }
    }
    // Combine a broad irregular gradient with a smaller patch pattern.
    // World coordinates keep UV seams and independent rim meshes in phase.
    static float Grain(V p){
        double x=p.X*.0024,z=p.Z*.0024;
        return (float)(5.2*Math.Sin(.63*x+.77*z+1.3*Math.Sin(z-.4*x))+
            3.6*Math.Cos(1.52*x-.89*z+Math.Sin(.82*x+1.3*z))+
            2.7*Math.Sin(2.12*z+1.07*x+.8*Math.Cos(2.7*x)));
    }
    static readonly V up=new V(0,1,0);
    // Compare a patch with multiple neighbours. Bound the influence of
    // tessellation density and large albedo differences. A ledge on a
    // separate support can cast shade but cannot donate its floor colour.
    void Measure(Receiver r,LightOptions options,V[] vertices,SkyProbe sky){
        int x=Index(r.Point.X),z=Index(r.Point.Z);
        float sum=0,total=0,reach=r.Motion;
        for(int a=x-2;a<=x+2;a++)for(int b=z-2;b<=z+2;b++){
            List<Receiver> bin;if(!cells.TryGetValue(Id(a,b),out bin))continue;
            float level=0,mass=0;
            foreach(var q in bin){
                if(q==r)continue;
                V diff=q.Point-r.Point;float d2=diff.Dot(diff);
                if(d2>=Range*Range)continue;
                float distance=(float)Math.Sqrt(d2);
                if(Math.Abs(q.Support-r.Support)>56+.2f*distance)continue;
                float weight=1-d2/(Range*Range);
                reach=Math.Max(reach,q.Motion*Smooth(weight));
                if(!q.Floor)continue;
                float discontinuity=Math.Abs(q.Normal.Dot(diff));
                float limit=(r.Floor?47:460)+.08f*distance;
                if(discontinuity>=limit || r.Floor && r.Normal.Dot(q.Normal)<.60f)continue;
                float ratio=Bound((q.Albedo-r.Albedo)/Math.Max(34,r.Albedo),.48f);
                float match=q.Tone+(q.Tone+34)*ratio*.76f;
                float w=weight*weight*(1-discontinuity/limit)*(1-.76f*q.Step)*(1-.36f*q.Motion);
                level+=w*Bound(match-r.Tone,52);mass+=w;
            }
            float scale=1/Math.Max(1,mass*.7f);
            total+=mass*scale;sum+=level*scale;
        }
        r.Zone=reach*r.Contact;
        if(r.Zone<=.01f)return;
        Eligible++;
        var n=r.Floor?r.Normal:(up*.7f+r.Normal*.3f).Unit;
        float cover=sky.Cover(vertices,r.Point,n);
        float fill=sum/(total+.20f);
        float detail=Grain(r.Point)*Detail*.01f;
        float roll=Smooth(((r.Tone+34)*.0105f*r.Peak*r.Gain-213)/84);
        float blend=r.Floor?(r.First?.38f:.67f)+.23f*r.Step:.25f;
        float soft=(.065f-cover)*(r.First?7:15)*options.Shade*.01f;
        // Open up baked shadows only on newly exposed low surfaces.
        // Keep shade close to walls and the highlights on hot materials.
        float shadow=Smooth((82-(r.Tone+34)*.0105f*r.Albedo*r.Gain)/56);
        float relief=shadow*(r.Floor?11:5)*options.Shade*.01f*(1-.65f*cover);
        if(r.IceWall && r.Floor){
            // The former blue wall below the rock is the only layer on
            // parts of the filled depression. Lift its deep grooves where
            // the original face has turned into the top surface.
            float ridge=Smooth((r.Step+.06f)*2);
            relief+=ridge*Bound((115-r.Tone)*.65f,29)*options.Shade*.01f;
        }
        float shift=Bound(fill*blend+soft-7*roll+relief+detail*(r.Floor?1:.6f),r.Floor?36:16);
        if(!r.First)shift+=options.Exposure;
        r.Weight=shift*r.Zone*options.Strength*.01f;
    }
    // Widening the Dunes valley compresses paint on the rims in X.
    // Diffuse the strongest short steps along the actual textured edges.
    // Never blend across detached foliage, an inset or a second shelf.
    void ValleyEdges(Model m,LightOptions options){
        var nodes=points.Where(p=>!p.Side).ToDictionary(p=>p.Offset);
        var sum=new float[m.Points.Length];var count=new float[sum.Length];
        Action<int,int> edge=(i,j)=>{
            Receiver a,b;
            if(!nodes.TryGetValue(m.Offset[i]+24,out a) || !nodes.TryGetValue(m.Offset[j]+24,out b) ||
               a.Floor!=b.Floor || a.Normal.Dot(b.Normal)<.48f)return;
            float span=(a.Point-b.Point).Length;
            if(span>560 || span<.01f)return;
            float original=(m.Original[i]-m.Original[j]).Length;
            float w=(1-.7f*span/560)*(1+Smooth((original/span-1)*2));
            float delta=b.Tone+b.Weight-a.Tone-a.Weight;
            float gain=w*Smooth((Math.Abs(delta)-4)/16)*Bound(delta,42);
            sum[i]+=gain;sum[j]-=gain;count[i]+=w;count[j]+=w;
        };
        foreach(var f in m.Faces){edge(f.A,f.B);edge(f.B,f.C);edge(f.C,f.A);}
        for(int i=0;i<sum.Length;i++)if(count[i]>0){
            var r=nodes[m.Offset[i]+24];
            float step=Bound(.52f*sum[i]/count[i],15);
            r.Weight+=step*r.Zone*options.Strength*.01f;
        }
    }
    void Paint(Receiver r){
        int amount=(int)Math.Round(r.Weight);
        if(amount==0)return;
        int i=r.Offset;var d=r.Data;
        float before=Grey(d,i);
        for(int k=0;k<3;k++)d[i+k]=(byte)Math.Max(0,Math.Min(127,d[i+k]+amount));
        float diff=Grey(d,i)-before;
        if(diff==0)return;
        if(diff>0)Up++;else Down++;
        if(r.Side)Static++;else if(r.Floor)Floor++;else Edge++;
        if(!r.First)Extended++;
        Adjusted++;PeakShift=Math.Max(PeakShift,Math.Abs(amount));
    }
    internal AreaAmbient(AreaFit fit,byte[] data,LightOptions options,int detail){
        Detail=detail;
        stepWeight=.65f*(options.Strength/80f);
        if(!options.Enabled || options.Strength==0)return;
        var m=fit.Model;
        var vertices=new List<V>(m.Points);
        var cast=m.Faces.Where(t=>Solid(m,t.Part)).ToList();
        Add(fit,m,data,new V(),false);
        var pieces=new Dictionary<int,byte[]>();
        for(int k=0;k<fit.Scenery.Count;k++){
            Model side=fit.Scenery[k];string name=side.Member.Leaf;
            // Exclude sky cards, local plants, water and shadow overlays.
            if(name!="m05a05d-a03" && !name.EndsWith("-c00") && !name.EndsWith("-nolight") &&
                !name.EndsWith("-c01") && !name.EndsWith("-ko") && !name.EndsWith("-c03") && !name.EndsWith("-c04"))continue;
            side.Materials(fit.World.Visual,true);
            V pivot=fit.SceneryPivot(name);
            int first=vertices.Count;
            vertices.AddRange(side.Points.Select(v=>v+pivot));
            foreach(var t in side.Faces)if(Solid(side,t.Part))cast.Add(new Tri(t.A+first,t.B+first,t.C+first,t.Part));
            pieces[k]=(byte[])side.Bytes.Clone();
            Add(fit,side,pieces[k],pivot,true);
        }
        V[] view=vertices.ToArray();
        var probe=new SkyProbe(view,cast);
        foreach(var r in points)Measure(r,options,view,probe);
        if(fit.Number==10 && fit.Dunes)ValleyEdges(m,options);
        foreach(var r in points)Paint(r);
        foreach(var pair in pieces){
            var side=fit.Scenery[pair.Key];
            if(!pair.Value.SequenceEqual(side.Bytes))fit.Scenery[pair.Key]=new Model(pair.Value,side.Member);
        }
        cells.Clear();
        if(fit.Jump==null)points.Clear();
    }
    internal V StepTint(IEnumerable<V> high,V original){
        V center=new V();int n=0;
        foreach(var p in high){center+=p;n++;}
        center=center*(1f/n);
        float mass=0;V tint=new V();
        foreach(var q in points)if(q.Floor && !q.Side && Math.Abs(q.Point.Y-center.Y)<170){
            float d=q.Point.DistanceXZ(center);
            if(d>960)continue;
            int i=q.Offset;float w=1-d/960;
            mass+=w;tint+=new V(q.Data[i],q.Data[i+1],q.Data[i+2])*w;
        }
        points.Clear();
        if(mass<1)return original;
        V shift=tint*(1/mass)-original;
        return original+new V(Bound(shift.X,18),Bound(shift.Y,18),Bound(shift.Z,18))*stepWeight;
    }
}
}
