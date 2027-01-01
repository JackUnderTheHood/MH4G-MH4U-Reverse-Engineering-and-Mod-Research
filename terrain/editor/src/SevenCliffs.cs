using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    // Separate runs on each side of the 08 mouth and the western return.
    // Follow the wall when it turns into an opening, never bridge the
    // gap across the road. Anchor each run in the regional W00 perimeter.
    byte[] SevenCliffs(Model m,byte[] field){
        var staged=new Model(field,m.Member);
        Bin.Check(staged.Member.Leaf=="m01a07d-nolight" && staged.Groups.Length==38 &&
            staged.Groups[35].Count==448 && staged.Groups[35].Name=="XfB_W_0__m00_40","Area 07 rock pass");
        var patch=new SurfacePatch();
        var wall=(Collision)Plan.Walls.Mesh;
        var contour=new HashSet<V>();
        for(int i=0;i<wall.Faces.Length;i++){
            int slot=FieldLayout.Slot(wall,i);
            if(slot!=10 && slot!=11)continue;
            for(int k=0;k<3;k++){
                var p=wall.Original[wall.Faces[i][k]];p.Y=0;
                contour.Add(p);
            }
        }
        RockRun(patch,contour,true,new int[]{
            1688,-4610,1606,-3518,1635,-2933,1956,-1666,1844,-1551,1911,-1395,
            2247,-561,2526,-551,3817,-1155
        });
        RockRun(patch,contour,false,new int[]{
            4028,-99,2674,267,2308,1037,2252,1111,2172,1155,2163,2103,
            2242,2710,2087,3313,2169,3870,1835,5198,1407,5518,
            1127,5563,941,5675,823,5908,232,6602
        });
        RockRun(patch,contour,false,new int[]{
            -1579,4057,-1352,2953,-1388,2559,-1699,1872,-1873,1422,-1900,1277,-2055,754,-2051,662,-2174,-4,-2037,-369
        });
        return patch.Append(staged,35);
    }
    static void RockRun(SurfacePatch patch,HashSet<V> contour,bool north,int[] keys){
        var path=new List<V>();
        for(int i=0;i<keys.Length;i+=2){
            var mark=new V(keys[i],0,keys[i+1]);
            var target=contour.Where(q=>q.DistanceXZ(mark)<1.5f).ToArray();
            Bin.Check(target.Length==1,"Unrecognised wall station "+mark);
            var end=target[0];
            if(path.Count!=0){
                var a=path.Last();
                int pieces=(int)Math.Ceiling((end-a).Length/355);
                for(int s=1;s<pieces;s++)path.Add(a+(end-a)*((float)s/pieces));
            }
            path.Add(end);
        }
        // Follow the local tangent. Give the foot, shelves and the top
        // different setbacks, with both ends buried in the native rock.
        float[] heights={-330,52,325,624,1030,1470,1950,2510,3210};
        float[] depth={32,33,58,42,91,119,161,257,455};
        int rows=heights.Length;
        float arc=0,course=0;var up=new V(0,1,0);
        var column=new V[rows];var uv=new V[rows];var rgb=new V[rows];
        for(int i=0;i<path.Count;i++){
            V p=path[i];
            if(i!=0)arc+=p.DistanceXZ(path[i-1]);
            V a=(p-path[Math.Max(0,i-1)]).Unit,b=(path[Math.Min(path.Count-1,i+1)]-p).Unit;
            V tangent=(a+b).Unit;
            var outside=up.Cross(tangent);
            float end=Blend((2-Math.Min(i,path.Count-1-i))*.5f);
            float bend=Math.Max(.18f,a.Dot(b));
            float reserve=Math.Min(i==0?900:(p-path[i-1]).Length,
                i+1==path.Count?900:(path[i+1]-p).Length);
            bool west=p.X<0;
            float phase=arc*.0037f+(north?0:6);
            float height=north?1-.30f*Blend((p.Z+1520)/700):1+.29f*Blend((p.Z-3000)/2200);
            if(west)height*=1-.73f*Blend((p.Z-3220)/815);
            float span=0,average=0;
            for(int j=0;j<rows;j++){
                float noise=(float)(.52*Math.Sin(phase*2.31+j*2.04)+.31*Math.Sin(phase*1.27-j*1.45)+.17*Math.Cos(phase*4.7+j));
                float y=height*heights[j]+noise*(j==1?38:104);
                float setback=depth[j]*(1+.54f*noise)+end*(north?275:490);
                // Keep the inside of a tight turn from folding over itself.
                setback*=.52f+.48f*bend;
                if(end==0 && bend<.87f)setback=Math.Min(setback,reserve*.5f);
                if(west){
                    setback=Math.Min(setback,82+end*380);
                    if(p.Z<660)setback+=Blend((665-p.Z)/610)*(34+noise*41);
                }
                V q=p+up*(LevelFloor.Y+y)+outside*setback;
                // Sink the open ends into the original return, even
                // where the cliff continues to recede above the floor.
                if(north){
                    q.X+=168*Window(p.Z,-4800,-4210,-3830,-3280);
                    q.X+=1220*Blend((-p.Z-3960)/660);
                }else if(west){
                    q.X-=184*Window(p.Z,2080,2710,3370,3900);
                    q.X-=890*Blend((p.Z-3560)/490);
                }else{
                    q.Z+=(645+730*Blend((y-150)/2760))*Blend((p.Z-6150)/450);
                }
                // Leave pockets for the existing gathering objects. The
                // collision margin and the object centres differ here.
                if(!north && !west){
                    float foot=1-.65f*Blend((y-520)/1450);
                    float baseX=169*Window(p.Z,125,985,2750,3600);
                    float south=Window(p.Z,4650,5280,6140,6740);
                    q.X+=foot*(baseX+109*south);
                    q.Z+=foot*(184*(1-Blend((p.Z-350)/790))+111*south);
                }
                float u=.071f*(float)Math.Sin(y*.0026+phase*.67);
                float v=-y*.00112f+.073f*(float)Math.Cos(phase*.73+y*.0012)+.035f*noise;
                float light=34+noise*15+Blend((y-40)/920)*15-Blend((320-y)/330)*14;
                column[j]=q;uv[j]=new V(u,v,0);rgb[j]=new V(light+1,light,light-2);
                average+=u;
                if(i>0){
                    float dx=q.DistanceXZ(patch.Points[patch.Points.Count-rows+j]);
                    span+=dx*dx;
                }
            }
            // Use the final lengths of the displaced wall, including the
            // long returns. Preserve the original rock's texel density.
            course+=(float)Math.Sqrt(span/rows)*.00114f;
            for(int j=0;j<rows;j++){
                uv[j].X+=course-average/rows;
                int k=patch.Vertex(column[j],uv[j],rgb[j]);
                if(i>0 && j>0)patch.Quad(k-rows-1,k-1,k,k-rows);
            }
        }
    }
}
}
