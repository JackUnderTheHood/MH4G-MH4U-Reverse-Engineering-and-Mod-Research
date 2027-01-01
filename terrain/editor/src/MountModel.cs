using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    static bool MountSurfaceGroup(int room,int group){
        return room==3?(group==4 || group==32 || group==49 || group>=56 && group<=60):
            (group>=26 && group<=37);
    }
    static bool MountBackdrop(int n,int j){
        return n==3?j==5 || j==6 || j==7 || j==30 || j==33:
            j>=3 && j<=9 || j>=11 && j<=13 || j==21 || j==22 || j==23;
    }
    // The retained ridge is a polyline in XZ, not a straight height limit.
    // Interpolate the original foot and head independently at a corner.
    float MountRidge(V p,out float distance){
        float low=0,high=1;
        distance=float.MaxValue;
        for(int i=1;i<mountRim.Count;i++){
            int[] a=mountRim[i-1],b=mountRim[i];
            V l=Ground.Original[a[0]],r=Ground.Original[b[0]];
            V d=r-l;d.Y=0;
            float u=Math.Max(0,Math.Min(1,d.Dot(p-l)/d.Dot(d)));
            float gap=p.DistanceXZ(l+d*u);
            if(gap>=distance)continue;
            low=l.Y+u*(r.Y-l.Y);
            high=Ground.Original[a[1]].Y*(1-u)+Ground.Original[b[1]].Y*u;
            distance=gap;
        }
        float ratio=(p.Y-low)/(high-low);
        return Datum+MountRise*ratio;
    }
    // The upper stepping stones continue far beyond the gate. Moving
    // their vertices with the approach falloff would shear the last two
    // slabs. Keep the whole detached run on the same translation.
    static float PassScenery(V p,int j){
        if(((j==27 || j==32) && p.Z< -8000 && p.X> -4000 && p.X<0) ||
           ((j==25 || j==48) && p.Z< -7300 && p.X> -1700 && p.X<800))return 1;
        if(j==11 || j==12)
            return Span(p.Z,-4150,-6200)*Span(p.X,-7400,-4530)*Span(p.X,4950,1400)*Span(p.Y,17800,10400);
        return 0;
    }
    V MountThree(V p,int j,AreaSurface.Sample r){
        // The thin ties under the stepping stones continue past the
        // blend. Translate both ends so they stay below the stone path.
        if(j==50 && p.Z< -5100)return new V(p.X,p.Y+Datum+MountRise-5675,p.Z);
        if(j==13 && p.Z< -500)return new V(p.X,p.Y+Datum-4050,MountDepth(p));
        if(MountCurtain.Replaced(j))return p;
        if(j==34 || j==40 || j==21 || j==31 || j==24)return p+new V(0,mountTrim,0);
        if(j==54){
            var mushroom=Items.Single(row=>row.Label=="F7");
            return p+(mushroom.Position-mushroom.Original);
        }
        if(j==61)return p+new V(0,Datum-3966,721.5f);
        if(j==47 || j==46){
            V pin=j==47?new V(288,2310,1050):new V(-2120,2380,2200);
            return p+(MountProject(pin,Floor.At(pin))-pin);
        }
        V q=p;
        float weight=Fade((5400-r.Outside)/3700)*Fade((9000-Math.Abs(p.Y-3200))/4600);
        q.Z+=weight*(MountDepth(p)-p.Z);
        float wallDistance;
        float wall=MountRidge(p,out wallDistance);
        if((j==18 || j==27) && p.X>1600 && p.Z< -1450){
            // Recess the two old rock and timber flanks behind the new
            // foliage. Fade the offset before it reaches the walkable caps.
            q.Z-=163*Fade((p.X-1600)/400)*Fade((-1450-p.Z)/440)
                *Fade((p.Y-3900)/370)*Fade((5340-p.Y)/280)*Fade((615-wallDistance)/400);
        }
        if(j==18 || j==19){
            q.Y=Datum+(p.Y-3900)*1.04f;
            if(j==18 && p.X>2600)q.Y+=Fade((p.X-2600)/410)*(wall-q.Y);
            // At the east shoulder the last rock caps crown the cliff.
            // Keep the recessed wall below them while seating their rim.
            if(j==18 && p.X>2520 && p.Z< -2600 && p.Y>4950){
                float cap=Datum+MountRise-3+(p.Y-5150)*.045f;
                q.Y+=Fade((p.Y-4950)/170)*(cap-q.Y);
            }
            return q;
        }
        if(p.Y>7000 && p.Z< -4500 && p.X>3000)return p;
        bool floor=MountSurfaceGroup(3,j);
        if((j==27 || floor) && r.Outside<420 && p.Y<6700 && p.Y>1100){
            float y=Datum+(p.Y>4700?MountRise:0);
            if(floor){
                // Overlap the two exposed lips below the removed central
                // vine. Its narrow socket used to be filled by the wood.
                if(j==57 && Math.Abs(p.X-1625.63f)<.1f && Math.Abs(p.Z+1405.22f)<.1f)
                    q.Z-=102;
                if(j==57 && Math.Abs(p.X-1829.85f)<.1f && Math.Abs(p.Z+357.27f)<.1f)
                    q.Z-=76;
                // Walkable skins meet the rock skirts at duplicate material
                // vertices. Do not interpolate a retired tread up the new wall.
                if(Math.Abs(p.Y-r.Y)<110)y+=Math.Min(4,Math.Max(-6,(p.Y-r.Y)*.075f));
                else y+=(p.Y<4700?p.Y-3500:p.Y-5300)*.002f;
                q.Y=y;
                return q;
            }
            // A shared support under the upper path used to run below
            // its soil by one slab. Do not snap it to the lower arena.
            if(p.X>3010 && p.X<3040 && p.Z< -3150 && p.Z> -3200 && p.Y>4450 && p.Y<4470){
                q.Y=Datum+MountRise+(p.Y-r.Y)*.62f;
                return q;
            }
            if(p.X> -1110 && p.X<3290 && p.Z<710 && p.Y<4260 && p.Y>2180){
                // Tuck overlapping interior cliff triangles behind the soil.
                q.Y=Datum-4+(p.Y-4100)*.005f;
                return q;
            }
            // These ribs are under the two ground slabs on the inside of
            // the pass. Flattening their buried ends can pull triangles
            // through the soil just before the approach starts to rise.
            if(p.Z< -5700 && p.Z> -6150 && p.X> -300 && p.X<120 &&
                p.Y>4700 && p.Y<5150 && p.Y<r.Y-150){
                q.Y=Datum+MountRise+(p.Y-r.Y)*.16f;
                return q;
            }
            bool contact=Math.Abs(p.Y-r.Y)<125;
            if(contact)y+=Math.Min(6,Math.Max(-8,(p.Y-r.Y)*.095f));
            else if(wallDistance<255 && wall>Datum-125 && wall<Datum+MountRise+125)
                y=Math.Max(Datum-12,Math.Min(Datum+MountRise+15,wall));
            else if(j==27 && p.Y<r.Y-125 && p.Y<2100)y+=Math.Max(-980,p.Y-r.Y);
            else y+=(p.Y<4700?p.Y-2900:p.Y-5300)*.005f;
            q.Y=y;
            return q;
        }
        q.Y+=MountDrift(p);
        return q;
    }
    V MountFive(V p,int j,AreaSurface.Sample r){
        V q=p;
        float weight=Fade((5700-r.Outside)/3400)*Fade((7100-Math.Abs(p.Y))/4400);
        q.Z+=weight*(MountDepth(p)-p.Z);
        if(j==14 || j==15){
            V pivot=j==14?new V(1589,339,-1904):new V(-2260,-400,1040);
            return p+(MountProject(pivot,Floor.At(pivot))-pivot);
        }
        q.Y+=MountDrift(p);
        if(j==0 || j==1 || j==2 || j>=26 && j<=42){
            if(j==27 && r.Outside<135 && Math.Abs(p.Y-r.Y)<175)
                q.Y=Datum+(p.Y-r.Y)*.025f;
            else if(Math.Abs(p.Y-r.Y)<95 && r.Outside<135){
                if(r.Target==Datum || Math.Abs(r.Target-Datum)<.05)
                    q.Y=Datum+(p.Y-r.Y)*.17f;
                else q.Y=r.Target+(p.Y-r.Y)*.65f;
            }
        }
        return q;
    }
    void ShapeMount(){
        var m=Model;
        mountRim.Sort((a,b)=>Ground.Original[a[0]].X.CompareTo(Ground.Original[b[0]].X));
        World.VisualLinks=Enumerable.Repeat(new Binding{Face=-1},m.Points.Length).ToArray();
        var joins=new Dictionary<V,V>();
        var fixedSet=new HashSet<V>();
        var contact=new HashSet<V>();
        // A ground vertex can be shared by the skirt, the tread and a
        // second material. Give the ground copy authority at all seams.
        foreach(int j in Enumerable.Range(0,m.Groups.Length).OrderBy(k=>MountSurfaceGroup(Number,k)?0:Number==3 && MountCurtain.Replaced(k)?2:1)){
            var group=m.Groups[j];
            bool fixedGroup=MountBackdrop(Number,j);
            bool light=AreaAmbient.Solid(m,j);
            for(int i=group.Start;i<group.Start+group.Count;i++){
                V p=m.Original[i],q;
                if(fixedGroup){fixedSet.Add(p);joins[p]=p;continue;}
                var r=Floor.At(p);
                if(MountSurfaceGroup(Number,j) && r.Outside<2 && Math.Abs(p.Y-r.Y)<130)contact.Add(p);
                if(light && (Number!=3 || !MountCurtain.Replaced(j)) && r.Outside<.1f && Math.Abs(p.Y-r.Y)<95 && !(Number==3 && p.Y>7000))
                    World.VisualLinks[i]=new Binding{Face=r.Face,Weight=r.Weight};
                if(!joins.TryGetValue(p,out q)){
                    q=Number==3?MountThree(p,j,r):MountFive(p,j,r);
                    if(Number==3 && PassWeight(p)>0){
                        q.Y=PassY(p,q.Y);
                        // Three shared soil knots lie between the flat base
                        // and the rigid approach. Bind these to the actual
                        // coarse triangle that carries them across the blend.
                        if(p.Z> -6510 && p.Z< -6320 && (j==32 || j==27) &&
                            r.Outside<.01f && Math.Abs(p.Y-r.Y)<45)
                            q.Y=r.Target+(p.Y-r.Y)*.45f;
                        if(PassWeight(p)==1)fixedSet.Add(p);
                    }
                    if(Number==3){
                        float weight=PassScenery(p,j);
                        if(weight>0){
                            float y=p.Y+(Datum+MountRise-5675);
                            q.Y=weight==1?y:q.Y+(y-q.Y)*weight;
                            if(weight==1)fixedSet.Add(p);
                        }
                    }
                    joins.Add(p,q);
                }
            }
        }
        for(int i=0;i<m.Points.Length;i++)m.Points[i]=joins[m.Original[i]];
        MountProjection.Fit(m,true,false,fixedSet);
        MountProjection.Fit(m,false,false,fixedSet,contact);
        World.BrushSurface=new BrushSurface(Ground);
        m.Lighting=new TerrainLighting(World,LightOptions.Default,areaSet:true,referenceFloor:Floor);
    }
    void MountSide(){
        var part=Scenery.Single();
        Bin.Check(Code==505 && part.Member.Leaf=="m05a05d-a03","Unexpected Mount scene component");
        var matches=new Dictionary<V,V>();
        for(int i=0;i<Model.Points.Length;i++)matches[Model.Original[i]]=Model.Points[i];
        var pins=new HashSet<V>();
        for(int i=0;i<part.Points.Length;i++){
            V p=part.Original[i],q;
            if(matches.TryGetValue(p,out q)){pins.Add(p);SharedVertices++;}
            else q=MountFive(p,-1,Floor.At(p));
            part.Points[i]=q;
        }
        Bin.Check(pins.Count==32,"Unmatched overhang");
        MountProjection.Fit(part,true,false,pins);
        MountProjection.Fit(part,false,false,pins);
        var data=FieldStreams.EncodeModel(part,levelRoom:true,areaSet:true);
        Scenery[0]=new Model(data,part.Member);
    }
}
}
