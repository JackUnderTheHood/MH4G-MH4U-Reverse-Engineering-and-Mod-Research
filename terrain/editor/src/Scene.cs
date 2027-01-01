using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace Terrain {
enum Tool { Select,Raise,Lower,Flatten,Smooth,Ramp,Target,Step,Soften,Protect,Release }
sealed class BrushSettings {
    public Tool Tool=Tool.Raise;
    public float Radius=245,Strength=1,Falloff=1,Delta=30,Height=0,Rate;
    public bool Flow=true,Clip,LevelLocked;
    public BrushSettings Copy(){return (BrushSettings)MemberwiseClone();}
}
sealed class Snapshot {
    public V[] Points;public bool[] Protected;
    public LightOptions Light;
    public Snapshot(Scene s) { Light=s.Light;Points=(V[])s.Ground.Points.Clone();Protected=(bool[])s.Mask.Clone(); }
    public bool Matches(Scene s) {
        if(!Light.Same(s.Light))return false;
        for(int i=0;i<Points.Length;i++)
            if(Points[i].Y!=s.Ground.Points[i].Y || Protected[i]!=s.Mask[i])return false;
        return true;
    }
    public Snapshot Clone() {
        var copy=(Snapshot)MemberwiseClone();
        copy.Points=(V[])Points.Clone();copy.Protected=(bool[])Protected.Clone();
        return copy;
    }
}
struct Binding {
    public int Face; public V Weight;
    public float Delta(Collision g) {
        return Delta(g,g.Points);
    }
    public float Delta(Collision g,V[] p) {
        if(Face<0)return 0;
        Tri t=g.Faces[Face];
        return (p[t.A].Y-g.Original[t.A].Y)*Weight.X+
            (p[t.B].Y-g.Original[t.B].Y)*Weight.Y+
            (p[t.C].Y-g.Original[t.C].Y)*Weight.Z;
    }
}
sealed partial class Scene {
    public Source Source;
    public Profile Origin;
    public string OriginCode;
    public Area Area;
    public AreaRules Rules;
    public Arc Shared,Visual;
    public Collision Ground,Shell;
    public Dictionary<string,Collision> Layers=new Dictionary<string,Collision>();
    public Model Surface;
    public bool LegacyLighting;
    public LightOptions Light {
        get {return Surface==null || Surface.Lighting==null?LightOptions.Off:Surface.Lighting.Options;}
        set {Bin.Check(Writable && Surface.Lighting!=null,"Lighting requires an editable terrain model");Surface.Lighting.Options=value;}
    }
    public void SetLight(LightOptions settings,bool start=true){
        if(Light.Same(settings))return;
        Bin.Check(stroke==null,"Finish the brush stroke before adjusting light");
        if(start || Undo.Count==0)Undo.Push(new Snapshot(this));
        Redo.Clear();
        Light=settings;
    }
    public List<V> Markers=new List<V>();
    public List<string> Notes=new List<string>();
    public string Restriction;
    public const int Anchor=410;
    public const float Limit=415;
    public bool Writable { get { return Restriction==null; } }
    public int Site {get{return Rules==null?Anchor:Rules.Focus;}}
    public V Center {get {return Writable?Ground.Original[Site]:Ground!=null?Mean(Ground.Original):Mean(Surface.Original);}}
    public static V Mean(V[] p){return new V(p.Average(q=>q.X),p.Average(q=>q.Y),p.Average(q=>q.Z));}
    public bool[] Mask,Border;
    public int[][] Neighbors;
    public BrushSurface BrushSurface;
    public Binding[] VisualLinks,ShellLinks;
    internal readonly List<Binding> FixedContacts=new List<Binding>();
    public Stack<Snapshot> Undo=new Stack<Snapshot>(),Redo=new Stack<Snapshot>();
    Snapshot saved;
    public bool Dirty {get{return saved!=null && !saved.Matches(this);}}
    public void MarkSaved() {saved=new Snapshot(this);}
    public void CopySavedState(Scene previous) {saved=previous.saved.Clone();}
    Snapshot stroke;
    int seed;
    V initial;
    float[] maximum;
    public V[] PickingPoints {get{return stroke==null?Ground.Points:stroke.Points;}}
    public bool[] PickingMask {get{return stroke==null?Mask:stroke.Protected;}}
    TrialLimits limits;
    float requestedMotion,acceptedMotion;
    public bool ReachedLimit {get{return LimitReason!=null;}}
    public string LimitReason {get;private set;}
    public float MotionRatio {get{return requestedMotion>0?acceptedMotion/requestedMotion:1;}}
    public Scene(Source source,Area area) {
        Source=source;Area=area;
        Origin=source.Game;
        if(area.Shared!=null)Shared=new Arc(area.Shared.Read());
        if(area.Visual!=null)Visual=area.Visual==area.Shared?Shared:new Arc(area.Visual.Read());
        string name=area.Prefix;
        if(Shared!=null) {
            Entry baseMesh=Shared.Find(Entry.SBC,name+"-a-g00") ??
                Shared.Entries.FirstOrDefault(e=>e.Type==Entry.SBC && e.Leaf.EndsWith(area.Id.Substring(3)+"d-a-g00"));
            if(baseMesh!=null) {
                string prefix=baseMesh.Leaf.Substring(0,baseMesh.Leaf.Length-6);
                foreach(var e in Shared.Entries.Where(x=>x.Type==Entry.SBC && x.Leaf.StartsWith(prefix+"-a-"))) {
                    string suffix=e.Leaf.Substring(prefix.Length+3);
                    try { Layers[suffix]=new Collision(Shared.Raw(e),e); }
                    catch(Exception ex) { Notes.Add(e.Leaf+" • "+ex.Message); }
                }
                Layers.TryGetValue("g00",out Ground);Layers.TryGetValue("g00-shell",out Shell);
                Entry info=Shared.Find(Entry.SIS,prefix+"-info");
                if(info!=null)ReadMarkers(Shared.Raw(info));
            }
        }
        if(Visual!=null) {
            var e=Visual.Find(Entry.MOD,name);
            if(e!=null)try {
                Surface=new Model(Visual.Raw(e),e);
                if(Surface.Faces.Length!=Bin.I(Surface.Bytes,20))
                    Notes.Add("Strip triangles • "+Surface.Faces.Length+" decoded, "+Bin.I(Surface.Bytes,20)+" declared. Original indices preserved.");
                Surface.Materials(Visual);
            }
                catch(Exception ex){Notes.Add(name+" • "+ex.Message);}
        }
        Restriction="Preview only · this area has no qualified writer.";
        if(Ground==null || Surface==null) {
            Restriction="Read only · "+(Ground==null?"ground":"static model")+" unavailable.";return;
        }
        Rules=AreaRules.Get(area.Id);
        if(Rules==null)return;
        if(Shared.Sha!=source.Game.Main || Visual.Sha!=Rules.VisualHash(source.Game) || Shell==null || Layers.Count!=5 ||
           area.Shared.Key!=(source.Game.Region=="JPN"?"data/":"loc/data/")+"m01.arc" ||
           area.Visual.Key!=(source.Game.Region=="JPN"?"data/":"loc/data/")+area.Id+".arc") {
            Restriction="Preview only · source hashes, paths or layers differ.";return;
        }
        Ground.SteppeLayout=Shell.SteppeLayout=!Rules.Reference;
        Surface.Rules=Rules;
        Ground.CheckIndex();Shell.CheckIndex();Ground.CheckEdges(null);Shell.CheckEdges(null);
        Restriction=null;
        Bin.Check(CommonGeometry.Measure(this)==Rules.Geometry,"Geometry profile mismatch for "+area.Id);
        Setup();
        Surface.Lighting=new TerrainLighting(this,LightOptions.Default);
        MarkSaved();
    }
    void ReadMarkers(byte[] d) {
        Bin.Check(Bin.I(d,0)==0x534953 && Bin.I(d,4)==6,"SIS layout");
        int p=24;
        foreach(int stride in new[]{28,28,20,24}) {
            int n=Bin.I(d,p);p+=4;Bin.Check(n>=0 && n<=(d.Length-p)/stride,"SIS bounds");
            for(int i=0;i<n;i++,p+=stride)Markers.Add(V.Read(d,p+4));
        }
        Bin.Check(p==d.Length,"Unexpected SIS tail");
    }
    void Setup() {
        int count=Ground.Points.Length;
        Mask=new bool[count];Border=new bool[count];
        var neighbors=Enumerable.Range(0,count).Select(x=>new HashSet<int>()).ToArray();
        for(int f=0;f<Ground.Faces.Length;f++) {
            var t=Ground.Faces[f];
            for(int j=0;j<3;j++) {
                int a=t[j],b=t[(j+1)%3];
                if(Ground.Normals[f].Y<0.65f || Ground.Bytes[Ground.FaceAt+f*32+24+j]==0)
                    Border[a]=Border[b]=true;
                else {neighbors[a].Add(b);neighbors[b].Add(a);}
            }
        }
        Neighbors=neighbors.Select(h=>h.OrderBy(i=>i).ToArray()).ToArray();
        if(Ground.SteppeLayout)for(int i=0;i<count;i++)Border[i]|=Ground.Fixed[i];
        Bin.Check(Rules.Sites.All(i=>i>=0 && i<count && !Border[i]),"Protected patch site for "+Area.Id);
        BrushSurface=new BrushSurface(Ground);
        VisualLinks=Bind(Surface,40); ShellLinks=Bind(Shell,85);
    }
    Binding[] Bind(Mesh target,float limit) {
        Binding[] map=new Binding[target.Points.Length];
        // A ledge can duplicate a position in a floor pass and a vertical
        // or downward-facing pass. Pin both copies at their shared edge.
        var pinned=new HashSet<V>();
        if(!Rules.Reference) {
            if(target==Surface)for(int j=0;j<map.Length;j++)if(Surface.Normals[j].Y<0.42f)pinned.Add(target.Original[j]);
            foreach(int id in target==Surface?Rules.FixedModel:Rules.FixedShell) {
                V q=target.Original[id];
                if(!pinned.Add(q))continue;
                var link=new Binding();
                link.Face=Ground.Support(q,limit,out link.Weight);
                Bin.Check(link.Face>=0,"Missing support at a pinned contact");
                FixedContacts.Add(link);
            }
        }
        for(int j=0;j<map.Length;j++) {
            V p=target.Original[j];
            map[j].Face=-1;
            if((target==Surface && Surface.Normals[j].Y<0.42f) || pinned.Contains(p))continue;
            map[j].Face=Rules.Reference?Ground.Closest(p,limit,out map[j].Weight):Ground.Support(p,limit,out map[j].Weight);
        }
        return map;
    }
    void Sync(Mesh target,Binding[] links) {
        for(int i=0;i<links.Length;i++)
            target.Points[i].Y=target.Original[i].Y+links[i].Delta(Ground);
    }
    public void Synchronize() {
        Sync(Surface,VisualLinks);Sync(Shell,ShellLinks);
        if(Surface.Lighting!=null)Surface.Lighting.Invalidate();
    }
    public void Begin(int face,V point) {
        Bin.Check(Writable && face>=0 && face<Ground.Faces.Length,"Pick a ground triangle first");
        Bin.Check(stroke==null,"A stroke is already in progress");
        seed=face;initial=point;stroke=new Snapshot(this);
        LimitReason=null;requestedMotion=acceptedMotion=0;
        maximum=new float[Mask.Length];
    }
    // A direct dab is one peak-weight stamp. Flow strokes integrate multiple
    // samples, then synchronize the two dependent meshes once per frame.
    public void Dab(BrushSettings brush,V point,int face) {
        if(stroke==null)return;
        Paint(brush,point,face,0,false);
        Synchronize();
    }
    public void PreviewSlope(BrushSettings brush,GroundHit start,GroundHit end) {
        seed=start.Face;initial=start.Point;
        var slope=brush.Copy();
        slope.Delta=end.Point.Y-start.Point.Y;
        Dab(slope,end.Point,end.Face);
    }
    public bool InTrial(int id) {return Ground.Original[id].DistanceXZ(Center)<=Limit;}
    public void Paint(BrushSettings brush,V point,int face,float seconds,bool strong) {
        if(stroke==null)return;
        bool ramp=brush.Tool==Tool.Ramp;
        bool flow=seconds>0 && !ramp;
        V a=ramp?initial:point;
        if(ramp) {
            Array.Copy(stroke.Points,Ground.Points,Mask.Length);
            Array.Clear(maximum,0,maximum.Length);
            LimitReason=null;requestedMotion=acceptedMotion=0;
            if(a.DistanceXZ(point)<2)return;
        }
        bool smooth=brush.Tool==Tool.Smooth || brush.Tool==Tool.Soften;
        var basis=flow?(smooth?(V[])Ground.Points.Clone():Ground.Points):stroke.Points;
        var pending=brush.Clip?new List<Edit>():null;
        foreach(int id in BrushSurface.Footprint(a,point,ramp?seed:face,brush.Radius)) {
            if(Border[id] || (brush.Clip && !Rules.Allowed(id)))continue;
            V p=basis[id];
            float distance=BrushSurface.Distance(p,a,point);
            float mix=BrushSurface.Weight(distance,brush.Radius,brush.Falloff,brush.Tool==Tool.Step)*brush.Strength;
            if(!flow) {
                if(mix<=maximum[id])continue;
                maximum[id]=mix;
            }
            if(brush.Tool==Tool.Protect || brush.Tool==Tool.Release){Mask[id]=brush.Tool==Tool.Protect;continue;}
            if(Mask[id] || brush.Tool==Tool.Select)continue;
            float delta=brush.Delta;
            switch(brush.Tool) {
                case Tool.Raise:delta=Math.Abs(delta);break;
                case Tool.Lower:delta=-Math.Abs(delta);break;
                case Tool.Flatten:delta=initial.Y-p.Y;break;
                case Tool.Smooth:delta=Neighbors[id].Average(j=>basis[j].Y)-p.Y;break;
                case Tool.Ramp:delta=initial.Y+BrushSurface.Along(p,initial,point)*brush.Delta-p.Y;break;
                case Tool.Target:delta=brush.Height-p.Y;break;
                case Tool.Soften:delta=(initial.Y+Neighbors[id].Average(j=>basis[j].Y))*0.5f-p.Y;break;
            }
            if(flow) {
                if(smooth)mix=1-(float)Math.Exp(-(strong?3.2:0.8)*seconds*mix);
                else if(brush.Tool==Tool.Target || brush.Tool==Tool.Flatten) {
                    delta=Math.Sign(delta)*Math.Min(Math.Abs(delta),mix*seconds*(brush.Rate>0?brush.Rate:60));
                    mix=1;
                } else {
                    if(brush.Rate>0)delta=Math.Sign(delta)*brush.Rate;
                    mix*=seconds;
                }
            }
            float y=Math.Max(-9999,Math.Min(9999,p.Y+delta*mix));
            if(!brush.Clip){Ground.Points[id].Y=y;continue;}
            if(y==Ground.Points[id].Y)continue;
            pending.Add(new Edit{Vertex=id,Y=y});
        }
        if(pending!=null && pending.Count>0)ApplyPending(pending);
    }
    internal void ApplyPending(List<Edit> pending) {
        if(limits==null)limits=new TrialLimits(this);
        foreach(var e in pending)requestedMotion+=Math.Abs(e.Y-Ground.Points[e.Vertex].Y);
        string reason=limits.Constrain(pending);
        if(reason!=null)LimitReason=reason;
        foreach(var e in pending) {
            acceptedMotion+=Math.Abs(e.Y-Ground.Points[e.Vertex].Y);
            Ground.Points[e.Vertex].Y=e.Y;
        }
    }
    public void Cancel() {
        if(stroke==null)return;
        Ground.Points=stroke.Points;Mask=stroke.Protected;
        stroke=null;
        Synchronize();
    }
    public void Finish() {
        if(stroke==null)return;
        if(!stroke.Matches(this)) {
            Undo.Push(stroke);Redo.Clear();
        }
        stroke=null;
    }
    public void History(bool redo) {
        var from=redo?Redo:Undo;var to=redo?Undo:Redo;if(from.Count==0)return;
        to.Push(new Snapshot(this));var s=from.Pop();Ground.Points=s.Points;Mask=s.Protected;Light=s.Light;
        Synchronize();
    }
    public void Reset() {
        if(!Writable)return;
        stroke=new Snapshot(this);Ground.Reset();Array.Clear(Mask,0,Mask.Length);Synchronize();Finish();
    }
    public int AnchorFace {get{return Array.FindIndex(Ground.Faces,t=>t.A==Site || t.B==Site || t.C==Site);}}
    public void Example() {
        Bin.Check(Writable && Rules.Reference,"The +30 reference belongs to m01a01.");
        Snapshot before=new Snapshot(this);
        Ground.Reset();Array.Clear(Mask,0,Mask.Length);
        Begin(AnchorFace,Center);Dab(new BrushSettings(),Center,AnchorFace);
        stroke=before;Finish();
    }
}
}
