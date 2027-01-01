using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LowStep {
    // Both short lips in 04 sit on layered terrain. Replace all the
    // competing static sheets inside each footprint, leaving the moving
    // bridge, its placement and the approaches outside the cuts.
    LowStep(V pivot,V right,float left,float end,float rise){
        right=right.Unit;
        var back=new V(-right.Z,0,right.X);
        Func<float,float,float,V> at=(x,z,h)=>pivot+right*x+back*z+new V(0,h,0);
        points=new[]{
            at(left,0,0),at(-185,0,0),at(176,0,0),at(end,0,0),
            at(end-51,408,0),at(-38,596,0),at(left+62,435,0),
            at(-185,0,rise),at(176,0,rise),at(-151,180,rise),at(133,195,rise),at(-12,227,rise)
        };
    }
    public static LowStep[] Crossing(bool trail,bool jump){
        var pair=new[]{
            new LowStep(new V(-1052,-201,-558),new V(1,0,-.092f),-598,492,155),
            new LowStep(new V(2907,-199,-1996),new V(-.474f,0,-1),-489,521,165)
        };
        if(trail)foreach(var step in pair)step.curve=new Curved(step.points,true,jump);
        return pair;
    }
    public static byte[] PaintCrossing(Model m,LowStep[] steps,BridgeDeck deck){
        var rock=new SurfacePatch();var cap=new SurfacePatch();
        var sides=new SurfacePatch();
        if(deck!=null)deck.Paint(rock,cap,sides);
        foreach(var step in steps)step.Paint(rock,cap,true);
        Bin.Check(m.Member.Leaf=="m01a04d" && m.Groups[35].Name=="XfB_W_0__m00_9" &&
            m.Groups[32].Name=="XfB_W_0__m00_6","Stone material drift");
        if(sides.Points.Count>0)m=new Model(sides.Append(m,68),m.Member);
        var top=new Model(cap.Append(m,35),m.Member);
        return rock.Append(top,32);
    }
    public static byte[] CrossingLayer(Collision c,LowStep[] steps,BridgeDeck deck){
        string leaf=c.Member.Leaf;
        if(leaf=="m01a04d-a-w00" || leaf=="m01a04d-a-w00-shell"){
            bool shell=leaf.EndsWith("-shell");
            var fit=new StepSbc(c,new int[0]);
            foreach(var step in steps)step.AddWall(fit,shell?2:1,shell?4:7);
            if(deck!=null){
                deck.Walls(fit,shell?2:1,shell?4:7);
                return deck.CompleteWalls(fit,shell);
            }
            return fit.Write();
        }
        int[] slots=leaf=="m01a04d-a-g00"?new[]{32,33}:
            leaf=="m01a04d-a-g00-shell"?new[]{23,21}:new[]{0,0};
        Bin.Check(slots[0]!=0 || leaf=="m01a04d-a-cam","Unexpected crossing layer");
        if(deck!=null)c=deck.Fit(c);
        var bed=new StepSbc(c,new int[0]);
        var cut=new List<int>();
        var fragments=new List<Tri>();
        var materials=new List<int>();
        for(int j=0;j<steps.Length;j++){
            var step=steps[j];
            step.Trim(bed,cut,fragments,materials);
            if(step.curve!=null){
                step.curve.AddFaces(bed,fragments,materials,slots[j]);
                continue;
            }
            int[] ids=new int[step.points.Length];
            for(int i=0;i<ids.Length;i++)if(i!=LowB && i!=LowC)ids[i]=bed.Add(step.points[i]);
            for(int i=0;i<surface.Length;i+=3){
                fragments.Add(new Tri(ids[surface[i]],ids[surface[i+1]],ids[surface[i+2]],0));
                materials.Add(slots[j]);
            }
        }
        Bin.Check(cut.Distinct().Count()==cut.Count && cut.Count>0 && fragments.Count>=cut.Count,"Overlapping step cuts");
        bed.Replace(cut);
        for(int i=0;i<fragments.Count;i++){
            var t=fragments[i];
            bed.Face(t.A,t.B,t.C,materials[i]);
        }
        return bed.Write();
    }

    // All tests below are in XZ. Only the clipped border changes elevation.
    // Interior fragments disappear, including the alternate 0x7b ramp and
    // the catch strip on the eastern side. Keep the parent material outside.
    static readonly int[] boundary={A,D,F,I,E};
    static double Side(V a,V b,V p){
        return ((double)b.X-a.X)*(p.Z-a.Z)-((double)b.Z-a.Z)*(p.X-a.X);
    }
    static V CrossAt(V a,V b,double da,double db){
        double f=da/(da-db);
        return new V((float)(a.X+f*(b.X-a.X)),(float)(a.Y+f*(b.Y-a.Y)),(float)(a.Z+f*(b.Z-a.Z)));
    }
    static double Twice(List<V> poly){
        double area=0;
        for(int i=2;i<poly.Count;i++)area-=Side(poly[0],poly[i-1],poly[i]);
        return area;
    }
    static float RimHeight(V[] limits,V p){
        float result=p.Y;
        for(int i=0;i<limits.Length;i++){
            V a=limits[i],b=limits[(i+1)%limits.Length];
            double d=Side(a,b,p)/a.DistanceXZ(b);
            if(d<-.003)return p.Y;
            if(d<.003)result=a.Y+(b.Y-a.Y)*Math.Min(1,p.DistanceXZ(a)/a.DistanceXZ(b));
        }
        return result;
    }
    void Trim(StepSbc fit,List<int> cut,List<Tri> triangles,List<int> slots){
        CutRing(curve==null?boundary.Select(k=>points[k]).ToArray():curve.Loop,fit,cut,triangles,slots);
    }
    internal static void CutRing(V[] limits,StepSbc fit,List<int> cut,List<Tri> triangles,List<int> slots,Func<int,bool> include=null){
        float minX=limits.Min(t=>t.X),maxX=limits.Max(t=>t.X);
        float minZ=limits.Min(t=>t.Z),maxZ=limits.Max(t=>t.Z);
        var source=fit.Points.ToArray();
        var byMaterial=new Dictionary<int,List<int>>();
        int first=cut.Count;
        for(int j=0;j<fit.FaceCount;j++){
            if(include!=null && !include(j))continue;
            var parent=fit.Faces[j];V lo=parent.Low(source),hi=parent.High(source);
            if(lo.X>=maxX || hi.X<=minX || lo.Z>=maxZ || hi.Z<=minZ)continue;
            var pending=new List<V>{source[parent.A],source[parent.B],source[parent.C]};
            double before=Twice(pending);
            if(before<=0)continue;
            var keep=new List<List<V>>();
            for(int k=0;k<limits.Length && pending.Count!=0;k++){
                var inside=new List<V>();var outside=new List<V>();
                var a=limits[k];var b=limits[(k+1)%limits.Length];
                V prev=pending.Last();double da=Side(a,b,prev);
                foreach(var q in pending){
                    double db=Side(a,b,q);
                    if((da<0 && db>0) || (da>0 && db<0)){
                        var junction=CrossAt(prev,q,da,db);
                        inside.Add(junction);outside.Add(junction);
                    }
                    if(db>=0)inside.Add(q);
                    if(db<=0)outside.Add(q);
                    prev=q;da=db;
                }
                if(Twice(outside)>.01)keep.Add(outside);
                pending=inside;
            }
            double removed=Twice(pending);
            if(removed<=.01)continue;
            Bin.Check(Math.Abs(removed+keep.Sum(region=>Twice(region))-before)<Math.Max(1,before*.00002),"Step trim area");
            cut.Add(j);
            List<int> intersections;
            if(!byMaterial.TryGetValue(fit.Slots[j],out intersections))
                byMaterial.Add(fit.Slots[j],intersections=new List<int>());
            foreach(var loop in keep){
                int[] ring=new int[loop.Count];
                for(int i=0;i<loop.Count;i++){
                    V p=loop[i];
                    int index=-1;
                    for(int k=0;k<3;k++)if(p.Equals(source[parent[k]]))index=parent[k];
                    if(index<0){
                        p.Y=RimHeight(limits,p);
                        foreach(int v in intersections)if((fit.Points[v]-p).Length<.002f){index=v;break;}
                        if(index<0){index=fit.Add(p);intersections.Add(index);}
                    }
                    ring[i]=index;
                }
                for(int k=2;k<ring.Length;k++){
                    V a=fit.Points[ring[0]],b=fit.Points[ring[k-1]],d=fit.Points[ring[k]];
                    var cross=(b-a).Cross(d-a);
                    if(Math.Abs(cross.Y)<.01f)continue;
                    Bin.Check(cross.Y>0 && cross.Unit.Y>.45f,"Steep crossing border "+j+" on "+fit.Source.Member.Leaf+" "+a+" / "+b+" / "+d+" ny "+cross.Unit.Y);
                    triangles.Add(new Tri(ring[0],ring[k-1],ring[k],0));
                    slots.Add(fit.Slots[j]);
                }
            }
        }
        Bin.Check(cut.Count>first,"Missing former lip");
    }
}
}
