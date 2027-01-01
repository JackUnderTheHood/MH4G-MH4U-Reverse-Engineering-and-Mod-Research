using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed class FieldPreview {
    public readonly FieldLayout Layout;
    public readonly FieldScenery Local;
    FieldScenery lower;
    public bool ShowLower;
    public bool EastUp=true,WestUp=true;
    // Only the edited view applies the panel mask. Each collision layer
    // uses role zero for fixed ground and alternating intact/exposed roles.
    public bool HiddenPanel(Mesh mesh,int face){
        if(Layout.Level==null || !Layout.Level.LevelRoad)return false;
        var layer=mesh as Collision;
        if(layer==null || !Layout.Level.Physical.ContainsValue(layer))return false;
        int role=Bin.I(layer.Bytes,140+72*layer.Faces[face].Part);
        if(Layout.Level.OpenFord)return role!=0;
        return role==1?!EastUp:role==2?EastUp:role==3?!WestUp:role==4 && WestUp;
    }
    public bool VisiblePiece(Model m,bool before){
        if(before || Layout.Level==null || !Layout.Level.LevelRoad)return true;
        if(Layout.Level.OpenFord)return m.Member.Leaf!="k00m00" && m.Member.Leaf!="k01m00";
        return m.Member.Leaf=="k00m00"?EastUp:m.Member.Leaf!="k01m00" || WestUp;
    }
    public FieldScenery ReferencePiece(bool before){
        if(!before || !ShowLower || Layout.Number!=7)return Local;
        if(lower==null)lower=new FieldScenery(Layout,-1000);
        return lower;
    }
    public readonly List<Model> Props;
    public Model Bank;
    readonly Dictionary<Model,Model> dressed=new Dictionary<Model,Model>();
    public Model Prop(Model m,bool before){
        Model visible;
        return !before && dressed.TryGetValue(m,out visible)?visible:m;
    }
    public bool Flat { get{return Layout.Level!=null && Layout.Level.Single;} }
    public bool NewFloor { get{return Flat || (Layout.Level!=null && Layout.Level.Refined && (Layout.Number==8 || Layout.Number==4));} }
    public Mesh CollisionLayer(string name,bool before) {
        if(!before && Layout.Level!=null)return Layout.Level.Physical[name];
        return name=="g00"?Layout.World.Ground:Layout.World.Layers[name];
    }
    public bool ShowLocal=true,ShowProps=true,TerrainOnly=true,RampLayer;
    public bool[] Keep;
    public readonly Model Meadow;
    readonly Model stagedSurface;
    readonly bool[] surfaceKeep;
    public Model Surface(bool before){return !before && stagedSurface!=null?stagedSurface:Layout.World.Surface;}
    public FieldPreview(FieldLayout plan) {
        Layout=plan;Local=new FieldScenery(plan);
        if(plan.Number==9 && plan.Level!=null){
            var pillar=Local.Pieces[0];
            var target=plan.Level.Models[pillar.Member.Id];
            var placed=Extended(pillar,target,false);
            placed.Points=(V[])pillar.Points.Clone();
            dressed.Add(pillar,placed);
        }
        if(Flat)Bank=plan.Level.DrawFloor;
        var m=plan.World.Surface;
        var parts=m.Groups.Select(part=>{
            if(plan.Number==7)return true;
            if(plan.Number==9 && plan.Level!=null){
                int group=Array.IndexOf(m.Groups,part);
                return LevelDesign.BedMaterial(group) || group==14 || group==25 || group==42 || group==43;
            }
            // Keep the southern root and the entrance tree behind the basin.
            if(plan.Number==4 && (part==m.Groups[12] || part==m.Groups[18]))return true;
            string name=(part.TextureName??"").ToLowerInvariant();
            return !name.Contains("_sky") && !name.Contains("_enkei") &&
                !name.Contains("_tree") && !name.Contains("_fog");
        }).ToArray();
        Keep=m.Faces.Select(t=>parts[t.Part]).ToArray();
        if(plan.Level!=null && plan.Level.MeadowFit){
            Meadow=MeadowApron.Preview(m,plan.Level.Models[m.Member.Id]);
            stagedSurface=Meadow;
        }else if(plan.Level!=null && plan.Level.Refined && (plan.Number==4 || plan.Number==9))
            stagedSurface=Extended(m,plan.Level.Models[m.Member.Id],true);
        if(stagedSurface!=null)surfaceKeep=stagedSurface.Faces.Select(t=>parts[t.Part]).ToArray();
        // Animated foliage is local to a moving placement. A sample at
        // the room origin would obscure the entrances with a false patch.
        bool omitFoliage=plan.Level!=null && plan.Level.Terraced && (plan.Number==6 || plan.Number==8);
        Props=plan.Models.Where(q=>q!=plan.Surface && !omitFoliage && !q.Name.Contains("_LODx_")).Select(q=>(Model)q.Mesh).ToList();
        if(plan.Number==9 && plan.Level!=null){
            // The three C models use world positions. Include the original
            // trunk even when inspecting a saved plan with a floating root.
            var arc=plan.World.Visual;
            foreach(var leaf in new[]{"m01a09d-c00","m01a09d-c01","m01a09d-c02"}){
                var e=arc.Find(Entry.MOD,leaf);var source=new Model(arc.Raw(e),e);
                source.Materials(arc);Props.Add(source);
                Model updated;
                if(plan.Level.Models.TryGetValue(e.Id,out updated))
                    dressed.Add(source,Extended(source,updated,false));
            }
        }
        if(plan.Level!=null && (Flat || plan.Number==9) && plan.Level.Refined)foreach(var source in Props){
            if(source.Member.Leaf!="m01a07d-nolight" && source.Member.Leaf!="m01a09d-nolight")continue;
            dressed.Add(source,Extended(source,plan.Level.Models[source.Member.Id],false));
        }
    }
    static Model Extended(Model source,Model staged,bool bed){
        var changed=new Model(staged.Bytes,source.Member);
        changed.Rules=source.Rules;
        var basis=new List<V>();
        for(int i=0;i<changed.Groups.Length;i++){
            var prior=source.Groups[i];var g=changed.Groups[i];
            g.Texture=prior.Texture;g.TextureName=prior.TextureName;
            basis.AddRange(source.Original.Skip(prior.Start).Take(prior.Count));
            for(int j=prior.Count;j<g.Count;j++){
                V p=changed.Points[g.Start+j],w;
                int face=bed?source.Support(p,4000,out w):-1;
                if(face>=0 && source.Faces[face].Project(source.Original,p,out w))
                    p.Y=source.Faces[face].Y(source.Original,w);
                basis.Add(p);
            }
        }
        changed.Original=basis.ToArray();
        return changed;
    }
    public bool IsRamp(Mesh mesh,int face) {
        return Layout.Level!=null && Layout.Level.IsRamp(face) && mesh==Layout.Level.Physical["g00"];
    }
    public bool Omit(Mesh mesh,int face) {
        if(HiddenPanel(mesh,face))return true;
        if(mesh==Layout.World.Ground || (Layout.Level!=null && mesh==Layout.Level.Physical["g00"])) {
            var c=(Collision)mesh;
            if(c.Bytes[FieldLayout.Attribute(c,face)+9]==32)return true;
            if(!RampLayer && IsRamp(mesh,face))return true;
            if(TerrainOnly && Layout.Number==9 && Layout.Level!=null)return !LevelDesign.BelowWeb(FieldLayout.Slot(c,face));
            // Separate overhead sheet at the eastern opening. Reveal it in scene mode.
            return TerrainOnly && Layout.Number==7 && FieldLayout.Slot(c,face)==17;
        }
        if(!TerrainOnly)return false;
        if(mesh==Layout.World.Surface)return !Keep[face];
        if(mesh==stagedSurface)return !surfaceKeep[face];
        if(Layout.Number!=7 || mesh==Bank || !(mesh is Model))return false;
        var model=(Model)mesh;
        if(!Props.Contains(model) && !dressed.ContainsValue(model))return false;
        var name=model.Groups[mesh.Faces[face].Part].TextureName??"";
        return name.Contains("_tree") || name.Contains("_enkei") || name.Contains("_black");
    }
    public Model Earthwork() {
        if(Bank!=null)return Bank;
        var source=Layout.World.Surface;
        var bank=Layout.Bank;
        var m=new Model(EarthworkModel.Append(source,bank),source.Member);
        int start=source.Groups[Causeway.Host].Start+source.Groups[Causeway.Host].Count;
        // Render exactly the inserted native surface, including generated UVs.
        m.Groups=source.Groups;m.Faces=bank.Faces;
        m.Original=bank.Points;m.Points=bank.Points;
        m.UV=m.UV.Skip(start).Take(bank.Points.Length).ToArray();
        m.Offset=m.Offset.Skip(start).Take(bank.Points.Length).ToArray();
        Bank=m;return Bank;
    }
    public static V FacePoint(Mesh mesh,int id,bool before=false) {
        var t=mesh.Faces[id];var p=before?mesh.Original:mesh.Points;
        return (p[t.A]+p[t.B]+p[t.C])*(1f/3);
    }
}
sealed partial class Renderer {
    public FieldPreview Field;
    readonly Dictionary<Model,SurfaceLayers> fieldLayers=new Dictionary<Model,SurfaceLayers>();
    FieldPreview lastField;
    void ChooseLayers(Model m) {
        if(Field!=lastField){fieldLayers.Clear();lastField=Field;}
        if(Field==null) {
            if(layers==null || layers.Model!=m)layers=new SurfaceLayers(m);
        }else if(!fieldLayers.TryGetValue(m,out layers)) {
            fieldLayers[m]=layers=new SurfaceLayers(m);
        }
    }
    void FieldModels() {
        if(Field.ShowProps && (!Field.TerrainOnly || Field.Layout.Number==7))foreach(var m in Field.Props)DrawMesh(Field.Prop(m,Before),true,Wire,0x576C70,0x202c32);
        if(Field.ShowLocal && !(Field.TerrainOnly && Field.Layout.Number==9))foreach(var m in Field.ReferencePiece(Before).Pieces)
            if(Field.VisiblePiece(m,Before))DrawMesh(Field.Prop(m,Before),true,Wire,0x9B9470,0x202c32);
        if(!Before && (Field.Layout.Route || Field.Flat))DrawMesh(Field.Earthwork(),true,Wire,0x788c70,0x183932);
    }
    void FieldAngles(Mesh g) {
        var p=Before?g.Original:g.Points;
        BeginBatches();
        for(int i=0;i<g.Faces.Length;i++) {
            var t=g.Faces[i];
            var gr=Gradient.Of(t,p);if(gr.Area==0)continue;
            int color=GradeColor(FloorMetrics.Angle(gr));
            if(Field.Omit(g,i))continue;
            Submit(p,t,Cam.Project(p[t.A]),Cam.Project(p[t.B]),Cam.Project(p[t.C]),null,null,color,1,0);
        }
        DrawBatches();
        if(Wire || ShowGround)DrawMesh(g,false,true,0,ShowGround?0xD1FFE2:0x142E40);
    }
    void FieldGround(Scene w,bool model) {
        var g=Field.CollisionLayer("g00",Before);
        var piece=Field.ShowLocal && (Before || !Field.Flat || !Field.TerrainOnly)?Field.ReferencePiece(Before).Ground:null;
        var bank=!Before && Field.Layout.Route?Field.Earthwork():null;
        if(Grades){
            FieldAngles(g);
            if(piece!=null)FieldAngles(piece);
            if(bank!=null)FieldAngles(bank);
        }else if(!model || ShowGround) {
            int line=model?0x8AFFD1:0x97D7DD;
            DrawMesh(g,!model,true,0x45676b,line);
            if(piece!=null)DrawMesh(piece,!model,true,0x619788,0xEFE589);
            if(bank!=null)DrawMesh(bank,!model,true,0x618D80,line);
        }
        if(Field.ShowLocal && Field.ReferencePiece(Before).Wall!=null && Extra.Contains("w00"))
            DrawMesh(Field.ReferencePiece(Before).Wall,false,true,0,0xFFD05B);
        if(bank!=null && (Extra.Contains("cam") || Extra.Contains("g00-shell")))
            DrawMesh(bank,false,true,0,Extra.Contains("cam")?0xFF72A4:0xA4ACFF);
    }
}
}
