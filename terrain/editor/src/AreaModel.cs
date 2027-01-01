using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal static bool Receives(string texture) {
        if(String.IsNullOrEmpty(texture))return false;
        string stem=Path.GetFileName(texture).ToLowerInvariant();
        if(stem.Contains("_enkei") || stem.Contains("magma") || stem.Contains("_sky") ||
            stem.Contains("water") || stem.Contains("_wat") || stem.Contains("blood"))return false;
        return stem.Contains("_bm");
    }
    bool FixedVisual(V p,string texture){
        if(Dunes)return DuneVisualFixed(p,texture);
        if(Number==2)return p.X<260 || p.X>3340 || p.Z< -1240 || p.Z>1960 || p.Y>350 || p.Y< -690;
        if(Number==4 && p.Y>=765)return true;
        if(Number==6 && p.Y>=3200)return true;
        if(Number==9 && p.Y>=1670)return true;
        if(Number==9 && Stage==15 && texture.Contains("_wat21"))return true;
        return texture.Contains("_enkei") || ((texture.Contains("_sky") || texture.Contains("_sora")) &&
                (Math.Abs(p.X)>12000 || Math.Abs(p.Z)>12000 || p.Y>11000));
    }
    float Grade(V p,AreaSurface.Sample r,bool receive){
        if(Dunes)return DuneGrade(p,r,receive);
        float dy=p.Y-r.Y;
        float strength=Influence(p,r);
        if(strength<=0)return p.Y;
        float result=p.Y+Drift(p,r);
        if(!receive || r.Outside>360 || Math.Abs(dy)>420)return result;
        float y;
        if(tied.TryGetValue(p,out y))return y;
        // At a retired step, project both sides onto the common height.
        // A tiny residual preserves orientation on vertical UV seams.
        float reach=retired.Count==0?1000:retired.Min(a=>p.DistanceXZ(a));
        float lim=reach<480?340:115;
        if(Number==4 && p.Y>455)return result;
        if(Number==6 && dy>420)return result;
        if(Code==1509 && Ground.Material(r.Face)==27)return p.Y;
        if(Code==209 && Ground.Material(r.Face)==6)return p.Y;
        float mix=Fade((lim-Math.Abs(dy))/65)*Fade((270-r.Outside)/193);
        if(mix<=0)return result;
        float raw=Datum+(p.Y-Reference.Y)*.003f;
        if(Number==1 || Number==3 || Number==7 || Number==8 || Number==9)
            raw+=r.Target-Datum;
        if(reach>480 && Math.Abs(dy)>8 && Number!=5){
            float allowance=Math.Min(1,(Math.Abs(dy)-8)/78);
            raw+=Math.Sign(dy)*Math.Min(8,Math.Abs(dy)*.2f)*allowance;
        }
        return result+(raw-result)*mix;
    }
    internal void ShapeModel(){
        if(Stage==4)return;
        if(Stage==5){ShapeMount();return;}
        if(Number==10 || Code==1506){
            // The horizontal valley edit has no vertical brush pass. Give
            // the lighting model real floor contacts in original space.
            // A missing binding must never default to triangle zero.
            World.VisualLinks=Enumerable.Repeat(new Binding{Face=-1},Model.Points.Length).ToArray();
            if(Number==10)for(int j=0;j<Model.Groups.Length;j++){
                if(!AreaAmbient.Solid(Model,j))continue;
                var g=Model.Groups[j];
                for(int i=g.Start;i<g.Start+g.Count;i++){
                    int at=Model.Offset[i]+24;
                    if((Model.Bytes[at]|Model.Bytes[at+1]|Model.Bytes[at+2])==0)continue;
                    V p=Model.Original[i];
                    var r=Floor.At(p);
                    if(r.Outside<.1f && Math.Abs(p.Y-r.Y)<85)
                        World.VisualLinks[i]=new Binding{Face=r.Face,Weight=r.Weight};
                }
            }
            World.BrushSurface=new BrushSurface(Ground);
            Model.Lighting=new TerrainLighting(World,LightOptions.Default,areaSet:true,referenceFloor:Floor);
            return;
        }
        var m=Model;
        var targets=new Dictionary<V,float>();
        var seats=new HashSet<V>();
        var fixedY=new HashSet<V>();
        World.VisualLinks=new Binding[m.Points.Length];
        World.BrushSurface=new BrushSurface(Ground);
        // Match shared positions across UV seams and material boundaries.
        // Exact scene/ground ties take priority over inferred contacts.
        for(int j=0;j<m.Groups.Length;j++){
            var group=m.Groups[j];
            string texture=(group.TextureName??"").ToLowerInvariant();
            bool receive=Receives(texture) || (Number==8 && texture.Contains("magma"));
            for(int i=group.Start;i<group.Start+group.Count;i++){
                V p=m.Original[i];
                World.VisualLinks[i].Face=-1;
                if((Number==6 && (j<=19 || j==25 || j==31 || j==32 || j==33)) || FixedVisual(p,texture)){fixedY.Add(p);continue;}
                var r=Floor.At(p);
                if(receive && r.Outside<.1f && Math.Abs(p.Y-r.Y)<85)
                    World.VisualLinks[i]=new Binding{Face=r.Face,Weight=r.Weight};
                if(Dunes && Number==4 && p.X<530 && p.X> -900 && p.Z< -460 && p.Z> -4700 &&
                    p.Y>60 && p.Y<660 && retired.Min(a=>a.DistanceXZ(p))<450){
                    seats.Add(p);targets[p]=Datum+.005f*(p.Y-Reference.Y);
                    continue;
                }
                if(Code==209 && p.Z< -3050 && p.X< -1550 && p.Y>135 && p.Y<195 && retired.Min(a=>a.DistanceXZ(p))<42){
                    seats.Add(p);targets[p]=-18.6f+.006f*(p.Y+18.6f);
                    continue;
                }
                if(ApronLayer(j,p,r)){
                    seats.Add(p);targets[p]=Datum+.006f*(p.Y-Reference.Y);
                    continue;
                }
                if(Code==1502){
                    if(j==32 && p.Y>=-255 && p.X+.59f*p.Z<3090)targets[p]=-120+.003f*(p.Y+120);
                    else if(!targets.ContainsKey(p))targets[p]=StoneY(p);
                    continue;
                }
                if(Dunes && Number==4 && receive && retired.Any(x=>x.DistanceXZ(p)<9 && p.Y>=x.Y && p.Y-x.Y<75)){
                    targets[p]=Datum+.003f*(p.Y-Reference.Y);
                    seats.Add(p);
                    continue;
                }
                float value;
                if(rimTargets.TryGetValue(p,out value)){targets[p]=value;continue;}
                if(tied.TryGetValue(p,out value)){
                    if((Number==1 && !protectedFloor.Contains(p)) || Code==206 || Code==208 || Dunes && (Number==2 || Number==4 || Number==7))targets[p]=value+.003f*(p.Y-Reference.Y);
                    else {seats.Add(p);targets[p]=value;}
                }else if(!targets.ContainsKey(p) || receive)targets[p]=Grade(p,r,receive);
            }
        }
        for(int i=0;i<m.Points.Length;i++){
            float y;
            if(targets.TryGetValue(m.Original[i],out y))m.Points[i].Y=y;
        }
        if(Dunes && Number==3)PalmTrees(m,seats);
        LevelDesign.KeepFacing(m,fixedY,margin:.002,fitted:seats);
        if(Code!=1502)FitContacts(m,Floor,fixedY,seats,Code);
        m.Lighting=new TerrainLighting(World,LightOptions.Default,areaSet:true);
    }
    internal int Brightened;
    void LiftDarkRock(byte[] d,int lift){
        Brightened=0;
        if(lift==0 || Code!=1508)return;
        Bin.Check(lift>0 && lift<=24,"Invalid cavern lift");
        var m=Model;
        for(int j=0;j<m.Groups.Length;j++){
            var group=m.Groups[j];
            string t=(group.TextureName??"").ToLowerInvariant();
            if((!t.Contains("_wall") && !t.Contains("_yuka")) || !TerrainLighting.Supported(m,j))continue;
            for(int i=group.Start;i<group.Start+group.Count;i++){
                int at=m.Offset[i]+24;
                int peak=Math.Max(d[at],Math.Max(d[at+1],d[at+2]));
                int delta=(int)Math.Round(lift*Fade((127-peak)/66f));
                if(delta<=0 || peak==0)continue;
                for(int k=0;k<3;k++)d[at+k]=(byte)Math.Min(127,d[at+k]+delta);
                Brightened++;
            }
        }
    }
    // Count original vertices once after all colour passes, including
    // cancellation between passes. New lip vertices have no source colour.
    internal int Painted;
    int PaintCount(Model m,byte[] data){
        int count=0;
        for(int j=0;j<m.Groups.Length;j++)if(TerrainLighting.Supported(m,j)){
            if(Code==503 && MountCurtain.Replaced(j))continue;
            var g=m.Groups[j];
            for(int i=g.Start;i<g.Start+g.Count;i++){
                int at=m.Offset[i]+24;
                if(data[at]!=m.Bytes[at] || data[at+1]!=m.Bytes[at+1] || data[at+2]!=m.Bytes[at+2])count++;
            }
        }
        return count;
    }
    internal byte[] Control;
    internal Model[] ControlPieces;
    internal AreaAmbient Ambient;
    internal void BakeVisual(LightOptions light,int lift,int detail,bool compare){
        FitScenery();
        var m=Model;
        var data=FieldStreams.EncodeModel(m,levelRoom:true,areaSet:true);
        if(compare){
            Control=(byte[])data.Clone();
            ControlPieces=Scenery.ToArray();
        }
        m.Lighting.Options=light;
        m.Lighting.Write(data);
        LiftDarkRock(data,lift);
        Ambient=new AreaAmbient(this,data,light,detail);
        BlendBanks(data,light,detail);
        AlignFloorNormals(data,light);
        if(Code==1502){
            if(compare)PaintStone(Control);
            PaintStone(data);
        }
        Painted=PaintCount(m,data);
        if(Jump!=null){
            V tint=Stage==4?new V(84,99,113):Number==6?new V(87,87,85):
                Stage==2?new V(63,67,68):new V(72,65,56);
            if(compare)Control=Jump.PaintLocal(new Model(Control,m.Member),tint);
            data=Jump.PaintLocal(new Model(data,m.Member),Ambient.StepTint(Jump.High,tint));
        }
        if(Code==503){
            new MountCurtain(this,data).Write();
            if(compare)new MountCurtain(this,Control).Write();
        }
        var check=new Model(data,m.Member);
        Bin.Check(check.Groups.Length==m.Groups.Length && check.Points.Length>=m.Points.Length,"Lost model data");
        Visual=data;
    }
}
}
