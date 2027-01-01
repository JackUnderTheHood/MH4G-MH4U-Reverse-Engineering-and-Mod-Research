using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;

namespace Terrain {
// Version 1 works in the authored 7-bit colour domain. Each edit starts from
// the immutable model (or the unmodified output of a named design).
struct LightOptions {
    public readonly bool Enabled;
    public readonly int Strength,Exposure,Shade;
    public LightOptions(bool enabled,int strength,int exposure,int shade){
        Bin.Check(strength>=0 && strength<=100 && exposure>=-32 && exposure<=32 && shade>=0 && shade<=100,
            "Lighting controls out of range");
        Enabled=enabled;Strength=strength;Exposure=exposure;Shade=shade;
    }
    public static readonly LightOptions Default=new LightOptions(true,80,0,65);
    public static readonly LightOptions Off=new LightOptions(false,80,0,65);
    public bool Same(LightOptions b){
        return Enabled==b.Enabled && Strength==b.Strength && Exposure==b.Exposure && Shade==b.Shade;
    }
    public int[] Pack(){return new[]{1,Enabled?1:0,Strength,Exposure,Shade};}
    public static LightOptions Read(int[] a){
        Bin.Check(a!=null && a.Length==5 && a[0]==1 && (a[1]==0 || a[1]==1),"Unknown terrain lighting settings");
        return new LightOptions(a[1]!=0,a[2],a[3],a[4]);
    }
}

sealed class TerrainLighting {
    readonly Scene world;
    readonly Model model;
    readonly FieldLayout preset;
    readonly float black,scale;
    readonly bool[] groups;
    public readonly float ReferenceGain;
    internal bool PackedBed;
    LightOptions options;
    public LightOptions Options {
        get{return options;}
        set{if(!options.Same(value)){options=value;colors=null;}}
    }
    readonly List<int> eligible=new List<int>(),targets=new List<int>(),writes=new List<int>();
    readonly Dictionary<long,List<int>> bins=new Dictionary<long,List<int>>();
    struct Sample {
        public int Island,Part;
        public float Albedo,Highlight,Light,OldCover,Motion,Match,Shadow;
        public V Normal,BaseNormal;
    }
    Sample[] samples;
    SkyProbe probe;
    bool measured;
    byte[] colors;
    int brighter,darker;
    public int Changed {get{Solve();return writes.Count;}}
    public int Brighter {get{Solve();return brighter;}}
    public int Darker {get{Solve();return darker;}}
    public byte[] Colors {get{Solve();return colors;}}
    public bool Shows(int part){return groups[part];}
    // Display baked bytes on static auxiliary models without evaluating
    // visual links that belong to the primary MOD.
    TerrainLighting(Model piece,float gain){
        model=piece;options=LightOptions.Off;
        groups=new bool[model.Groups.Length];ReferenceGain=gain;
    }
    internal static TerrainLighting AreaDisplay(Scene scene,Model m,float gain){
        var settings=m==scene.Surface?new TerrainLighting(scene,LightOptions.Off,areaSet:true,previewGain:gain):new TerrainLighting(m,gain);
        for(int i=0;i<m.Groups.Length;i++)
            if(AreaAmbient.Solid(m,i))settings.groups[i]=true;
        settings.PackedBed=m==scene.Surface;
        return settings;
    }
    public void Invalidate(){measured=false;colors=null;}

