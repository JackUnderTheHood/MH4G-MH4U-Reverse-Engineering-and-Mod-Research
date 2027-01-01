using System;
using System.Collections.Generic;

namespace Terrain {
sealed partial class AreaFit {
    internal int PairedPaint,Frosted,Projected;
    // The upper and lower fans overlap in plan. Their former elevations
    // gave the same strata two different phases. Extend the basis fitted
    // to the flatter moss apron across the join, fading at its boundary.
    void AlignApron(byte[] data,LightOptions light){
        var m=Model;
        var ids=Stage==2?new[]{2,3,62,66,68}:new[]{0,2,3,5,16};
        foreach(int k in ids){
            var g=m.Groups[k];var name=g.TextureName;
            Bin.Check(TerrainLighting.Supported(m,k) && (name.Contains("_rock04") ||
                name.Contains("_rock10") || name.Contains("_moss00")),"Unexpected apron material");
            for(int i=g.Start;i<g.Start+g.Count;i++){
                var p=m.Points[i];
                if(!Apron(p) || Math.Abs(p.Y-Datum)>=6)continue;
                float margin=Math.Min(Math.Min(p.X,3030-p.X),Math.Min(p.Z+1400,1420-p.Z));
                float w=Fade(margin/360)*Math.Min(1,light.Strength/80f);
                float u=.0016f*p.X-.000975f*p.Z-5.08f;
                float v=-.0009f*p.X-.0017f*p.Z+3.553f;
                Bin.Check(Math.Abs(m.UV[i].X-u)<.55f && Math.Abs(m.UV[i].Y-v)<.55f,"Unrelated UV island");
                int at=m.Offset[i];
                Bin.Set(data,at+16,m.UV[i].X*(1-w)+u*w);
                Bin.Set(data,at+20,m.UV[i].Y*(1-w)+v*w);
                Projected++;
            }
        }
    }
    // The opaque ice-wall strip has no snow underneath. A colour lift
    // alone still leaves the original blue wall across the white floor.
    // Stay in the lighter frost band on the same material. The two outer
    // ridges use separate connected components of the same MOD part.
    void MatchIceStrip(byte[] data,LightOptions light,int detail){
        var m=Model;
        var g=m.Groups[1];
        Bin.Check(g.Stride==28 && g.TextureName.Contains("_kabe08") && g.Name=="XfB_W_0__m00_82",
            "Unexpected Seaway inner ice material");
        float mix=Math.Min(1,light.Strength/80f);
        for(int i=g.Start;i<g.Start+g.Count;i++){
            var p=m.Points[i];
            if(p.Z<250 || p.Z>3400)continue;
            int at=m.Offset[i];
            float v=m.UV[i].Y;
            Bin.Check(v>.41f && v<.96f && Math.Abs(p.Y-Datum)<6,"Unexpected raised ice strip");
            Bin.Set(data,at+20,v+mix*(.017f-.905f*v));
            float variation=detail*.05f*(float)Math.Sin(.0041*p.X-.0025*p.Z);
            float target=122+variation+light.Exposure*.8f;
            for(int k=0;k<3;k++){
                int old=data[at+24+k];
                float cap=target-(k==0?0:k==1?4:11);
                data[at+24+k]=(byte)Math.Round(Math.Min(127,old+(cap-old)*mix));
            }
            Frosted++;
        }
        Bin.Check(Frosted==112,"Seaway ice strip coverage");
    }
    // A retired lip can leave a strip of cliff texture on the level bed.
    // These reviewed XfBA passes coincide with another rock or ice surface.
    // Only change the blend at vertices that still have that partner in
    // the encoded mesh. Preserve isolated walls, original UVs and normals.
    void BlendBanks(byte[] data,LightOptions options,int detail){
        if(!options.Enabled || options.Strength==0)return;
        if(Code!=201 && Code!=1501 && Code!=403 && Code!=409)return;
        bool apron=Number==1;
        bool snow=Code==403;
        if(snow)MatchIceStrip(data,options,detail);
        if(apron)AlignApron(data,options);
        int[] overlays=apron?new[]{Stage==2?62:3}:snow?new[]{0}:new[]{46,47,48,49};
        int[] rock=apron?new[]{Stage==2?3:0,2}:snow?new[]{9,10}:new[]{2,3};
        string under=apron?"_rock04":snow?"_kabe10":"_kabe04";
        string over=apron?"_rock10":snow?"_kabe08":"_rock01";
        var m=Model;
        var joins=new Dictionary<V,List<int>>();
        var tinted=new HashSet<int>();
        foreach(int k in rock){
            var g=m.Groups[k];
            Bin.Check(TerrainLighting.Supported(m,k) && g.TextureName.Contains(under) &&
                !g.Name.StartsWith("XfBA",StringComparison.Ordinal),"Unexpected lower material at "+Name);
            for(int i=g.Start;i<g.Start+g.Count;i++){
                var point=m.Points[i];List<int> links;
                if(Math.Abs(point.Y-Datum)>6 || (apron && !Apron(point)))continue;
                if(!joins.TryGetValue(point,out links))joins.Add(point,links=new List<int>());
                links.Add(i);
            }
        }
        foreach(int k in overlays){
            var g=m.Groups[k];
            Bin.Check(TerrainLighting.Supported(m,k) && g.TextureName.Contains(over) &&
                g.Name.StartsWith("XfBA",StringComparison.Ordinal),"Unexpected upper material at "+Name);
            for(int i=g.Start;i<g.Start+g.Count;i++){
                var p=m.Points[i];List<int> links;
                if(!joins.TryGetValue(p,out links) || Final.At(p).Outside>90)continue;
                int at=m.Offset[i]+27,alpha=data[at];
                float amount=options.Strength*.01f;
                if(apron){
                    // Preserve a trace of the light strata. Lower the
                    // abrupt white highlight in the underlying pass too.
                    amount=Math.Min(1,1.14f*amount);
                    foreach(int j in links)if(tinted.Add(j)){
                        int o=m.Offset[j]+24;
                        float grey=(data[o]+2*data[o+1]+data[o+2])*.25f;
                        if(grey<95)continue;
                        float limit=84+options.Exposure*.8f+detail*.065f*(float)Math.Sin(p.X*.003+p.Z*.005);
                        int delta=(int)Math.Round(Math.Max(0,grey-limit)*amount);
                        for(int t=0;t<3;t++)data[o+t]=(byte)Math.Max(0,data[o+t]-delta);
                    }
                }
                // On Seaway 09 the diffuse pass carries the level rock.
                // Bring some of it back over the old dark creases.
                float target=apron?alpha*.08f:snow?alpha*.35f:Math.Max(alpha,114);
                int edited=(int)Math.Round(alpha+(target-alpha)*amount);
                if(edited==alpha)continue;
                data[at]=(byte)edited;
                PairedPaint++;
            }
        }
    }
}
}
