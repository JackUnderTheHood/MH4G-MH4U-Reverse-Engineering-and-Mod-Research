using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

namespace Terrain {
// A portable plan stores the grading recipe and local preferences. It never
// serializes a game vertex, an installation path or a region's opaque bytes.
sealed class FieldMark {
    public int Face,Radius,Height;
    public string Kind;
    public FieldMark Copy(){return (FieldMark)MemberwiseClone();}
}
sealed class FieldChoice {
    // Derived from the checksummed plan revision. Keep this out of the JSON.
    internal bool OpenFord,RestoreWestBank,InitialApproach,LevelRoom,SyncItems,Terraced,Seltas,Clearance,Monsters,PoolFit,MeadowFit,Refined,Trail,AlignBanks,BridgeAndShade,RaisedBridge;
    internal static int Bit(string id){
        return id=="m01a04"?1:id=="m01a07"?2:id=="m01a06"?4:id=="m01a08"?8:id=="m01a09"?64:0;
    }
    internal bool WithRoute { get{return !LevelRoom && Route;} }
    public string Area,Geometry;
    public bool Include,Route;
    public int Strength;
    public int[] Lighting;
    internal bool SupportsLight;
    internal LightOptions Light {get{return Lighting==null || !SupportsLight?LightOptions.Off:LightOptions.Read(Lighting);}}
    public List<FieldMark> Marks=new List<FieldMark>();
    public FieldChoice Copy(){
        var copy=(FieldChoice)MemberwiseClone();
        if(Lighting!=null)copy.Lighting=(int[])Lighting.Clone();
        copy.Marks=Marks.Select(m=>m.Copy()).ToList();
        return copy;
    }
    public void Validate() {
        if(Lighting!=null)LightOptions.Read(Lighting);
        var r=AreaRules.Get(Area);
        Bin.Check(r!=null && !r.Reference && Geometry==r.Geometry,"Unknown field profile");
        Bin.Check(!LevelRoom || (Terraced?Bit(Area)!=0:Area=="m01a04" || Area=="m01a07"),"No level design for this area");
        Bin.Check(!Route || Area=="m01a07","The continuous approach is specific to Area 07");
        Bin.Check(Strength>=0 && Strength<=100 && Marks!=null && Marks.Count<=128,"Invalid field intensity or mark count");
        foreach(var m in Marks)
            Bin.Check(m!=null && m.Face>=0 && m.Face<65535 && m.Radius>=125 && m.Radius<=3000 &&
                m.Height>=-5000 && m.Height<=10000 && (m.Kind=="Level" || m.Kind=="Protect"),"Invalid field mark");
    }
    public string ShapeKey() {return Area+(OpenFord?"-ford083-":RestoreWestBank?"-bank082-":RaisedBridge?"-crossing081-":BridgeAndShade?"-terrace078-":AlignBanks?"-terrace077-":Trail?"-terrace076-":Refined && Area=="m01a09"?"-terrace075-":Refined?"-terrace074-":MeadowFit?"-terrace073-":PoolFit?"-terrace072-":Clearance?"-terrace071-":Terraced?"-terrace070-":LevelRoom?"-level060-":InitialApproach?"-050-":"-")+Bin.Hash(Encoding.UTF8.GetBytes(FieldJson.Marks(Marks)));}
}
sealed class FieldProject {
    public string Format,Revision,Checksum;
    // Bit 0 selects the Area 04 basin. Bit 1 selects the single Area 07 floor.
    // Preserve the underlying grade, route and marks for reversible comparison.
    public int LevelMask;
    public List<FieldChoice> Areas;
    public static FieldProject New(params int[] include) {
        var list=new List<FieldChoice>();
        foreach(int n in new[]{4,7,2,3,6,8,9}){
            string id="m01a"+n.ToString("00");
            list.Add(new FieldChoice{Area=id,Geometry=AreaRules.Get(id).Geometry,Strength=100,
                Include=include.Contains(n),Route=n==7});
        }
        return new FieldProject{Format="MH4T/field/1",Revision="0.5.1",Areas=list};
    }
    // Version 2 adds per-room lighting to the plan. The geometry revision
    // remains independent so adopting lighting never upgrades existing rooms.
    public static FieldProject Adaptive(params int[] include) {
        var p=Terraces(include);
        p.Format="MH4T/field/2";
        foreach(var row in p.Areas)row.Lighting=LightOptions.Default.Pack();
        p.Validate();
        return p;
    }
    public void SetLight(FieldChoice row,LightOptions value){
        Bin.Check(Areas.Contains(row) && row.SupportsLight,"Switch to grading or the latest design to adjust lighting");
        if(Format=="MH4T/field/1"){
            Format="MH4T/field/2";
            foreach(var a in Areas)a.Lighting=LightOptions.Off.Pack();
        }
        row.Lighting=value.Pack();
        Validate();
    }
    public FieldProject Copy(){
        var p=(FieldProject)MemberwiseClone();p.Areas=Areas.Select(a=>a.Copy()).ToList();return p;
    }
    public static FieldProject LevelPlan(params int[] include) {
        var p=New(include);
        p.LevelMask=(include.Contains(4)?1:0)|(include.Contains(7)?2:0);
        p.Revision="0.6.0";p.Validate();
        return p;
    }
    // Bits 4 and 5 select the wall targets and the placement pass independently.
    // Bit 6 enables the lower floor in Area 09. Bits 4 and 5 keep their published meanings.
    public const string Current="0.8.3";
    bool HasNativeBridge {get{return Revision=="0.8.1" || Revision=="0.8.2" || Revision==Current;}}
    internal bool HasGroundShade {get{return Revision=="0.7.8" || HasNativeBridge;}}
    internal bool HasLedges {get{return Revision=="0.7.6" || Revision=="0.7.7" || HasGroundShade;}}
    internal bool HasClearing {get{return Revision=="0.7.5" || HasLedges;}}
    internal bool HasRefit {get{return Revision=="0.7.4" || HasClearing;}}
    internal bool HasActors {get{return Revision=="0.7.1" || Revision=="0.7.2" || Revision=="0.7.3" || HasRefit;}}
    internal bool IsTerrace {get{return Revision=="0.7.0" || HasActors;}}
    public void UpgradeTerraces(){
        Bin.Check(IsTerrace,"Choose terraces first");
        Revision=Current;
        Validate();
    }
    public void SyncMonsters(bool enabled){
        Bin.Check(IsTerrace,"Choose terraces first");
        if(!HasActors)Revision=Current;
        LevelMask=enabled?LevelMask|32:LevelMask&~32;
        Validate();
    }
    public static FieldProject Terraces(params int[] include) {
        var p=New(include);
        p.Revision=Current;p.LevelMask=32;
        foreach(var a in p.Areas)if(a.Include)p.LevelMask|=FieldChoice.Bit(a.Area);
        if((p.LevelMask&2)!=0)p.LevelMask|=16;
        p.Validate();
        return p;
    }
    public void UseTerraces(bool enabled){
        Bin.Check(Revision=="0.6.0" || IsTerrace,"Use a synchronized field plan");
        if(enabled){
            Revision=Current;LevelMask|=32;
            foreach(var row in Areas)if(row.Include)LevelMask|=FieldChoice.Bit(row.Area);
            if((LevelMask&2)!=0)LevelMask|=16;
        }else{
            Revision="0.6.0";LevelMask&=3;
        }
        Validate();
    }
    public void SyncGathering() {
        Bin.Check(Revision=="0.5.1","Use a 0.5.1 grade or approach for this upgrade");
        Revision="0.6.0";Validate();
    }
    public void ChooseLevel(FieldChoice row,bool active) {
        Bin.Check(Areas.Contains(row) && FieldChoice.Bit(row.Area)!=0 && (IsTerrace || FieldChoice.Bit(row.Area)<=2),"No preset in this revision");
        Bin.Check(Revision!="0.5.0","Upgrade the older approach before editing this plan.");
        int bit=FieldChoice.Bit(row.Area);
        Bin.Check(bit!=64 || HasClearing,"Upgrade this plan to use the floor below the vines.");
        LevelMask=active?LevelMask|bit:LevelMask&~bit;
        if(IsTerrace){
            if((LevelMask&2)==0)LevelMask&=~16;
        }else Revision="0.6.0";
        Validate();
    }
    public string Digest(){
        return Bin.Hash(Encoding.UTF8.GetBytes(Format+"\n"+Revision+"\n"+
            ((Revision=="0.6.0" || IsTerrace)?LevelMask.ToString(System.Globalization.CultureInfo.InvariantCulture)+"\n":"")+FieldJson.Areas(Areas)));
    }
    public void Validate() {
        bool terrace=IsTerrace;
        Bin.Check(LevelMask>=0 && (terrace?LevelMask<=(HasClearing?127:HasActors?63:31) && ((LevelMask&16)==0 || (LevelMask&2)!=0):
            LevelMask<=3 && (Revision=="0.6.0" || LevelMask==0)),"Unexpected room selection");
        Bin.Check((Format=="MH4T/field/1" || Format=="MH4T/field/2") && (Revision=="0.5.0" || Revision=="0.5.1" || Revision=="0.6.0" || terrace) && Areas!=null && Areas.Count==7 &&
            Areas.All(q=>q!=null) && Areas.Select(q=>q.Area).Distinct().Count()==7,"Unsupported field project");
        foreach(var a in Areas){
            a.LevelRoom=(LevelMask&FieldChoice.Bit(a.Area))!=0;
            a.Terraced=terrace && a.LevelRoom;
            a.SupportsLight=!a.LevelRoom || HasGroundShade;
            Bin.Check((a.Lighting!=null)==(Format=="MH4T/field/2"),"Missing or unexpected per-area lighting");
            a.Clearance=a.Terraced && HasActors;
            a.PoolFit=a.Terraced && (Revision=="0.7.2" || Revision=="0.7.3" || HasRefit) && a.Area=="m01a06";
            a.MeadowFit=a.Terraced && (Revision=="0.7.3" || HasRefit) && a.Area=="m01a08";
            a.Refined=a.Terraced && HasRefit && a.Area!="m01a06";
            a.Trail=a.Refined && HasLedges;
            a.AlignBanks=a.Trail && a.Area=="m01a07" && Revision!="0.7.6";
            a.BridgeAndShade=a.Trail && a.Area!="m01a09" && HasGroundShade;
            a.OpenFord=a.BridgeAndShade && a.Area=="m01a04" && Revision==Current;
            a.RaisedBridge=a.BridgeAndShade && a.Area=="m01a04" && HasNativeBridge && !a.OpenFord;
            a.RestoreWestBank=a.OpenFord || (a.RaisedBridge && Revision=="0.8.2");
            a.Monsters=a.Clearance && (LevelMask&32)!=0;
            a.Seltas=a.Terraced && a.Area=="m01a07" && (LevelMask&16)!=0;
            a.SyncItems=Revision=="0.6.0" || terrace;
            a.Validate();
            a.InitialApproach=Revision=="0.5.0" && a.Area=="m01a07";
        }
    }
    public static FieldProject Read(string path) {
        Bin.Check(new FileInfo(path).Length<1048576,"Field project exceeds the size limit");
        var p=new JavaScriptSerializer().Deserialize<FieldProject>(File.ReadAllText(path));
        Bin.Check(p!=null,"Empty field project");
        p.Validate();Bin.Check(p.Checksum==p.Digest(),"Field project checksum mismatch");
        return p;
    }
    public void Save(Source src,string path) {
        Validate();Output.Guard(src,path);
        Bin.Check(Path.GetExtension(path).ToLowerInvariant()==".mhfield","Choose an .mhfield file");
        string tmp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        Checksum=Digest();
        try {
            File.WriteAllText(tmp,FieldJson.Document(this));
            Bin.Check(Read(tmp).Digest()==Checksum,"Field plan read-back failed");
            if(File.Exists(path))File.Replace(tmp,path,null);else File.Move(tmp,path);
        } finally {
            if(File.Exists(tmp))File.Delete(tmp);
        }
    }
}
sealed partial class FieldLayout {
    public string ShapeKey;
    public int Iterations,LevelPasses;
    public double Residual,LevelResidual;
    public bool Route;
    public int Strength;
    public Causeway Bank;
    public FieldGathering Gathering;
    readonly List<Tuple<FieldMark,V>> targets=new List<Tuple<FieldMark,V>>();
    void ApplyMarks(FieldChoice area) {
        ShapeKey=area.ShapeKey();
        foreach(var a in area.Marks) {
            Bin.Check(a.Face<Ground.Faces.Length,"No such ground face in "+area.Area);
            var t=Ground.Faces[a.Face];var p=Ground.Original;
            var q=(p[t.A]+p[t.B]+p[t.C])*(1f/3);
            if(a.Kind=="Level")targets.Add(Tuple.Create(a.Copy(),q));
            else {
                Lock(Ground,t);
                foreach(var node in Nodes)
                    if(node.Point.DistanceXZ(q)<=a.Radius && Math.Abs(node.Point.Y-q.Y)<600)node.Locked=true;
            }
        }
    }
    public double Goal(V p) {
        double value=Ideal(p);
        foreach(var pair in targets) {
            var mark=pair.Item1;
            double effect=Smooth(1-p.DistanceXZ(pair.Item2)/mark.Radius)*Smooth(1-Math.Abs(p.Y-pair.Item2.Y)/650);
            value+=effect*(mark.Height-p.Y-value);
        }
        return value;
    }
    public TerrainLighting Lighting;
    public void ConfigureLight(FieldChoice area){
        if(!area.SupportsLight || area.Lighting==null){Lighting=null;return;}
        if(Lighting==null)Lighting=new TerrainLighting(World,area.Light,Level==null?null:this);
        else Lighting.Options=area.Light;
    }
    public void Set(FieldChoice area) {
        area.Validate();
        ConfigureLight(area);
        if(area.LevelRoom){
            Bin.Check(Level!=null && ShapeKey==area.ShapeKey(),"Open the level design first");
            return;
        }
        Bin.Check(Solution!=null && ShapeKey==area.ShapeKey(),"Solve the updated field first");
        Strength=area.Strength;Route=area.Route;
        Position(Strength*.01);
        if(Route){
            if(Bank==null)Bank=new Causeway(area.InitialApproach);
            Causeway.SetCap((Collision)Walls.Mesh);
            Causeway.SetCap((Collision)WallShell.Mesh);
        }
        foreach(var gate in Gates)foreach(int j in gate.Faces)
            Bin.Check(!Ground.Faces[j].Changed(Ground.Original,Ground.Mesh.Points),"Changed SIS support in "+area.Area);
        Gathering=area.SyncItems?new FieldGathering(this):null;
    }
    public static FieldLayout Open(Source s,FieldChoice area,FieldLayout prior=null) {
        area.Validate();
        var a=s.Areas.SingleOrDefault(q=>q.Id==area.Area);
        Bin.Check(a!=null,"Missing "+area.Area+" in "+s.Game.Label);
        var scene=new Scene(s,a);
        Bin.Check(scene.Writable,area.Area+"   "+scene.Restriction);
        Bin.Check(CommonGeometry.Measure(scene)==area.Geometry,"Field geometry mismatch");
        var plan=new FieldLayout(scene);
        if(area.LevelRoom && (plan.Number==7 || area.Terraced)) {
            plan.ShapeKey=area.ShapeKey();
            plan.Level=new LevelDesign(plan,area.Terraced,area.Clearance,area.PoolFit,area.MeadowFit,area.Refined,area.Trail,area.AlignBanks,area.BridgeAndShade,area.RaisedBridge,area.RestoreWestBank,area.OpenFord);
            plan.Gathering=new FieldGathering(plan);
            plan.ConfigureLight(area);
            return plan;
        }
        if(area.LevelRoom)plan.ShapeKey=area.ShapeKey();else plan.ApplyMarks(area);
        if(prior!=null && prior.ShapeKey==plan.ShapeKey) {
            Bin.Check(prior.Layers.Count==plan.Layers.Count && prior.Nodes.Count==plan.Nodes.Count,"Different field topology");
            for(int i=0;i<prior.Layers.Count;i++) {
                var src=prior.Layers[i];var dst=plan.Layers[i];
                Bin.Check(src.Name==dst.Name && src.Original.SequenceEqual(dst.Original) &&
                    src.Faces.SequenceEqual(dst.Faces) && src.Ids.SequenceEqual(dst.Ids),"Native geometry mismatch on "+src.Name);
                if(src.Mesh is Collision) {
                    var x=(Collision)src.Mesh;var y=(Collision)dst.Mesh;
                    for(int j=0;j<x.Faces.Length;j++)
                        Bin.Check(x.Bytes[Attribute(x,j)]==y.Bytes[Attribute(y,j)] &&
                            x.Bytes[Attribute(x,j)+9]==y.Bytes[Attribute(y,j)+9],"Different surface classification");
                }
            }
            for(int i=0;i<plan.Nodes.Count;i++){
                var u=plan.Nodes[i];var v=prior.Nodes[i];
                Bin.Check(u.Locked==v.Locked && u.Lower==v.Lower && u.Upper==v.Upper,"Different field constraints");
            }
            plan.Solution=(double[])prior.Solution.Clone();plan.Iterations=prior.Iterations;plan.Residual=prior.Residual;
        } else {
            var solver=new LayoutSolver(plan);
            solver.Solve(42001);
            plan.Iterations=solver.Passes;plan.Residual=solver.Residual;
            Bin.Check(plan.Residual<.001,"Unresolved field constraints on "+area.Area+". Adjust the last mark.");
        }
        if(area.LevelRoom){
            plan.Position(1);
            plan.Level=new LevelDesign(plan);
            plan.Gathering=new FieldGathering(plan);
        }else plan.Set(area);
        return plan;
    }
}
}
