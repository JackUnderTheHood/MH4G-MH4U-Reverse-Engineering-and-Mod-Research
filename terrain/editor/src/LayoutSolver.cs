using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// Every projected height is affine in a handful of vertex heights. A row
// bounds their combined displacement. Fixed and coincident nodes are folded
// before solving. No mesh is projected onto a single global height map.
sealed partial class LayoutSolver {
    sealed class Row {
        public int[] I;
        public double[] W,C;
        public double Low,High,Scale,Target;
        public string Kind;
        public double Error(double[] x) {
            double sum=0;
            for(int j=0;j<I.Length;j++)sum+=x[I[j]]*W[j];
            return sum<Low?sum-Low:sum>High?sum-High:0;
        }
        public double Project(double[] x,double rate=1.22) {
            double err=Error(x);
            if(err==0)return 0;
            for(int j=0;j<I.Length;j++)x[I[j]]-=rate*err*C[j];
            return Math.Abs(err);
        }
    }
    readonly List<Row> rows=new List<Row>();
    readonly int[] idx=new int[8];
    readonly double[] co=new double[8];
    int n;
    readonly FieldLayout plan;
    readonly LayoutNode[] nodes;
    readonly double[] x,weight;
    public int Count {get{return rows.Count;}}
    public double Residual;
    public string Dominant;
    public int Passes;
    void Add(int id,double w) {
        if(nodes[id].Locked || Math.Abs(w)<1e-10)return;
        for(int i=0;i<n;i++)if(idx[i]==id){co[i]+=w;return;}
        idx[n]=id;co[n++]=w;
    }
    void Add(LayoutLayer layer,Tri t,double a,double b,double c) {
        Add(layer.Ids[t.A],a);Add(layer.Ids[t.B],b);Add(layer.Ids[t.C],c);
    }
    void Store(double lo,double hi,string kind) {
        int k=0;double sq=0,reach=0;
        for(int i=0;i<n;i++) {
            if(Math.Abs(co[i])<1e-9)continue;
            idx[k]=idx[i];co[k++]=co[i];
            sq+=co[i]*co[i]*weight[idx[i]];reach+=Math.Abs(co[i])*(basinFit?18000:1000);
        }
        n=0;
        if(k==0 || (reach<hi && -reach>lo))return;
        Bin.Check(lo<=.00001 && hi>=-.00001,"Unreachable row "+kind);
        var row=new Row{Low=Math.Min(0,lo),High=Math.Max(0,hi),I=new int[k],W=new double[k],C=new double[k],Kind=kind};
        double scale=1/Math.Sqrt(sq);
        row.Low*=scale;row.High*=scale;row.Scale=scale;
        for(int i=0;i<k;i++){row.I[i]=idx[i];row.W[i]=co[i]*scale;row.C[i]=row.W[i]*weight[idx[i]];}
        rows.Add(row);
    }
    bool Active(LayoutLayer l,Tri t) {
        return !nodes[l.Ids[t.A]].Locked || !nodes[l.Ids[t.B]].Locked || !nodes[l.Ids[t.C]].Locked;
    }
    readonly List<Row> gradeGoal=new List<Row>();

    // The cross product is affine under vertical displacement. Bound its
    // projection in a cone around the original normal, even on vertical rock,
    // back faces, props and camera surfaces. Keep nonzero projected area.
    void Orient(LayoutLayer l,Tri t,V[] p) {
        var normal=t.Cross(p);float mag=normal.Length;
        if(mag<.001f)return;
        var n=normal.Unit;
        var u=n.Cross(Math.Abs(n.Y)<.8f?new V(0,1,0):new V(1,0,0)).Unit;
        var v=n.Cross(u);
        var a=p[t.A];var b=p[t.B];var c=p[t.C];
        var ax=new V(b.Z-c.Z,0,c.X-b.X);
        var bx=new V(c.Z-a.Z,0,a.X-c.X);
        var cx=new V(a.Z-b.Z,0,b.X-a.X);
        for(int i=0;i<7;i++){
            float angle=(float)(i*Math.PI/3);
            V r=i==6?n:n+(u*(float)Math.Cos(angle)+v*(float)Math.Sin(angle))*1.06f;
            Add(l,t,r.Dot(ax),r.Dot(bx),r.Dot(cx));
            Store(-(i==6?.84:.98)*mag,double.PositiveInfinity,"normal");
        }
    }

