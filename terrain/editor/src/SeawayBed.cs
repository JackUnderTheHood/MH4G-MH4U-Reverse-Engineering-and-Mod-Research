using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class SeawayRoom {
    // Positive-area g00 faces with attributes 0 and 4 form the playable
    // surface here. The overlapping 7B and FE strips are separate layers.
    // Dijkstra distance must never shortcut through one of those strips.
    sealed class Grade {
        public int[] Id;
        public double[,] D=new double[12,3];
        public double Limit;
        public Grade(Tri t,V[] p,bool[] free,double[] y,double cap){
            Id=new[]{t.A,t.B,t.C};Limit=cap;
            for(int k=0;k<3;k++){
                int a=Id[k],b=Id[(k+1)%3];
                if(!free[a] && !free[b])Limit=Math.Max(Limit,.039+Math.Abs(y[a]-y[b])/p[a].DistanceXZ(p[b]));
            }
            var u=p[t.B]-p[t.A];var v=p[t.C]-p[t.A];
            double det=(double)u.X*v.Z-(double)v.X*u.Z;
            Bin.Check(det<0,"Inverted Seaway support");
            for(int k=0;k<12;k++){
                double x=Math.Cos(k*Math.PI/12),z=Math.Sin(k*Math.PI/12);
                D[k,1]=(x*v.Z-z*v.X)/det;D[k,2]=(z*u.X-x*u.Z)/det;D[k,0]=-D[k,1]-D[k,2];
            }
        }
        // Bound directional derivatives without relaxing a matched lip pair.
        public double Project(double[] h,bool[] free){
            double high=0;int side=0;
            for(int k=0;k<12;k++){
                double d=D[k,0]*h[Id[0]]+D[k,1]*h[Id[1]]+D[k,2]*h[Id[2]];
                if(Math.Abs(d)>Math.Abs(high)){side=k;high=d;}
            }
            double excess=Math.Abs(high)-Limit;
            if(excess<.0000005)return 0;
            double norm=0;
            for(int j=0;j<3;j++)if(free[Id[j]])norm+=D[side,j]*D[side,j];
            Bin.Check(norm>1e-15,"Unresolved ledge grade");
            for(int j=0;j<3;j++)if(free[Id[j]])h[Id[j]]-=excess*Math.Sign(high)*D[side,j]/norm;
            return excess;
        }
    }

    void SolveBed(){
        V[] p=Ground.Original,q=Ground.Points;
        var graph=p.Select(v=>new SortedSet<int>()).ToArray();
        foreach(var t in Floor.Faces)for(int k=0;k<3;k++){
            int a=t[k],b=t[(k+1)%3];graph[a].Add(b);graph[b].Add(a);
        }
        var live=Enumerable.Range(0,p.Length).Where(i=>graph[i].Count>0).ToArray();
        var fixedEdge=new bool[p.Length];var y=new double[p.Length];
        // One pair on the 09 bend has a 0.10-unit seam in XZ. A full
        // unit tolerance would merge distinct stations on the inner turn.
        foreach(int i in live)foreach(int j in live)if(p[j].Y>p[i].Y+1 && p[i].DistanceXZ(p[j])<.2f){
            Bin.Check(!fixedEdge[i] && !fixedEdge[j],"Ambiguous ledge pair");
            Pairs.Add(new[]{i,j});fixedEdge[i]=fixedEdge[j]=true;y[j]=p[j].Y-p[i].Y;
        }
        var side=World.Layers["w00"];
        for(int f=0;f<side.Faces.Length;f++){
            int attr=Attribute(side,f);
            if(attr!=4 && attr!=6)continue;
            for(int j=0;j<3;j++){
                V station=side.Original[side.Faces[f][j]];
                foreach(int i in live)if(p[i].DistanceXZ(station)<.2f)fixedEdge[i]=true;
            }
        }
        Bin.Check(Pairs.Count==(Number==3?16:26) && fixedEdge.Count(b=>b)==(Number==3?40:53),
            "Unknown Seaway step arrangement");
        const double reach=610;
        bool[] free=new bool[p.Length];
        foreach(var pair in Pairs){
            int start=pair[1];
            var queue=new SortedSet<Tuple<double,int>>();
            var done=new bool[p.Length];
            queue.Add(Tuple.Create(0d,start));
            while(queue.Count>0){
                var next=queue.Min;queue.Remove(next);
                int k=next.Item2;double d=next.Item1;
                if(d>=reach || done[k] || (k!=start && fixedEdge[k]))continue;
                done[k]=true;
                if(k!=start){free[k]=true;y[k]=Math.Max(y[k],y[start]*(1-d/reach));}
                foreach(int j in graph[k])if(!done[j])queue.Add(Tuple.Create(d+p[k].DistanceXZ(p[j]),j));
            }
        }
        // These short end triangles connect directly to the side wall.
        // Ease out the last rise without changing the drop between decks.
        if(Number==3){
            y[12]=29;
            // Share the correction across the opposite diagonal behind the east lip.
            free[111]=true;
            foreach(var gate in Gates.Where(g=>g.Arrival))foreach(int f in gate.Faces){
                var tri=Ground.Faces[f];
                for(int j=0;j<3;j++){free[tri[j]]=false;y[tri[j]]=0;}
            }
        }
        else {
            free[3]=false;y[3]=74;
            // The original lower walk-in ramp crosses the front strip.
            // Retain its rise through the bend, including the gap to the
            // lower approach under the two middle high stations.
            y[0]=210;y[1]=226;y[2]=93;
            free[0]=free[1]=free[2]=false;
            foreach(int j in live)if(j>2 && j!=3 && !fixedEdge[j] &&
                Math.Min(p[j].DistanceXZ(p[0]),p[j].DistanceXZ(p[1]))<730)free[j]=true;
            foreach(int i in new[]{565,566,567,574,582})free[i]=true;
            // The visual return spans this extra ground vertex on the bend.
            free[455]=true;
            // The long surface triangles cross this station without a joint.
            y[589]=78;free[589]=false;
        }
        // Keep the full walk to each SIS mouth level. An arrival near
        // the back of a ledge can cross another triangle within one step.
        foreach(var gate in Gates.Where(g=>!g.Arrival && (Number==9 || g.Peer>2))){
            var path=new SeawayPassage(this,gate);
            for(int index=0;index<=64;index++){
                float t=index/64f;
                V point=path.Threshold+path.Direction*((170+path.Run)*t-path.Run);
                V weights;int face=Floor.Support(point,25000,out weights);
                Bin.Check(face>=0,"Missing approach triangle");
                for(int k=0;k<3;k++){
                    int node=Floor.Faces[face][k];
                    Bin.Check(!fixedEdge[node] || y[node]<.001,"Gate touches a high step");
                    free[node]=false;y[node]=0;
                }
            }
        }
        var desired=(double[])y.Clone();
        var joins=Contacts(live,free);
        var limits=new List<Grade>();
        foreach(int f in SupportFaces){
            var t=Ground.Faces[f];
            if(free[t.A] || free[t.B] || free[t.C])
                limits.Add(new Grade(t,p,free,y,Number==9 && f==960?.72:
                    Number==9 && p[t.A].DistanceXZ(p[1])<800?.48:.397));
        }
        for(int pass=0;;pass++){
            Bin.Check(pass<2400,"Unresolved Frozen Seaway approach slope");
            if(pass<26)foreach(int i in live)if(free[i])y[i]+=.11*(desired[i]-y[i]);
            double high=0;
            foreach(var join in joins)high=Math.Max(high,join.Project(y,free));
            foreach(var limit in limits)high=Math.Max(high,limit.Project(y,free));
            foreach(int i in live)y[i]=Math.Max(y[i],0);
            if(pass>=26 && high<.000001)break;
        }
        foreach(int i in live)q[i].Y=Datum+(float)y[i];
        if(Number==3){
            // Use both actual cliff rims, not the lower safety plane.
            foreach(int peer in new[]{1,2}){
                V gate=Gates.Single(g=>!g.Arrival && g.Peer==peer).Position;
                int rim=live.Where(i=>AtDrop(p[i],peer)).OrderBy(i=>peer==1?Math.Abs(p[i].X-gate.X):Math.Abs(p[i].Z-gate.Z)).First();
                DropRims.Add(peer,rim);
                Drops.Add(peer,q[rim].Y-p[rim].Y);
            }
        }
        for(int i=0;i<p.Length;i++)if(graph[i].Count==0){
            if(p[i].Y==VoidY){
                if(Number==3)q[i].Y+=DropShift(p[i].Z);
                continue;
            }
            // Retain the independent lower strip, including the depth of
            // the FE underside. These vertices do not belong to the lid.
            float dz=Bed(p[i],true)-Bed(p[i],false);
            q[i].Y+=dz;
            if(Number==9 && i==222)q[i].Y=Math.Max(q[i].Y,Datum-86);
        }
        OrderStrips(fixedEdge);
        FinishJoins(joins,free,live);
        foreach(int f in SupportFaces){
            Tri face=Ground.Faces[f];
            Bin.Check(face.Cross(q).Unit.Y>.785f,"Unexpected ledge return angle on "+f);
        }
        foreach(var pair in Pairs){
            int i=pair[0],j=pair[1];
            Bin.Check(Math.Abs((q[j].Y-q[i].Y)-(p[j].Y-p[i].Y))<.001,"Lost a native step");
        }
    }
    float DropShift(float z){return Drops[2]+(Drops[1]-Drops[2])*Fade((z-1800)/5600);}
    bool AtDrop(V p,int peer){
        Collision w=World.Layers["w00"];
        if((p.Z>5000)!=(peer==1))return false;
        for(int i=0;i<w.Faces.Length;i++)if(Attribute(w,i)==125)
            for(int j=0;j<3;j++)if((p-w.Original[w.Faces[i][j]]).Length<.1)return true;
        return false;
    }
}
}