    public TerrainLighting(Scene scene,LightOptions settings,FieldLayout design=null,bool areaSet=false,float? previewGain=null,AreaSurface referenceFloor=null){
        world=scene;preset=design;options=settings;
        bool web=scene.Area.Id=="m01a09";
        black=web?.59f:.36f;scale=web?.0118f:.0105f;
        model=design==null?scene.Surface:design.Level.Models[scene.Surface.Member.Id];
        groups=new bool[model.Groups.Length];
        Bin.Check(groups.Length==scene.Surface.Groups.Length,"Unmatched terrain light groups");
        for(int j=0;j<groups.Length;j++){
            Part p=scene.Surface.Groups[j];
            if(!Supported(model,j) || p.Texture==null || p.TextureName==null)continue;
            // Authored terraces have extra shelves, roots, water and pass-through
            // webs. Limit the final, extended mesh to its reviewed floor groups.
            if(scene.Area.Id=="m04a03" || scene.Area.Id=="m04a09")
                groups[j]=SeawayRoom.Receiver(scene.Area.Id=="m04a03"?3:9,j);
            else if(design!=null && (design.Number==7 || design.Number==8))
                groups[j]=LevelDesign.SoilPart(design.Number,j);
            else if(design!=null && design.Number==9)groups[j]=LevelDesign.BedMaterial(j);
            else if(areaSet)groups[j]=AreaFit.Receives(p.TextureName);
            else groups[j]=FloorTexture(p.TextureName);
        }
        // Stabilize the viewport exposure using the unedited surface only.
        // Do not change exposure when switching the base preview or drawing a
        // stroke. Named designs with an existing colour preview keep its scale.
        ReferenceGain=previewGain??(design==null || design.Number==6?Calibration(referenceFloor):1);
    }
    float Calibration(AreaSurface referenceFloor){
        int count=0;
        var histogram=new int[128];
        Model baseMesh=world.Surface;
        for(int j=0;j<groups.Length;j++)if(groups[j]){
            Part g=baseMesh.Groups[j];
            for(int i=g.Start;i<g.Start+g.Count;i++){
                if(world.VisualLinks[i].Face<0){
                    if(referenceFloor==null)continue;
                    V point=baseMesh.Original[i];
                    var hit=referenceFloor.At(point);
                    if(hit.Outside>100 || Math.Abs(point.Y-hit.Y)>80)continue;
                }
                int at=baseMesh.Offset[i]+24;var data=baseMesh.Bytes;
                int tone=(data[at]+2*data[at+1]+data[at+2])/4;
                if(tone<128){histogram[tone]++;count++;}
            }
        }
        if(count==0)return 1;
        // Keep the upper quartile of the original floor near neutral gain.
        int index=0;int remaining=count*3/4;
        while(index<127 && remaining>=histogram[index])remaining-=histogram[index++];
        return Math.Min(1,1.05f/(black+scale*index));
    }
    internal static bool Supported(Model m,int part) {
        int stride=m.Groups[part].Stride;
        uint layout=Bin.U(m.Bytes,Bin.I(m.Bytes,52)+48*part+20);
        return (stride==28 && layout==0x59DC400B) || (stride==32 && layout==0x3F78800C);
    }
    static readonly string[] GroundNames={"gra","grass","glass","gravel","mud","roc","rock","field","ruin","iseki","jimen","rkusa"};
    static bool FloorTexture(string path){
        string leaf=Path.GetFileName(path).ToLowerInvariant();
        if(!leaf.EndsWith("_bm",StringComparison.Ordinal))return false;
        string stem=leaf.Substring(0,leaf.Length-3);
        stem=stem.Substring(stem.LastIndexOf('_')+1).TrimEnd('0','1','2','3','4','5','6','7','8','9');
        return GroundNames.Contains(stem);
    }
    static bool Caster(Part p) {
        if(p.TextureName==null)return false;
        string name=Path.GetFileName(p.TextureName).ToLowerInvariant();
        return name.EndsWith("_bm",StringComparison.Ordinal) && !name.Contains("_enkei") && !name.Contains("_enk") &&
            !name.Contains("_fog") && !name.Contains("_sky") && !name.Contains("_water") && !name.Contains("_taki") &&
            !name.Contains("_blood") && !name.Contains("_dig") && !name.Contains("_leaf") && !name.Contains("_plant");
    }
    internal struct TextureTone {
        public float Mean,Highlight;
        public TextureTone(Texture texture){
            long sum=0;
            var histogram=new int[256];
            foreach(int c in texture.Pixels){
                int tone=((c>>16)&255)+2*((c>>8)&255)+(c&255);
                histogram[tone/4]++;sum+=tone;
            }
            int remaining=texture.Pixels.Length/20;
            int peak=255;
            while(peak>0 && remaining>=histogram[peak])remaining-=histogram[peak--];
            Mean=Math.Max(16,sum/(4f*texture.Pixels.Length));Highlight=peak;
        }
    }
    const int Cell=360;
    const float Radius=1080;
    static int BinOf(float n){return (int)Math.Floor(n/Cell);}
    static long Key(int x,int z){return ((long)x<<32)|(uint)z;}
    static float Ramp(float v){v=Math.Max(0,Math.Min(1,v));return v*v*(3-2*v);}
    static float Limit(float x,float delta){return Math.Max(-delta,Math.Min(delta,x));}
    void Prepare(){
        int n=model.Points.Length;
        samples=new Sample[n];
        var original=preset==null?world.Ground:preset.Level.Physical["g00"];
        var graph=preset==null?world.BrushSurface:new BrushSurface(original);
        int[] islands=graph.Islands();
        var normals=new V[n];
        var casters=world.Surface.Groups.Select(Caster).ToArray();
        foreach(Tri t in model.Faces){
            if(!groups[t.Part])continue;
            V up=t.Cross(model.Original);
            normals[t.A]+=up;normals[t.B]+=up;normals[t.C]+=up;
        }
        var means=new Dictionary<Texture,TextureTone>();
        for(int j=0;j<groups.Length;j++){
            if(!groups[j])continue;
            var g=model.Groups[j];var source=world.Surface.Groups[j];TextureTone tone;
            if(!means.TryGetValue(source.Texture,out tone))means.Add(source.Texture,tone=new TextureTone(source.Texture));
            for(int i=g.Start;i<g.Start+g.Count;i++){
                var p=model.Original[i];
                V normal=normals[i].Unit;
                if(normal.Y<.55f || model.Normals[i].Y<.42f)continue;
                int at=model.Offset[i]+24;
                byte[] d=model.Bytes;
                if(d[at]>127 || d[at+1]>127 || d[at+2]>127)continue;
                V weight;
                int face=preset==null?world.VisualLinks[i].Face:original.Support(p,105,out weight);
                if(face<0 || islands[face]==0)continue;
                float motion=0;
                if(preset!=null){
                    int k=i-g.Start;
                    motion=k>=source.Count?1:Ramp(Math.Abs(p.Y-world.Surface.Original[source.Start+k].Y)/40);
                    if(preset.Number==7 || preset.Number==8)motion*=preset.Level.FloorExposure(p);
                    foreach(var gate in preset.Gates)motion*=Ramp((p.DistanceXZ(gate.Position)-180)/400);
                }
                samples[i]=new Sample{Island=islands[face],Part=j,Normal=normal,BaseNormal=normal,Light=(d[at]+2*d[at+1]+d[at+2])*.25f,
                    OldCover=-1,Motion=motion,Albedo=tone.Mean,Highlight=tone.Highlight};
                eligible.Add(i);
                long key=Key(BinOf(p.X),BinOf(p.Z));
                List<int> bin;
                if(!bins.TryGetValue(key,out bin))bins.Add(key,bin=new List<int>());
                bin.Add(i);
            }
        }
        probe=new SkyProbe(model.Original,model.Faces.Where(t=>casters[t.Part]));
    }
    // Compare the brightness of nearby textures in the final geometry.
    // Bound each cell's influence so a dense detail strip cannot flood a
    // sparse floor. Reject the other side of a step as well as other floors.
    float LocalMatch(int i){
        var v=samples[i];V p=model.Points[i];
        int x=BinOf(p.X),z=BinOf(p.Z);
        float sum=0,weight=0;
        for(int a=x-3;a<=x+3;a++)for(int b=z-3;b<=z+3;b++){
            List<int> bin;
            if(!bins.TryGetValue(Key(a,b),out bin))continue;
            float total=0,mass=0;
            foreach(int j in bin){
                if(i==j || v.Island!=samples[j].Island)continue;
                V delta=model.Points[j]-p;
                float d2=delta.Dot(delta);
                if(d2>=Radius*Radius || Math.Abs(delta.Y)>370)continue;
                var q=samples[j];
                float threshold=68+.115f*(float)Math.Sqrt(d2);
                float gap=Math.Max(Math.Abs(delta.Dot(v.Normal)),Math.Abs(delta.Dot(q.Normal)));
                if(gap>=threshold || v.Normal.Dot(q.Normal)<.69f)continue;
                float w=(1-d2/(Radius*Radius))*(1-gap/threshold);
                // Compare material-modulated brightness first. Averaging the
                // raw RGB of light clay and dark soil can create a bright seam.
                w=w*w*(1-.48f*q.Motion);
                float gain=Limit(q.Albedo/v.Albedo-1,.96f);
                float reference=q.Light+(q.Light+black/scale)*gain;
                total+=w*Limit(reference-v.Light,54);mass+=w;
            }
            if(mass>0){
                float scale=1/Math.Max(1,mass);
                sum+=total*scale;weight+=mass*scale;
            }
        }
        return sum/(weight+.32f);
    }
    static readonly V Sun=new V(-.45f,.83f,-.31f).Unit;
    // Positions, neighbourhoods and the refitted tree stay read-only during
    // a batch. Each worker owns one output vertex, in a fixed sample order.
    static readonly ParallelOptions Workers=new ParallelOptions{MaxDegreeOfParallelism=Math.Max(1,Math.Min(6,Environment.ProcessorCount-1))};
    internal bool Serial {get;set;}
    void Evaluate(Action<int> fn){
        if(Serial || targets.Count<96 || Workers.MaxDegreeOfParallelism==1){
            foreach(int i in targets)fn(i);
        }else Parallel.For(0,targets.Count,Workers,j=>fn(targets[j]));
    }
    void Measure(){
        if(samples==null)Prepare();
        targets.Clear();
        bool oldMissing=false;
        foreach(int i in eligible){
            if(preset==null){
                V delta=model.Points[i]-model.Original[i];
                samples[i].Motion=Ramp((delta.X==0 && delta.Z==0?Math.Abs(delta.Y):delta.Length)/36);
                if(samples[i].Motion>0 && samples[i].OldCover<0)oldMissing=true;
            }
            if(samples[i].Motion>0)targets.Add(i);
        }
        if(targets.Count>0){
            if(preset==null){
                var normals=new V[samples.Length];
                foreach(Tri t in model.Faces){
                    if(!groups[t.Part])continue;
                    V up=t.Cross(model.Points);
                    normals[t.A]+=up;normals[t.B]+=up;normals[t.C]+=up;
                }
                foreach(int i in eligible){
                    samples[i].Normal=normals[i].Unit;
                    V before=samples[i].BaseNormal,after=samples[i].Normal;
                    if(after.Y<.5f || before.Dot(after)<=.01f ||
                        Model.Rotate(before,after,model.Normals[i]).Y<.42f)samples[i].Motion=0;
                }
                if(oldMissing){
                    probe.Refit(model.Original);
                    Evaluate(i=>{
                        if(samples[i].OldCover<0)samples[i].OldCover=probe.Cover(model.Original,model.Original[i],samples[i].BaseNormal);
                    });
                }
                probe.Refit(model.Points);
            }
            Evaluate(i=>{
                var s=samples[i];
                if(s.Motion<=0)return;
                float cover=probe.Cover(model.Points,model.Points[i],s.Normal);
                float tilt=Math.Max(0,s.Normal.Dot(Sun))-Math.Max(0,s.BaseNormal.Dot(Sun));
                float change=preset==null?36*(s.OldCover-cover)+16*tilt:0;
                // The named designs already contain an authored colour pass.
                // Only soften residual jumps there, never replace that pass.
                samples[i].Match=LocalMatch(i)*(preset==null?.90f:.58f);
                samples[i].Shadow=Limit(change-(preset==null?12:8)*cover,30);
            });
        }
        measured=true;
    }
    static byte Channel(byte c,int shift){return (byte)Math.Max(0,Math.Min(127,c+shift));}
    void Solve(){
        if(colors!=null)return;
        writes.Clear();brighter=darker=0;
        byte[] source=model.Bytes;
        if(!options.Enabled || options.Strength==0 || (preset==null && model.Changes==0)){colors=source;return;}
        if(!measured)Measure();
        byte[] result=source;
        foreach(int i in targets){
            var s=samples[i];
            float gain=Math.Max(.45f,Math.Min(1.46f,(s.Light+34)/110));
            float automatic=s.Match;
            // Softly constrain hot patches using the upper 5% of the base
            // texture. Leave manual exposure outside this automatic limit.
            float peak=s.Highlight*ReferenceGain*(black+scale*(s.Light+Math.Max(0,automatic)));
            if(automatic>0)automatic*=1-Ramp((peak-193)/56);
            float rolloff=9*Ramp((peak-219)/76);
            automatic=automatic>0?automatic-rolloff:Math.Min(automatic,-rolloff);
            // Apply the relative change in shade after limiting the base
            // match. A bright surface must still respond to a new occluder.
            automatic+=gain*s.Shadow*(options.Shade*.01f);
            float value=Limit(automatic,38)+options.Exposure;
            int shift=(int)Math.Round(s.Motion*options.Strength*.01f*value);
            if(shift==0)continue;
            int at=model.Offset[i]+24;
            byte r=Channel(source[at],shift),g=Channel(source[at+1],shift),b=Channel(source[at+2],shift);
            if(r==source[at] && g==source[at+1] && b==source[at+2])continue;
            if(result==source)result=(byte[])source.Clone();
            result[at]=r;result[at+1]=g;result[at+2]=b;
            writes.Add(i);
            if(shift>0)brighter++;else darker++;
        }
        colors=result;
    }
    public void Write(byte[] output){
        Bin.Check(output.Length==model.Bytes.Length && output!=model.Bytes,"Unexpected lighting destination");
        Solve();
        foreach(int i in writes){
            int at=model.Offset[i]+24;
            Buffer.BlockCopy(colors,at,output,at,3);
        }
    }
    public string Digest(){
        Solve();
        using(var stream=new MemoryStream())
        using(var b=new BinaryWriter(stream)){
            foreach(int x in options.Pack())b.Write(x);
            // An optional approach appends vertices to the end of one part.
            // Keep identities stable even when the next global offset moves.
            foreach(int i in writes){
                int part=samples[i].Part;
                b.Write(part);b.Write(i-model.Groups[part].Start);
                b.Write(colors,model.Offset[i]+24,3);
            }
            return Bin.Hash(stream.ToArray());
        }
    }
    public object Report(){
        string digest=Digest();
        return new {method="terrain-light/1",enabled=options.Enabled,strength=options.Strength,exposure=options.Exposure,
            shade=options.Shade,changed=writes.Count,brighter=brighter,darker=darker,sha256=digest};
    }
}
}