    void Gradients(LayoutLayer l) {
        bool ground=l==plan.Ground, model=l.Mesh is Model;
        bool court=ground && plan.Number==4;
        double goal=court?.045:.048;
        var set=new HashSet<long>();
        var p=l.Original;
        for(int f=0;f<l.Faces.Length;f++){ var t=l.Faces[f];
            if(!Active(l,t))continue;
            Orient(l,t,p);
            for(int j=0;j<3;j++) {
                int a=t[j],b=t[(j+1)%3],ia=l.Ids[a],ib=l.Ids[b];
                if(ia==ib || !set.Add(((long)Math.Min(ia,ib)<<32)+(uint)Math.Max(ia,ib)))continue;
                double len=(p[a]-p[b]).Length;
                double flat=p[a].DistanceXZ(p[b]);
                double amount=(ground?1.02:model?.73:.8)*len;
                if(flat<.1)amount=Math.Min(amount,.63*len);
                Add(ia,1);Add(ib,-1);Store(-amount,amount,"span"+l.Name);
            }
            var grad=Gradient.Of(t,p);
            if(grad.Area<.0001 || (ground && Excluded(l,f)))continue;
            double slope=Math.Sqrt(grad.SlopeX*grad.SlopeX+grad.SlopeZ*grad.SlopeZ);
            if(slope>(ground?1.6:model?.4:.65))continue;
            double cap=Math.Max(court?.152:ground?.154:model?.82:.56,slope+(court?.008:ground?.012:.035));
            int steps=ground?6:3;
            for(int i=0;i<steps;i++) {
                double dx=Math.Cos(Math.PI*i/steps),dz=Math.Sin(Math.PI*i/steps);
                double before=grad.SlopeX*dx+grad.SlopeZ*dz;
                var a=grad.X*(float)dx+grad.Z*(float)dz;
                Add(l,t,a.X,a.Y,a.Z);
                if(ground && grad.Area>200 && slope<1.47 && i%3==0) {
                    int size=rows.Count;
                    Store(-goal,goal,"target");
                    if(rows.Count>size){
                        var r=rows[size];r.Low-=before*r.Scale;r.High-=before*r.Scale;
                        r.Target=Math.Min(1.0,Math.Sqrt(grad.Area)/150);
                        if(plan.Number==4) {
                            V mid=(p[t.A]+p[t.B]+p[t.C])*(1f/3);
                            if((mid.Z>-925 && mid.Z<2450 && mid.X>=-4900 && mid.X<5000) ||
                               (mid.X>2200 && mid.X<5700 && mid.Z> -4100 && mid.Z< -1730))r.Target*=1.48;
                            else r.Target*=.6;
                        }
                        gradeGoal.Add(r);
                        rows.RemoveAt(size);
                    }
                    Add(l,t,a.X,a.Y,a.Z);
                }
                double change=ground?1.2:1.45;
                Store(Math.Max(-change,-cap-before),Math.Min(change,cap-before),"grade"+l.Name);
            }
        }
    }
    static bool Excluded(LayoutLayer l,int i){
        Collision c=(Collision)l.Mesh;return c.Bytes[FieldLayout.Attribute(c,i)+9]==32;
    }
    void Compare(LayoutLayer a,LayoutLayer b,double band,double drift,bool order,bool ford=false) {
        var p=a.Original;var q=b.Original;
        var poly=new ContactPolygon();
        bool self=a==b;
        string label=a.Name+"/"+b.Name;
        V[] lo=b.Faces.Select(t=>t.Low(q)).ToArray(),hi=b.Faces.Select(t=>t.High(q)).ToArray();
        bool[] active=b.Faces.Select(t=>Active(b,t)).ToArray();
        for(int i=0;i<a.Faces.Length;i++) {
            if(a==plan.Ground && !order && Excluded(a,i))continue;
            var t=a.Faces[i];bool changes=Active(a,t);
            if(ford){
                if(t.Low(p).Z> -2020 || t.High(p).X<360 || t.Low(p).X>2450)continue;
                int slot=FieldLayout.Slot((Collision)a.Mesh,i);
                if(slot==3 || slot==37)continue;
            }
            V c=t.Low(p),d=t.High(p);
            for(int j=self?i+1:0;j<b.Faces.Length;j++) {
                if(!changes && !active[j])continue;
                if(lo[j].X>d.X || hi[j].X<c.X || lo[j].Z>d.Z || hi[j].Z<c.Z ||
                   lo[j].Y>d.Y+(basinFit?6000:2200) || hi[j].Y<c.Y-(basinFit?6000:2200))continue;
                var u=b.Faces[j];
                if(ford && u.Part!=3 && u.Part!=43 && u.Part!=47 && u.Part!=68)continue;
                // The lower side of the ford includes reversed material
                // passes. Compare its footprint to the upper rock too.
                if(ford && u.Cross(q).Y<0)u=new Tri(u.B,u.A,u.C,u.Part);
                int count=poly.Collect(t,p,u,q,basinFit && !order?band:double.PositiveInfinity);
                if(count<3 || poly.ProjectedArea(count,t,p)<1e-6)continue;
                double low=double.PositiveInfinity,high=double.NegativeInfinity;
                for(int k=0;k<count;k++){low=Math.Min(low,poly[k].Gap);high=Math.Max(high,poly[k].Gap);}
                bool crossing=low<-.001 && high>.001;
                for(int k=0;k<count;k++) {
                    var s=poly[k];double gap=s.Gap;
                    double limit=drift+Math.Max(0,Math.Abs(gap)-band)*.62;
                    double from=-limit,to=limit;
                    if(basinFit && !order){
                        from=-Math.Max(drift,-gap+.5)-gap;
                        to=ford?double.PositiveInfinity:Math.Max(drift,gap+.5)-gap;
                    }
                    if(order) {
                        double room=Math.Max(0,Math.Abs(gap)-Math.Min(Math.Abs(gap)*.33,120));
                        if(self && a==plan.Ground && (!basinFit || t.Part!=u.Part) && Math.Abs(gap)>130)room=Math.Min(room,
                            Math.Max(Math.Abs(gap)*.08,Math.Abs(gap)-425));
                        bool bedding=basinFit && (self || b==plan.Camera) && Bin.I(a.Mesh.Bytes,72+72*t.Part+68)==0 &&
                            Bin.I(b.Mesh.Bytes,72+72*u.Part+68)==0;
                        if(bedding)room=Math.Abs(gap)*.99;
                        if((self && crossing && !bedding) || Math.Abs(gap)<.002){from=-.0001;to=.0001;}
                        else if(gap>0)from=Math.Max(-room,from);
                        else if(gap<0)to=Math.Min(room,to);
                        else if(self)from=to=0;
                    }
                    Add(a,t,1-s.B-s.C,s.B,s.C);Add(b,u,s.V+s.W-1,-s.V,-s.W);
                    Store(from,to,label);
                }
                if((basinFit && !order) || self || (low>=-band && high<=band) || low>band || high< -band)continue;
                count=poly.Collect(t,p,u,q,band);
                for(int k=0;k<count;k++) {
                    var s=poly[k];if(Math.Abs(Math.Abs(s.Gap)-band)>.0001)continue;
                    Add(a,t,1-s.B-s.C,s.B,s.C);Add(b,u,s.V+s.W-1,-s.V,-s.W);
                    Store(-drift,drift,label);
                }
            }
        }
    }
    void WallTies(LayoutLayer wall,LayoutLayer floor) {
        var g=floor.Mesh;
        for(int k=0;k<wall.Original.Length;k++) {
            V q=wall.Original[k];
            V wt;int id=g.Support(q,250,out wt);
            if(id<0)continue;
            var t=g.Faces[id];
            double diff=t.Y(g.Original,wt)-q.Y,room=Math.Max(2,Math.Abs(diff)*.25);
            Add(floor,t,wt.X,wt.Y,wt.Z);Add(wall.Ids[k],-1);
            Store(-room,room,"wall");
        }
    }

