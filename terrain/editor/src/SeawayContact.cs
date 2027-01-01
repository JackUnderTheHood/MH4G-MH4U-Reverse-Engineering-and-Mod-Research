using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class SeawayRoom {
    // Several MOD strips use a different diagonal or omit an interior
    // collision vertex. Matching only the shared corners creates a spur
    // midway along a diagonal. Use the vertices of each projected
    // intersection as linear constraints on the free approach heights.
    sealed class Join {
        public readonly int[] Node;
        readonly double[] weight;
        readonly double norm,limit;
        public Join(Tri a,Tri b,ContactPolygon.Point p,bool[] free) {
            Node=new[]{a.A,a.B,a.C,b.A,b.B,b.C};
            weight=new[]{1-p.B-p.C,p.B,p.C,p.V+p.W-1,-p.V,-p.W};
            for(int i=0;i<Node.Length;i++){
                for(int j=0;j<i;j++)if(Node[j]==Node[i]){weight[j]+=weight[i];weight[i]=0;break;}
            }
            for(int j=0;j<Node.Length;j++)if(free[Node[j]])norm+=weight[j]*weight[j];
            limit=Math.Max(4.5,Math.Abs(p.Gap)*.8+1);
        }
        public bool Active {get{return norm>.03;}}
        public double Project(double[] y,bool[] permitted){
            double d=0,den=0;
            for(int k=0;k<Node.Length;k++){
                d+=weight[k]*y[Node[k]];
                if(permitted[Node[k]])den+=weight[k]*weight[k];
            }
            if(Math.Abs(d)<=limit || den<.02)return 0;
            double excess=d-Math.Sign(d)*limit;
            for(int j=0;j<Node.Length;j++)if(permitted[Node[j]])y[Node[j]]-=excess*weight[j]/den;
            return Math.Abs(excess);
        }
    }
    List<Join> Contacts(int[] live,bool[] free){
        var p=Ground.Original;var indices=new Dictionary<V,int>();
        foreach(int i in live)indices[p[i]]=i;
        var clip=new ContactPolygon();var checks=new List<Join>();
        foreach(var visual in Model.Faces){
            if(!Receiver(Number,visual.Part) || visual.Cross(Model.Original).Unit.Y<.57)continue;
            int i,j,k;
            if(!indices.TryGetValue(Model.Original[visual.A],out i) || !indices.TryGetValue(Model.Original[visual.B],out j) ||
                !indices.TryGetValue(Model.Original[visual.C],out k))continue;
            var a=new Tri(i,j,k,0);var low=a.Low(p);var high=a.High(p);
            if(Floor.Faces.Any(t=>SameCorners(t,a)))continue;
            foreach(var b in Floor.Faces){
                var c=b.Low(p);var d=b.High(p);
                if(c.X>high.X || c.Z>high.Z || d.X<low.X || d.Z<low.Z)continue;
                int count=clip.Collect(a,p,b,p,1000);
                if(count<3 || clip.ProjectedArea(count,a,p)<.05)continue;
                for(int v=0;v<count;v++){
                    if(Math.Abs(clip[v].Gap)>50)continue;
                    var bound=new Join(a,b,clip[v],free);
                    if(bound.Active)checks.Add(bound);
                }
            }
        }
        return checks;
    }
    void FinishJoins(List<Join> joins,bool[] free,int[] live) {
        // Ordering the stacked strips can move the corners again. Finish
        // on the common floor only, outside every taper, lip and underside.
        bool[] permitted=(bool[])free.Clone();
        for(int i=0;i<Ground.Faces.Length;i++)if(Attribute(Ground,i)!=0)
            for(int j=0;j<3;j++)permitted[Ground.Faces[i][j]]=false;
        var y=Ground.Points.Select(v=>(double)v.Y-Datum).ToArray();
        for(int pass=0;pass<20;pass++){
            double gap=0;
            foreach(var join in joins)gap=Math.Max(gap,join.Project(y,permitted));
            foreach(int i in live)if(permitted[i])y[i]=Math.Max(0,y[i]);
            if(gap<.00001)break;
        }
        foreach(int i in live)if(permitted[i])Ground.Points[i].Y=Datum+(float)y[i];
    }
    static bool SameCorners(Tri a,Tri b){
        for(int j=0;j<3;j++)if(a[j]!=b.A && a[j]!=b.B && a[j]!=b.C)return false;
        return true;
    }

    void EaseSurface(Dictionary<V,float> changes) {
        // A coarse skin sometimes spans two sides of an old slope even
        // when every underlying corner is now level. Preserve the first
        // few units of surface relief. Exclude boulders, vertical faces,
        // wall bindings and all ledge slopes from this adjustment.
        var m=Model;
        var supported=new HashSet<V>();var exclude=new HashSet<V>();
        foreach(var face in m.Faces){
            if(!Receiver(Number,face.Part))continue;
            V normal=face.Cross(m.Original);
            if(normal.Length<1)continue;
            float up=normal.Unit.Y;
            for(int k=0;k<3;k++){
                V p=m.Original[face[k]];
                if(up>.58f)supported.Add(p);
                if(Math.Abs(up)<.37f)exclude.Add(p);
            }
        }
        if(Number==9){
            // Two welded corners below the walking side of the south
            // crevice are also shared with its steep sides. Lift their
            // upper edge without pulling up the deep faces behind it.
            foreach(int i in new[]{402,404}){
                V edge=m.Original[i];var r=SampleAt(edge);
                Bin.Check(supported.Contains(edge) && exclude.Contains(edge) && !changes.ContainsKey(edge) &&
                    Math.Abs(r.Y+r.Shift-Datum)<.01 && edge.Y-r.Y< -50 && edge.Y-r.Y> -62,
                    "Unrecognized south crevice");
                changes[edge]=Datum+.38f*(edge.Y-r.Y);
            }
        }
        foreach(V p in supported){
            if(exclude.Contains(p) || changes.ContainsKey(p))continue;
            var r=SampleAt(p);
            float shift=Math.Abs(r.Shift),residual=p.Y-r.Y;
            float amount=Math.Abs(residual);
            if(r.Outside>.01 || shift<=60 || amount<7 || amount>=88)continue;
            var f=Floor.Faces[r.Face];
            if(Math.Abs(f.Low(Floor.Points).Y-Datum)>.01 || Math.Abs(f.High(Floor.Points).Y-Datum)>.01)continue;
            float strength=.87f*Fade((shift-60)/150)*Fade((88-amount)/27);
            changes[p]=Datum+residual-Math.Sign(residual)*strength*(amount-7);
        }
    }
    // Area 09 group 6 includes a snow cap which skips a steep crease of
    // the ground. Where the return is now flat, interpolate its relief
    // from the nearby supported vertices. Leave walls and rocks alone.
    void FitSnowCap(Dictionary<V,float> changes){
        if(Number!=9)return;
        var m=Model;var part=m.Groups[6];
        bool adjusted=false;
        var neighbors=new Dictionary<int,SortedSet<int>>();
        foreach(var t in m.Faces){
            if(t.Part!=6 || t.Cross(m.Original).Unit.Y<.45)continue;
            for(int j=0;j<3;j++){
                if(!neighbors.ContainsKey(t[j]))neighbors.Add(t[j],new SortedSet<int>());
                neighbors[t[j]].Add(t[(j+1)%3]);neighbors[t[j]].Add(t[(j+2)%3]);
            }
        }
        foreach(var pair in neighbors){
            var p=m.Original[pair.Key];
            if(changes.ContainsKey(p) || pair.Value.Count<4)continue;
            var s=SampleAt(p);float dy=p.Y-s.Y;
            if(dy<56 || dy>145 || s.Outside>0 || Math.Abs(s.Y+s.Shift-Datum)>.1)continue;
            var linked=pair.Value.Select(i=>m.Original[i]).Where(a=>p.DistanceXZ(a)<280).ToArray();
            var residual=new List<float>();
            foreach(var a in linked){
                var b=SampleAt(a);
                if(b.Outside==0 && Math.Abs(a.Y-b.Y)<28 && Math.Abs(b.Y+b.Shift-Datum)<.1)
                    residual.Add(a.Y-b.Y);
            }
            if(residual.Count<4 || residual.Count<linked.Length*.8)continue;
            residual.Sort();
            changes[p]=Datum+residual[residual.Count/2];
            if(pair.Key==1833)adjusted=true;
        }
        Bin.Check(adjusted && part.Start<=1833 && part.Start+part.Count>1833,"Lost snow cap at the 09 approach");
    }
}
}

