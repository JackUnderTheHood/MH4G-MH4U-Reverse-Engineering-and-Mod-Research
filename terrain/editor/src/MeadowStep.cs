using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// A single low ledge with a run-up. These are local indices into the
// same twelve points for the visible skin, hunter, shell and camera.
sealed partial class LowStep {
    internal const float Height=158;
    const int A=0,LowB=1,LowC=2,D=3,F=4,I=5,E=6,B=7,C=8,G=9,H=10,P=11;
    readonly V[] points;
    static readonly int[] front={A,B,C,D};
    static readonly int[] surface={
        A,E,G, A,G,B, B,G,P, B,P,C, C,P,H, C,H,F, C,F,D,
        E,I,G, G,I,P, P,I,H, H,I,F
    };

    static V Bed(float x,float z,float lift=0){
        return new V(x,LevelDesign.MeadowBed(new V(x,0,z))+.47f+lift,z);
    }
    public LowStep(FieldLayout plan,bool trail=false){
        var wall=plan.Walls.Original;
        var faces=plan.Walls.Mesh.Faces;
        // Halve each of the three spans of the old southern take-off,
        // including both tapered ends. Draw once per recipe, never per
        // platform, regional export or game load. The range stays inside
        // the verified centre ring and clear of the placement tracks.
        var rng=new Random(0x01080704);
        float x=-450+rng.Next(15),z=205+rng.Next(18);
        float b=x+.5f*wall[faces[52].A].DistanceXZ(wall[faces[52].B]);
        float c=b+.5f*wall[faces[45].A].DistanceXZ(wall[faces[45].B]);
        float d=c+.5f*wall[faces[60].A].DistanceXZ(wall[faces[60].B]);
        var center=plan.World.Ground.Original[207];
        Bin.Check(Math.Abs(d-x-815.245f)<.01f && Math.Abs(c-b-257.986f)<.01f &&
            Math.Abs(center.X+44.13f)<.1f && Math.Abs(center.Z-420.33f)<.1f,"Meadow contour drift");
        points=new[]{
            Bed(x,z),Bed(b,z),Bed(c,z),Bed(d,z),Bed(282,639),Bed(-75,818),Bed(-393,650),
            Bed(b,z,Height),Bed(c,z,Height),Bed(-184,388,Height),Bed(72,381,Height),Bed(center.X,center.Z,Height)
        };
        if(trail)curve=new Curved(points,false);
    }

    public byte[] CollisionLayer(Collision c){
        switch(c.Member.Leaf){
        case "m01a08d-a-g00":
            return Floor(c,new[]{236,238,296,355,356,357,358},
                new[]{247,251,203,204,205,6,0},new[]{0,1,1,3,4,5,6},207);
        case "m01a08d-a-g00-shell":
            return Floor(c,new[]{220,226,230,233,234,256},
                new[]{184,183,71,70,176,178},new[]{0,1,1,2,3,4,5},177);
        case "m01a08d-a-cam":
            return Floor(c,new[]{30,19},new[]{37,42,36,38},new[]{curve==null?1:0,1,1,1,2,3,0},-1);
        case "m01a08d-a-w00":return Wall(c,2,9);
        case "m01a08d-a-w00-shell":return Wall(c,1,2);
        default:throw new InvalidOperationException("Unexpected meadow layer");
        }
    }