    void Attach(LayoutLayer l){
        var floor=plan.Ground;
        foreach(int id in l.Ids.Distinct()){
            if(nodes[id].Locked || weight[id]==1)continue;
            V q=nodes[id].Point,w;
            int j=floor.Mesh.Support(q,920,out w);
            if(j<0 || Excluded(floor,j))continue;
            var t=floor.Faces[j];
            double gap=Math.Abs(t.Y(floor.Original,w)-q.Y);
            if(gap>0 && l==plan.Camera && gap>120)continue;
            var wt=w;
            double d=wt.X*x[floor.Ids[t.A]]+wt.Y*x[floor.Ids[t.B]]+wt.Z*x[floor.Ids[t.C]];
            double k=1-.7*Math.Max(0,(gap-160)/760);
            x[id]=d*k;
            if(l!=plan.Shell && l!=plan.Camera){
                double amount=6+Math.Pow(gap/30,1.4)*4;
                if(gap>170)continue;
                Add(floor,t,w.X,w.Y,w.Z);
                Add(id,-1);Store(-amount,amount,"attachment");
            }
        }
    }

    // A vertex meeting the middle of a longer edge must follow that
    // edge's interpolated movement. This includes material boundaries.
    void SeamTies(LayoutLayer l) {
        var p=l.Original;
        var order=Enumerable.Range(0,p.Length).OrderBy(i=>p[i].X).ToArray();
        var seen=new HashSet<long>();
        foreach(var t in l.Faces)for(int j=0;j<3;j++){
            int a=t[j],b=t[(j+1)%3],ia=l.Ids[a],ib=l.Ids[b];
            if(ia==ib || !seen.Add(((long)Math.Min(a,b)<<32)|(uint)Math.Max(a,b)))continue;
            V vector=p[b]-p[a];double sq=vector.Dot(vector);
            if(sq<100 || sq>400000000)continue;
            var low=V.Min(p[a],p[b]);var high=V.Max(p[a],p[b]);
            if(low.X>9600 || high.X< -9600 || low.Z>9600 || high.Z< -9600)continue;
            int start=0,end=order.Length;
            while(start<end) {
                int mid=(start+end)/2;
                if(p[order[mid]].X<low.X-4)start=mid+1;else end=mid;
            }
            for(int k=start;k<order.Length;k++){
                int i=order[k];var q=p[i];
                if(q.X>high.X+4)break;
                if(q.Y<low.Y-4 || q.Y>high.Y+4 || q.Z<low.Z-4 || q.Z>high.Z+4)continue;
                int key=l.Ids[i];if(key==ia || key==ib)continue;
                double f=vector.Dot(q-p[a])/sq;
                if(f<=0 || f>=1)continue;
                float gap=(q-p[a]-vector*(float)f).Length;
                if(gap>4)continue;
                double limit=.035+.23*gap;
                Add(key,1);Add(ia,f-1);Add(ib,-f);Store(-limit,limit,"joint");
            }
        }
    }

