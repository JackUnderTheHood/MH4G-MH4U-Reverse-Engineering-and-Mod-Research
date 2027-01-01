using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class FieldSheets {
    // Use the desktop renderer and the same meshes that ReadPlate compared
    // with the archive. A filled depth buffer does not verify texture alpha,
    // one-sided materials, native culling or the live state of the pillar.
    static void VineViews(FieldLayout plan,string folder){
        var field=new FieldPreview(plan){TerrainOnly=false,ShowProps=true,ShowLocal=true};
        const int width=299,height=132;
        var records=new List<object>();
        int holes=0,blank=0;
        Action<V,float,float> view=(eye,yaw,pitch)=>{
            var cam=new Camera{Yaw=yaw,Pitch=pitch,Distance=1100,Pivot=eye};
            cam.Set(width,height);cam.Pivot=eye+cam.Forward*1100;
            var renderer=new Renderer{Field=field,Cam=cam,Visual=true,ShowGround=false,HideSelection=true};
            renderer.Render(plan.World,width,height);
            int total=0,lower=0;
            for(int k=0;k<width*height;k++)if(!(renderer.Depth[k]>0)){
                total++;
                if(k/width>height*.23)lower++;
            }
            blank+=total;holes+=lower;
            records.Add(new {eye=new[]{eye.X,eye.Y,eye.Z},yaw,pitch,empty=total,lowerEmpty=lower});
        };
        var sites=new int[,]{
            {-1260,1712},{-880,5},{-1840,350},{-2000,-880},{-1830,-1890},
            {-1750,-3155},{-1470,-4253},{-240,-3560},{510,-3630},{1240,-3260},
            {2300,-2210},{3347,-1540},{3347,-2658},{2900,-2870},{433,-2440},
            {-1130,-2331},{-426,-1600},{872,1100},{-880,2060},{0,2350},
            {-220,708},{75,-220},{1606,-1392},{-182,-2722},{902,-2638}
        };
        var floor=plan.Level.Physical["g00"];
        for(int i=0;i<sites.GetLength(0);i++){
            V eye=new V(sites[i,0],-1000,sites[i,1]);
            for(int j=0;j<floor.Faces.Length;j++){
                V w;var t=floor.Faces[j];
                if(LevelDesign.BelowWeb(FieldLayout.Slot(floor,j)) && t.Project(floor.Points,eye,out w))
                    eye.Y=Math.Max(eye.Y,t.Y(floor.Points,w));
            }
            Bin.Check(eye.Y> -990 && eye.Y<0,"Missing lower view position");
            eye.Y+=252;
            for(int j=0;j<8;j++)view(eye,(float)(Math.PI*j/4),.06f);
        }
        // Additional oblique views at the eastern wall and central roots.
        foreach(float yaw in new[]{.34f,.40f,.46f})
            foreach(float pitch in new[]{.03f,.16f})view(new V(2305,-70,-1390),yaw,pitch);
        foreach(float pitch in new[]{-.20f,-.10f,.02f})view(new V(-400,-32,-920),.17f,pitch);
        string path=Path.Combine(folder,"sightlines.json");
        File.WriteAllText(path,Bin.Json(new {
            evidence="Editor depth only. No game rendering, alpha test or dynamic state.",
            editorSha256=Bin.Hash(File.ReadAllBytes(typeof(FieldLayout).Assembly.Location)),
            width,height,eyes=sites.GetLength(0),views=records.Count,totalEmpty=blank,lowerEmpty=holes,records}));
        Bin.Check(records.Count==209 && blank==0,"Background in a lower-room view");
        Console.WriteLine("Area 09 depth    "+records.Count+" views    "+blank+" blank pixels    "+holes+" below upper margin");
    }
}
}
