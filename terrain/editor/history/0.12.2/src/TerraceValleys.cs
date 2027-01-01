using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    static float Window(float x,float start,float left,float right,float end){
        return Blend((x-start)/(left-start))*Blend((end-x)/(end-right));
    }
    static float Deck(float y){return -170+.051f*(y+220);}
    static float Lace(V p){
        return Window(p.X,-2040,-1310,-680,-150)*Window(p.Z,-1210,-660,-335,-65);
    }
    static float East(V p){
        return Window(p.X,2090,2690,3110,3910)*Window(p.Z,-2760,-2270,-1835,-1440);
    }
    static float WestGrade(V p){
        return Blend((-p.X-2440)/1470);
    }
    // The northern drop lands on the former channel. Reduce the residual
    // relief here so the coarse shell and the primary fan meet the apron
    // at the same grade. Preserve the ordering of the material passes.
    float LandingScale(V p){
        if(!BridgeAndShade)return 1;
        float patch=Window(p.X,-540,-160,1390,2070)*
            Window(p.Z,-2210,-1910,-950,-520);
        // The long Area 09 arrival faces reach back to Z -2225 in CAM
        // and -2467 in G00. Keep all three of their corners fixed.
        return 1-.83f*patch;
    }
    float Court(V p){
        // Older plans keep the long descent to the original 02 landing.
        // Keep only two short native lips off the main 09 to 07 corridor.
        if(RaisedBridge && WestRoad(p))return BasinY;
        float west=WestGrade(p);
        float rise=Lace(p)*Blend((p.Y+798-p.X*.15f)/140)*166;
        rise+=East(p)*Blend((p.Y-140)/117)*165;
        float shade=Window(p.X,-630,40,2440,2890)*Window(p.Z,-2310,-1700,-215,790);
        float bridge=shade*(16+Blend((p.Y+1040)/680)*Math.Max(0,Deck(Math.Min(p.Y,-130))-BasinY-16));
        // The new graded bed supersedes the old bridge mound. Apply
        // one continuous substrate to the crossing, both banks and
        // their outside fragments before cutting in the new surfaces.
        float y=BasinY+(Refined?0:rise)+(Trail?0:bridge);
        y+=.003f*(p.Y+200)*LandingScale(p);
        return y+(p.Y-y)*west;
    }
    static float PoolY(V p){
        // Retain the pool and the shelf on its eastern margin. Compress
        // the two approaches on the high side of the shore contour.
        float north=Math.Max(Blend((940-p.Z)/1470),Blend((2230-p.Z)/910)*Blend((350-p.X)/700));
        float south=Blend((p.Z-2130)/1060)*Blend((p.X+200)/1250);
        float t=Math.Max(north,south);
        float delta=Math.Max(0,p.Y-76);
        return p.Y-Math.Min(delta,2190)*t*(north>south?.658f:.628f);
    }
    static float ShelfEight(V p) {
        // The 07 plateau starts at the original upper lip. Its lowest
        // crest in this room is above 2540. The next terrace is below 2220.
        return Blend((p.Y-2220)/310)*Blend((380-p.Z)/1000)*Blend((2470-p.X)/1200);
    }
    static float WestLip(V p){
        return Window(p.X,-3380,-2860,-2200,-1550)*Window(p.Z,-610,40,432,1030);
    }
    static float SouthLip(V p){
        return Window(p.Z,890,1270,1660,2120)*Window(p.X,-1650,-990,590,1170);
    }
    float Meadow(V p) {
        if(Refined){
            // The field and its cancelled tiers share a single gentle grade.
            // A small positive vertical scale keeps old vertical seams ordered.
            float grade=MeadowBed(p)+.002f*(p.Y-1010);
            return grade+(p.Y-grade)*ShelfEight(p);
        }
        float y=LowEight+.049f*(p.Y-1010);
        float rim=ShelfEight(p);
        float west=WestLip(p)*Blend((p.Y-1678+.100f*(p.X+1500))/152);
        float south=SouthLip(p)*Blend((p.Y-1210+.14f*(p.Z-1200))/135);
        y+=172*west+158*south;
        return y+(p.Y-y)*rim;
    }
    float ValleyY(int n,V p){
        return n==4?Court(p):n==6?PoolY(p):Meadow(p);
    }
    float Relief(V p,int n){
        if(n==6)return PoolY(p);
        if(n==4){
            // Carry the cliffs down along the east road. Keep tree crowns
            // and the canyon walls above their local bedding.
            float top=-165+Blend((-p.Z-1210)/1810)*Math.Max(0,.335f*(p.X-1680));
            top=Math.Max(top,-250+Blend((p.X-4380)/1880)*650);
            top=Math.Max(top,-490+Blend((p.Z-1610)/1460)*410);
            top=Math.Max(top,Math.Min(2260,-120+.39f*(p.X-2340)+.47f*(-p.Z-3780)));
            float rock=Math.Max(0,p.Y-top-75)*.965f;
            float deep=Blend((-p.Y-2760)/1370);
            float terrain=Court(p)+rock*(1-WestGrade(p));
            return terrain+(p.Y-terrain)*deep;
        }
        // The upper tier continues into the north wall. On the other
        // sides leave vertical rock above the local surface.
        float high=Blend((80-p.Z)/1130)*Blend((2200-p.X)/1320);
        float baseY=1380+Math.Max(0,-p.X)*.162f+Math.Max(0,-p.Z)*.12f;
        float backdrop=Blend((p.Y-2200)/630);
        float ground=Meadow(p);
        float y=ground+Math.Max(0,p.Y-baseY)*(1-ShelfEight(p))*.921f;
        float merge=Blend((p.Y-2140)/670)*high;
        y+=(p.Y-y)*merge;
        return y+(p.Y-y)*Math.Max(Blend((-p.Y-450)/1200),backdrop*Blend((p.Y-3900)/2200));
    }
    float Lip(int n,V p){
        if(Refined)return 0;
        return n==4?Math.Max(Lace(p),East(p)):Math.Max(WestLip(p),SouthLip(p));
    }
    // There is a low covered run at the edge of 08 behind the path to
    // 04. Its second skin and roof must follow the bed without being
    // graded into it. Leave the entrance and the bed itself untouched.
    float Tunnel(V p,float y){
        if(!Clearance || Plan.Number!=8)return y;
        float t=Window(p.X,-5700,-4280,-3120,-2430)*Window(p.Z,1740,2180,2750,3760)*
            Window(p.Y,1110,1420,3150,4250);
        return y+(p.Y-78-y)*t;
    }
    void ValleyWalls(Collision c,int n,bool shell){
        var interior=new HashSet<int>();
        var lip=new HashSet<int>();
        var outer=new HashSet<int>();
        var top=new Dictionary<V,float>();
        for(int i=0;i<c.Faces.Length;i++){
            var t=c.Faces[i];int slot=FieldLayout.Slot(c,i);
            int type=c.Bytes[FieldLayout.Attribute(c,i)];
            bool local=Bin.I(c.Bytes,72+72*t.Part+68)!=0;
            bool active=n==4?(shell?slot!=5:slot<=15 || slot==17) :
                (shell?slot!=4:slot==2 || (slot>=5 && slot<=13) || slot==16);
            // The short return at the 08 step ends in the same vertices
            // as a local 0x7e panel. Its other strips flank the perimeter.
            if(n==8 && !shell && slot==0 && (i<=4 || i==13))active=true;
            bool jump=!local && (type==4 || type==6 || type==247);
            foreach(int id in new[]{t.A,t.B,t.C}){
                V p=c.Original[id];
                if(!active && !local)outer.Add(id);else interior.Add(id);
                if(jump)lip.Add(id);
                if(type!=247 && type!=241)continue;
                var key=Column(p);float old;
                if(!top.TryGetValue(key,out old) || p.Y<old)top[key]=p.Y;
            }
        }
        for(int i=0;i<c.Points.Length;i++){
            V p=c.Original[i];
            if(outer.Contains(i) || !interior.Contains(i)){
                if(shell){
                    float factor=n==4?Blend((p.Y+3300)/1500)*Blend((4600-p.Y)/1200):Blend((p.Y-610)/360)*Blend((5900-p.Y)/2100);
                    c.Points[i].Y=RaisedBridge && WestRoad(p)?RoadRock(p):Tunnel(p,Protect(p,p.Y+(Relief(p,n)-p.Y)*factor));
                }
                continue;
            }
            float baseline=n==4?BasinY:LowEight;
            float retire=baseline-315+.028f*p.Y;
            float high;
            bool cap=top.TryGetValue(Column(p),out high);
            if(n==8 && (cap && high>2400 || p.Y>=2450) && p.Z< -925 && p.X<440){
                // Preserve the long magnetic strip and extend its base to
                // the new lower tier. The 07-facing lip stays in place.
                c.Points[i].Y=p.Y>=2410?p.Y:Math.Min(Meadow(p)-140,p.Y);
            }else if(lip.Contains(i) && Lip(n,p)>.015f){
                var q=p;
                if(cap && p.Y>high-1)q.Y=high;
                float y=ValleyY(n,q);
                if(cap && p.Y>high+20)y+=Math.Min(200,p.Y-high);
                if(cap && p.Y<high-260)y-=165;
                float amount=Blend(Lip(n,p)/.22f);
                c.Points[i].Y=retire+(y-retire)*amount;
            }else c.Points[i].Y=retire;
        }
        KeepFacing(c);
    }
    void ShapeValley(){
        int n=Plan.Number;
        foreach(var layer in Plan.Layers){
            var c=layer.Mesh as Collision;
            if(c==null)continue;
            bool walls=layer==Plan.Walls || layer==Plan.WallShell;
            if(walls && n!=6){ValleyWalls(c,n,layer==Plan.WallShell);continue;}
            var keep=new HashSet<int>();
            if(n==4){
                for(int i=0;i<c.Faces.Length;i++){
                    var f=c.Faces[i];
                    if(!((layer==Plan.Ground && FieldLayout.Slot(c,i)==3) ||
                         (layer==Plan.Shell && FieldLayout.Slot(c,i)==25)))continue;
                    for(int j=0;j<3;j++)keep.Add(f[j]);
                }
            }
            for(int part=0;part<c.Parts;part++){
                int rec=72+72*part,start=Bin.I(c.Bytes,rec+60),count=Bin.I(c.Bytes,rec+64);
                int role=Bin.I(c.Bytes,rec+68);
                for(int i=start;i<start+count;i++){
                    V p=c.Original[i];
                    // The 09 passage shares its final road vertices with
                    // the outer catch surface. Carry those boundary vertices
                    // along the passage. Leave the distant bottom untouched.
                    if(keep.Contains(i) && !(RaisedBridge && WestRoad(p)) && !(p.Z< -3660 && p.Z> -5180 && p.X>990 && p.X<2820 && p.Y> -1400 && p.Y<700) && !(p.Z< -4040 && p.Z> -7000 && p.X> -1600 &&
                        p.X<1700 && p.Y> -2750 && p.Y< -1100))continue;
                    if(n==4 && role!=0)c.Points[i].Y=PanelFloor(p);
                    else c.Points[i].Y=Protect(p,ValleyY(n,p));
                }
            }
            KeepFacing(c);
            // The fit joins coincident source positions across parts. Once
            // the static sheet has been fitted, move the switchable parts
            // back onto the exact deck before replacing that static sheet.
            if(Trail && n==4)for(int part=0;part<c.Parts;part++){
                int rec=72+72*part;
                if(Bin.I(c.Bytes,rec+68)==0)continue;
                int start=Bin.I(c.Bytes,rec+60),count=Bin.I(c.Bytes,rec+64);
                for(int i=start;i<start+count;i++)c.Points[i].Y=PanelFloor(c.Original[i]);
            }
        }
        // The 06 leaf and 08 a01 streams have multiple SDL position keys.
        // Their coordinates are local to animated placements. Keep them
        // intact, including their original bounding volumes and normals.
        foreach(var layer in Plan.Models){
            if(layer!=Plan.Surface)continue;
            var m=(Model)layer.Mesh;
            for(int j=0;j<m.Groups.Length;j++){
                var part=m.Groups[j];
                if(n==4 && j>=73 || n==6 && layer==Plan.Surface && (j<2 || j==62) ||
                    n==8 && layer==Plan.Surface && (j==9 || j==44 || j==55))continue;
                for(int i=part.Start;i<part.Start+part.Count;i++){
                    V p=m.Original[i];
                    float y=Relief(p,n);
                    if(n==4 || n==8) {
                        // Ground-facing passes and the rocks against the
                        // back wall often occupy different material groups.
                        V bary;int face=Plan.World.Ground.Support(p,88,out bary);
                        if(face>=0 || (n==8 && layer==Plan.Surface &&
                                ((j>=10 && j<14) || (j>=18 && j<=30) || j==57) && p.Y<2300))
                            y=ValleyY(n,p);
                    }
                    if(n==8 && Refined)y=MeadowRock(p,y,j);
                    if(n==4 && j==6)y+=1.5f*(1-WestGrade(p))*LandingScale(p);
                    var scenic=Tunnel(p,Scenery(p,y));
                    m.Points[i].Y=RaisedBridge?RoadSurface(p,j,scenic):scenic;
                }
            }
            KeepFacing(m);
            if(RestoreWestBank)DressWestBank(m);
        }
    }
}
}