    // Remove the old centre. Each band entry identifies the outer vertex
    // facing that edge of the new patch. Stitch an annulus without cuts
    // on its outer boundary. No second, flat floor survives under the step.
    byte[] Floor(Collision c,int[] cut,int[] rim,int[] band,int center){
        var fit=new StepSbc(c,cut);
        var shape=curve==null?points:curve.Verts.ToArray();
        var ids=new int[shape.Length];
        for(int j=0;j<ids.Length;j++){
            if(j!=(curve==null?P:curve.Center) || center<0)ids[j]=fit.Add(shape[j]);
            else{
                Bin.Check(fit.Points[center].DistanceXZ(shape[j])<.01f &&
                    Enumerable.Range(0,c.Faces.Length).Where(i=>!cut.Contains(i))
                    .All(i=>c.Faces[i].A!=center && c.Faces[i].B!=center && c.Faces[i].C!=center),
                    "Changed meadow boundary");
                ids[j]=center;fit.Points[center]=shape[j];
            }
        }
        var vertices=fit.Points.ToArray();
        double was=cut.Sum(i=>(double)c.Faces[i].Cross(c.Original).Y),now=0;
        Action<int,int,int> add=(a,b,d)=>{
            var tri=new Tri(a,b,d,0);
            var n=tri.Cross(vertices);now+=n.Y;
            Bin.Check(n.Y>1 && n.Unit.Y>.67,"Inverted meadow apron on "+c.Member.Leaf+" "+vertices[a]+" "+vertices[b]+" "+vertices[d]+" ny="+n.Unit.Y);
            var mid=(vertices[a]+vertices[b]+vertices[d])*(1f/3);
            V weights;
            int owner=Array.FindIndex(cut,index=>c.Faces[index].Project(c.Original,mid,out weights));
            Bin.Check(owner>=0,"Meadow triangle outside ring");
            fit.Face(a,b,d,FieldLayout.Slot(c,cut[owner]));
        };
        for(int i=0;i<band.Length;i++){
            int j=(i+1)%band.Length,t=band[i];
            add(rim[t],ids[i],ids[j]);
            while(t!=band[j]){
                int next=(t+1)%rim.Length;
                add(rim[t],ids[j],rim[next]);t=next;
            }
        }
        if(curve!=null)foreach(var t in curve.Tris)add(ids[t.A],ids[t.B],ids[t.C]);
        else for(int j=0;j<surface.Length;j+=3)add(ids[surface[j]],ids[surface[j+1]],ids[surface[j+2]]);
        Bin.Check(Math.Abs(was-now)<was*.000003,"Meadow projected area changed");
        return fit.Write();
    }

    byte[] Wall(Collision c,int body,int cap){
        var fit=new StepSbc(c,new int[0]);
        AddWall(fit,body,cap);
        return fit.Write();
    }
    void AddWall(StepSbc fit,int body,int cap){
        if(curve!=null){curve.Walls(fit,body,cap);return;}
        var c=fit.Source;
        int attr=c.VertAt+16*c.Original.Length;
        Bin.Check(c.Bytes[attr+32*body]==4 && c.Bytes[attr+32*cap]==247,"Unexpected native ledge types");
        V up=new V(0,200,0);
        int low=0,high=0,baseCap=0,top=0;
        for(int i=0;i<front.Length;i++){
            int a=fit.Add(points[i]-up),b=fit.Add(points[front[i]]);
            int d=fit.Add(points[front[i]]),e=fit.Add(points[front[i]]+up);
            if(i>0){
                fit.Face(low,high,b,body);fit.Face(low,b,a,body);
                fit.Face(baseCap,d,e,cap);fit.Face(baseCap,e,top,cap);
            }
            low=a;high=b;baseCap=d;top=e;
        }
    }

    public byte[] ModelLayer(Model meadow){
        var face=new SurfacePatch();var top=new SurfacePatch();
        Paint(face,top,false);
        int soil=curve==null?13:23;
        Bin.Check(curve==null || meadow.Groups[soil].Name=="XfB_W_0__m00_17","Meadow grass material drift");
        var stage=new Model(top.Append(meadow,soil),meadow.Member);
        return face.Append(stage,12);
    }
    void Paint(SurfacePatch face,SurfacePatch top,bool stone){
        if(curve!=null){curve.Paint(face,top,stone);return;}
        // Use separate side vertices to avoid smoothing through the lip.
        // The low contact points only belong to the face of the step.
        int start=face.Points.Count;
        for(int i=0;i<4;i++){
            var q=points[i];var p=points[front[i]];
            float u=p.DistanceXZ(points[A])/(stone?735:541);
            face.Vertex(q-new V(0,stone?10:3,0),new V(u,-.63f,0),stone?new V(47,39,37):new V(38,39,34));
            face.Vertex(p,new V(u,-.63f+(p.Y-q.Y+3)/470,0),stone?new V(79,65,59):new V(69,71,63));
            if(i>0)face.Quad(start+2*i-2,start+2*i-1,start+2*i+1,start+2*i);
        }

        int[] visible=new int[points.Length];
        for(int i=0;i<points.Length;i++){
            if(i==LowB || i==LowC)continue;
            var p=points[i];float h=p.Y-(stone?points[A].Y:LevelDesign.MeadowBed(p));
            float shade=78+29*h/Height+7*(float)Math.Sin(.007*p.X);
            visible[i]=stone?top.Vertex(p,new V(.6f+p.X/792,-p.Z/770,0),new V(shade,shade-14,shade-19)):
                top.Vertex(p,new V(8+p.X/730,12-p.Z/660,0),new V(shade,shade,shade-3));
        }
        for(int k=0;k<surface.Length;k+=3)
            top.Face(visible[surface[k]],visible[surface[k+1]],visible[surface[k+2]]);
    }
}
}
