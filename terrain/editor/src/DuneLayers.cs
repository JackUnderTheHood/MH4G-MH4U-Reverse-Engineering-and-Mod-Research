using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // The two dune crests use a separate contact strip, outside the ordinary
    // ledge family. Retire it after fitting to preserve every vertex and
    // retained plane from the previous export, even in the exterior blend.
    Collision RetireDuneCrests(Collision wall){
        Bin.Check((Code==1702 || Code==1802) && wall.Member.Leaf==Name+"d-a-w00" &&
            wall.Parts==1 && wall.Faces.Length==523 && wall.Links==453,
            "Unexpected fitted Dunes wall");
        var strips=new HashSet<int>();
        int north=0,south=0;
        for(int i=0;i<wall.Faces.Length;i++){
            if(wall.Kind(i)!=253)continue;
            Bin.Check(wall.Role(wall.Faces[i])==0 && FieldLayout.Slot(wall,i)==2,
                "Unexpected dune crest property");
            var t=wall.Faces[i];
            if(Enumerable.Range(0,3).All(j=>wall.Original[t[j]].Z<1500))north++;
            else if(Enumerable.Range(0,3).All(j=>wall.Original[t[j]].Z>1600))south++;
            strips.Add(i);
        }
        Bin.Check(north==120 && south==168 && strips.Count==288,"Unmatched dune crest strips");
        var result=wall.WithoutWalls(strips);
        Bin.Check(result.Faces.Length==235 && result.Links==197,"Incomplete dune crest removal");
        RetiredWalls+=strips.Count;
        return result;
    }
    Collision DuneWalls(Collision c){
        var discard=new HashSet<int>();
        foreach(var band in WallBands(c)){
            var points=band.SelectMany(i=>new[]{c.Faces[i].A,c.Faces[i].B,c.Faces[i].C})
                .Select(i=>c.Original[i]).ToArray();
            if(Number==2 || (Number==4 && points.Max(p=>p.X)<860) ||
                (Number==7 && points.All(p=>p.Z>1200 && p.Z<3680 && Math.Abs(p.X)<2020)))
                discard.UnionWith(band);
        }
        if(Number==4)NorthWall(c,discard);
        int expected=Number==2?34:Number==4?(c.Member.Leaf.EndsWith("-shell")?141:218):Number==7?104:0;
        Bin.Check(discard.Count==expected,"Unexpected step count at "+c.Member.Leaf+" "+discard.Count);
        RetiredWalls+=discard.Count;
        return c.WithoutWalls(discard);
    }
    float DuneShift(V p,AreaSurface.Sample r,bool wall){
        if(Number==7 && Cover!=null){
            var s=Cover.At(p);
            if(s.Outside>3 || p.Y>530 || p.Y< -860)return 0;
            if(r.Outside>0 && p.Y<r.Y)return s.Y-p.Y;
            return r.Delta;
        }
        float a=Fade((Math.Max(Math.Abs(p.Y-r.Y),r.Outside)-180)/940);
        float delta=r.Delta;
        if(!wall && a>0)delta+=a*(Floor.MeanShift(p,520)-delta);
        return delta*Influence(p,r);
    }
    float SandSupport(Collision c,int i,V p,AreaSurface.Sample r,bool shell){
        float dy=p.Y-r.Y;
        if(Number==7){
            var s=Cover.At(p);
            if(s.Outside<2 && p.Y> -790 && p.Y<350)return TrackedY(p,s.Y);
            return p.Y;
        }
        if(!shell && Code==1803 && FieldLayout.Slot(c,i)==0)return r.Target+Math.Max(0,dy);
        if(!shell && Number==2 && FieldLayout.Slot(c,i)==13)return p.Y+Floor.MeanShift(p,760);
        if(c.Kind(i)==0 && Zone(c,i)==0 && Math.Abs(dy)>920)return p.Y;
        if(c.Kind(i)==123 || c.Kind(i)==126){
            if(Number==2){
                float height;
                return !shell && sandUnderlay.TryGetValue(p,out height)?height:r.Target;
            }
            // Keep draped helpers along a surviving ledge on their side.
            if(Number==4){
                if(c.Kind(i)==126)return p.X<800?Datum:p.Y+ShelfShift(p);
                if(Zone(c,i)<=2 || p.X<860)return Datum;
                return p.Y+ShelfShift(p);
            }
            if(r.Outside<5 && Math.Abs(dy)<45)return r.Target+dy;
            return WallHeight(p,true);
        }
        if(shell && r.Outside<180 && Math.Abs(dy)<290){
            if(Number==2)return r.Target+Math.Min(0,Math.Max(-50,dy));
            if(Math.Abs(dy)<135)return r.Target+dy;
        }
        return p.Y+DuneShift(p,r,false);
    }
}
}
