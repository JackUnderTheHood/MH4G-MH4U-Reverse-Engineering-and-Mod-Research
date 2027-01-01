using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal const float MountRise=1400;
    AreaSurface mountLow;
    int mountTrim;
    readonly Dictionary<V,float> mountGround=new Dictionary<V,float>();
    readonly List<int[]> mountRim=new List<int[]>();

    // Both maps keep the exits at their original XZ. In 03 a translation
    // plateau spans both retained vine walls. The shoulders taper outside
    // that footprint. In 05 the stepped strip contracts toward the rear.
    static float Span(float x,float a,float b){return Math.Min(1,Math.Max(0,(x-a)/(b-a)));}
    internal float MountDepth(V p){
        if(Number==3){
            if(p.Y>=7000 && p.X>3500 && p.Z< -4700)return p.Z;
            if(WestPass(p))return p.Z;
            float w=Span(p.Z,-4800,-3550)*Span(p.Z,950,-1760)*Span(p.X,-1450,0)*Span(p.X,5500,3970);
            // Leave the feet and the overhead route toward 04 in the
            // frame of the original vine and its independent upper gate.
            w*=1-Span(p.X,-930,-1140)*Span(p.Z,-380,0);
            // The two coarser shell sheets take a chord across one
            // extra primary knot. Make the intermediate column lie on
            // that same chord. Move both ends by the same small amount
            // to preserve the projected areas on either side.
            V a=new V(1700.90137f,0,-3348.44092f),b=new V(2120.56445f,0,-3187.18237f);
            if(p.DistanceXZ(new V(1965.71521f,0,-3254.19580f))<.01f)
                return a.Z+(b.Z-a.Z)*((p.X-a.X)/(b.X-a.X))+719.886f;
            if(p.DistanceXZ(a)<.01f || p.DistanceXZ(b)<.01f)return p.Z+719.886f;
            return p.Z+721.5f*w;
        }
        float k=Span(p.Z,-3400,-250)*Span(p.Z,1950,-250)*Span(p.X,4400,2700);
        return p.Z-1580*k;
    }
    internal static int MountRemoved(string leaf){
        if(leaf=="m05a03d-a-w00")return 343;
        if(leaf=="m05a03d-a-w00-shell")return 89;
        if(leaf=="m05a03d-a-g00")return 39;
        return 0;
    }
    bool MountRetire(Collision c,int i){
        int slot=FieldLayout.Slot(c,i);
        Tri t=c.Faces[i];
        V p=(c.Original[t.A]+c.Original[t.B]+c.Original[t.C])*(1f/3);
        if(c==Ground)return slot==2 && p.Z> -2220 && p.X<3000;
        if(c.Member.Leaf.EndsWith("-shell")){
            if(slot<=1)return p.Y<4500;
            return (slot==3 || slot==4) && p.Z> -2200 && p.X<3000;
        }
        // Interior return cheeks divide adjacent vines. Remove only
        // their complete pairs and aprons. Keep both perimeter returns,
        // the horizontal canopy, and the separate climb at the 04 pass.
        if(slot==1 && ((i>=9 && i<=12) || (i>=15 && i<=16) || (i>=29 && i<=30) || (i>=47 && i<=54)))return true;
        if(slot==29 && ((i>=695 && i<=696) || (i>=704 && i<=705) || (i>=775 && i<=776) ||
            (i>=779 && i<=780) || i==817))return true;
        switch(slot){
            case 16:case 17:case 18:case 20:case 21:case 22:
            case 26:case 27:case 28:case 10:return true;
            case 1:return p.X> -875 && p.X<2900 && p.Z> -2200;
            case 2:case 3:return p.Y<4500;
            case 11:
                // Interior 0x7E guard links only. The same slot wraps the
                // perimeter, the crawl route and the isolated upper mine.
                return (i>=253 && i<=254) || (i>=257 && i<=258) || (i>=261 && i<=262) ||
                    (i>=278 && i<=279) || (i>=282 && i<=283) || (i>=290 && i<=291) ||
                    (i>=302 && i<=305) || (i>=307 && i<=308) || (i>=319 && i<=320) || (i>=365 && i<=366);
            case 29:
                // Preserve the outside return and apron.
                return p.X> -875 && t.High(c.Original).Y<4400 && p.Z> -2250 &&
                    !(i>=775 && i<=780) && i!=817 && i!=818;
            default:return false;
        }
    }
    // Use the game's own wall and crest records. The two wall
    // sections keep their distinct sector bytes. The shared shell uses
    // the coarser native pair. Never promote the overhead mine edge.
    static Collision VineBand(Collision c,bool shell){
        byte[] d=c.Bytes;
        var slots=new int[c.Faces.Length];
        int sides=0,heads=0;
        for(int i=0;i<c.Faces.Length;i++){
            var t=c.Faces[i];
            int slot=FieldLayout.Slot(c,i),target=slot;
            if(shell && slot==4)target=3;
            if(!shell && slot==23)target=19;
            if(!shell && (slot==15 || slot==24 || slot==25))target=14;
            if(slot==(shell?0:3) && t.High(c.Original).Y<6000)target=shell?1:2;
            slots[i]=target;
            if(target==slot)continue;
            int at=c.VertAt+16*c.Original.Length+32*target;
            if(c.Kind(i)==81){
                Bin.Check(d[at]==81 && d[at+8]==8 && d[at+7]==d[at+32*(slot-target)+7],"Unexpected vine region");
                sides++;
            }else{
                Bin.Check(c.Kind(i)==241 && d[at]==241 && d[at+10]==1,"Unexpected crest");
                heads++;
            }
        }
        Bin.Check(sides==(shell?20:54) && heads==(shell?10:24),"Unexpected cliff span");
        return c.WithSurfaceSlots(slots,shell?27:71);
    }
    void MountBands(){
        foreach(string key in new[]{"g00","w00","w00-shell"}){
            var c=World.Layers[key];
            var discard=new HashSet<int>(Enumerable.Range(0,c.Faces.Length).Where(i=>MountRetire(c,i)));
            Bin.Check(discard.Count==MountRemoved(c.Member.Leaf),"Unexpected retired contacts on "+key+" "+discard.Count);
            var next=c.WithoutWalls(discard);
            if(key=="g00")World.Ground=next;
            else{
                RetiredWalls+=discard.Count;
                next=VineBand(next,key=="w00-shell");
            }
            World.Layers[key]=next;
        }
    }
    // Use exactly one height correction per column in 05. Steps retain
    // their local jump heights, even where two lips meet a third.
    float BaseCorrection(V p){
        p.Y=0;
        var hit=mountLow.At(p);
        if(hit.Outside<.01)return Datum-hit.Y;
        float weight=Fade(1-hit.Outside/1580);
        if(weight==0)return 0;
        float y=hit.Y;
        if(hit.Outside>40){
            double total=0,sum=0;
            foreach(int j in mountLow.Nodes){
                V q=Ground.Original[j];double d=q.DistanceXZ(p);
                if(d>hit.Outside+535)continue;
                double w=1-Math.Max(0,(d-hit.Outside)/535);
                total+=w*w;sum+=w*w*q.Y;
            }
            if(total>0)y+=((float)(sum/total)-y)*Fade((hit.Outside-40)/495);
        }
        return weight*(Datum-y);
    }
    // Carry the stony 08 threshold as one piece. The five vertices
    // under the SIS approach all lie in the fully translated band.
    // The transfer falls off before it can reach the mine or the ridge.
    static float PassWeight(V p){
        return Span(p.Z,-6320,-6510)*Span(p.Z,-15500,-10800)*
            Span(p.X,960,390)*Span(p.X,-3870,-2050);
    }
    float PassY(V p,float other){
        if(Number!=3)return other;
        float w=PassWeight(p);
        float translated=p.Y+(Datum+MountRise-5675);
        return w==1?translated:other+w*(translated-other);
    }
    float MountFloor(V p){
        if(Number==5)return p.Y+LowerCorrection(p);
        if(p.Y>=7000)return p.Y;
        return PassY(p,Datum+(p.Y>4700?MountRise:0));
    }
    internal static AreaSurface MountSurface(Collision g){
        return new AreaSurface(g,i=>(g.Kind(i)==0 || g.Kind(i)==4) && Zone(g,i)>0);
    }
    void SetMount(int trim){
        mountTrim=trim;
        Datum=(Number==3?2500:-340)+trim;
        Reference=Number==3?new V(1900,Datum,1960):new V(0,Datum,850);
        if(Number==3)MountBands();
        var g=Ground;
        Floor=MountSurface(g);
        Reference.Y=Floor.At(Reference).Y;
        mountLow=new AreaSurface(g,i=>Floor.SourceFaces.Contains(i) && Zone(g,i)==1);
        if(Number==5)FitTerraces();
        foreach(int i in Floor.Nodes){
            V p=g.Original[i];
            g.Points[i].Y=MountFloor(p);
            mountGround[p]=g.Points[i].Y;
        }
        foreach(var pair in Floor.Stations()){
            if(Number==3 && g.Original[pair[1]].Y>7000)continue;
            float rise=g.Points[pair[1]].Y-g.Points[pair[0]].Y;
            if(Number==5){
                Bin.Check(Math.Abs(rise-g.Original[pair[1]].Y+g.Original[pair[0]].Y)<.001,"Mount step height drift");
                steps.Add(pair);
            }else if(rise>0){
                Bin.Check(rise==MountRise,"Unexpected Mount cliff height");
                cliffs.Add(pair);mountRim.Add(pair);
            }else{
                retired.Add(g.Original[pair[0]]);retired.Add(g.Original[pair[1]]);
            }
        }
        foreach(string key in SeawayRoom.LayerNames)MountLayer(World.Layers[key],key);
        MeasureMount();
    }
    // Carry old barycentric weights across a horizontal change. Applying
    // the formula at the point itself would miss a triangle straddling a
    // shoulder. Add only the displacement to preserve the footprint of an
    // out-of-bounds marker.
    internal V MountProject(V p,AreaSurface.Sample hit){
        Tri f=Ground.Faces[hit.Face];
        float dz=0;
        for(int i=0;i<3;i++){
            int j=f[i];
            dz+=(Ground.Points[j].Z-Ground.Original[j].Z)*(i==0?hit.Weight.X:i==1?hit.Weight.Y:hit.Weight.Z);
        }
        return new V(p.X,p.Y+RoundShift(hit.Delta),p.Z+RoundShift(dz));
    }
}
}