    void Bounds() {
        foreach(var v in nodes) {
            Add(v.Index,1);
            Store(v.Lower,v.Upper,"range");
        }
    }
    public LayoutSolver(FieldLayout layout) {
        plan=layout;nodes=plan.Nodes.ToArray();
        x=new double[nodes.Length];
        foreach(var node in nodes)if(!node.Locked)x[node.Index]=Math.Max(node.Lower,Math.Min(node.Upper,plan.Goal(node.Point)));
        var g=plan.Ground;var m=plan.Surface;var c=plan.Camera;var h=plan.Shell;
        weight=nodes.Select(v=>8.0).ToArray();
        foreach(var id in h.Ids)weight[id]=3;
        foreach(var id in g.Ids)weight[id]=1;
        foreach(var v in nodes)if(weight[v.Index]!=1)x[v.Index]=0;
        foreach(var l in plan.Layers)if(l!=g)Attach(l);
        foreach(var l in plan.Layers)Gradients(l);
        foreach(var layer in plan.Models)SeamTies(layer);
        Compare(g,g,0,900,true);
        Compare(h,h,0,900,true);
        Compare(g,m,45,9.5,false);
        Compare(g,h,150,59,false);
        Compare(g,c,160,135,true);
        Compare(h,c,160,90,true);
        Compare(m,c,160,90,true);
        WallTies(plan.Walls,g);WallTies(plan.WallShell,h);
        ProtectFolds();Bounds();
    }
    void SolveCore(int count,bool refine) {
        // Project the preferred grade and the original mesh constraints.
        // Once the objective is removed, revisit the full set after every
        // 28 active sweeps. Restart bounded momentum on slow intersections.
        var all=rows.ToArray();
        var active=new List<Row>();int cycle=28;var ideal=(double[])x.Clone();var last=new double[x.Length];int restart=476;
        for(int pass=0;pass<count;pass++) {
            double worst=0;
            if(refine && pass<456){
                double rate=(plan.Number==4?.45:.48)*(1-pass/456.0);
                foreach(var r in lowGrade)r.Project(x,rate);
            }
            if(!refine && pass<456) {
                double bias=.021*Math.Pow(1-pass/456.0,2);
                for(int j=0;j<x.Length;j++)x[j]+=bias/weight[j]*(ideal[j]-x[j]);
                foreach(var r in gradeGoal)r.Project(x,bias*28*r.Target);
            }
            if(pass%cycle==0 && pass>=456) {
                if(pass>restart+4480)restart=pass;
                for(int j=0;j<x.Length;j++){
                    double v=x[j];
                    if(pass>restart)x[j]+= Math.Min(.974, .85+(pass-restart)/9700.0)*(x[j]-last[j]);
                    last[j]=v;
                }
            }
            if(pass%cycle==0 || pass<(refine?85:240)) {
                active.Clear();
                foreach(var r in all) {
                    double amt=r.Project(x);
                    if(amt>.0000005 || (pass>=456 && amt>0))active.Add(r);
                    if(amt>worst){worst=amt;Dominant=r.Kind;}
                }
            }else{
                foreach(var r in active) {
                    double amt=r.Project(x);
                    if(amt>worst){worst=amt;Dominant=r.Kind;}
                }
            }
            Passes++;Residual=worst;
            if(pass>=456 && pass%cycle==0 && worst<.00018)break;
        }
        foreach(var v in nodes)x[v.Index]=v.Locked?0:Math.Max(v.Lower,Math.Min(v.Upper,x[v.Index]));
        plan.Solution=x;
        plan.Position(1);
    }
}
}
