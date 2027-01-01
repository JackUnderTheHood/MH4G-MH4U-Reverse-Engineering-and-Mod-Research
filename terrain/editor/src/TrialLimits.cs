using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// Preview only. Cache samples over all qualified sites. First clip only the
// contributing motions, then re-evaluate the resulting float geometry.
// The export path always remeasures and re-encodes the full original meshes.
sealed class TrialLimits {
    sealed class Projection {
        public V[] Points;
        readonly Mesh mesh;
        readonly Binding[] links;
        readonly HeightSample[] samples,camCorners;
        readonly int[] ids;
        public readonly int[] Faces;
        public Projection(Collision ground,Mesh other,float cutoff,Binding[] transfer,Func<Tri,bool> affected,Mesh cam,
                          MotionLimits motion,string name,float tolerance) {
            mesh=other;
            links=transfer;
            Points=other.Original.ToArray();
            bool[] moving=links.Select(x=>x.Face>=0 && affected(ground.Faces[x.Face])).ToArray();
            ids=Enumerable.Range(0,moving.Length).Where(i=>moving[i]).ToArray();
            Func<Tri,bool> include=t=>moving[t.A] || moving[t.B] || moving[t.C];
            camCorners=CamOverlap.Collect(other,cam,include);
            Faces=Enumerable.Range(0,other.Faces.Length).Where(i=>include(other.Faces[i])).ToArray();
            var all=new List<HeightSample>();
            Comparison.Measure(ground,other,cutoff,all,affected,include);
            samples=all.ToArray();
            motion.Camera(camCorners,transfer,name+" / cam corner");
            foreach(var sample in samples)motion.Drift(sample,transfer,tolerance,name+" drift");
        }
        public bool Fits(Collision ground,V[] p,float limit) {
            foreach(int i in ids)Points[i].Y=mesh.Original[i].Y+links[i].Delta(ground,p);
            foreach(var test in samples)if(test.Error(p,Points)>limit)return false;
            return true;
        }
        public bool FitsCam(V[] cam) {return CamOverlap.Fits(camCorners,Points,cam);}
    }
    readonly Scene world;
    readonly int[] ids,faces;
    readonly float[] camera;
    readonly HeightSample[] visualAtVertex,camCorners;
    readonly Mesh cam;
    readonly V[] proposed;
    readonly Projection model,shell;
    readonly LayerOrder groundOrder,shellOrder;
    readonly MotionLimits motion;
    internal MotionLimits Constraints {get{return motion;}}

    public TrialLimits(Scene w) {
        world=w;
        var g=w.Ground;
        var local=Enumerable.Range(0,g.Original.Length).Select(i=>w.Rules.Allowed(i) && !w.Border[i]).ToArray();
        motion=new MotionLimits(g,local,w.Rules);
        foreach(var link in w.FixedContacts)motion.Pinned(link);
        ids=Enumerable.Range(0,local.Length).Where(i=>local[i]).ToArray();
        Func<Tri,bool> affected=t=>local[t.A] || local[t.B] || local[t.C];
        faces=Enumerable.Range(0,g.Faces.Length).Where(i=>affected(g.Faces[i])).ToArray();
        proposed=g.Original.ToArray();
        camera=new float[local.Length];
        visualAtVertex=new HeightSample[local.Length];
        cam=w.Layers["cam"];
        camCorners=CamOverlap.Collect(g,cam,affected);
        motion.Camera(camCorners,null,"ground / cam corner");
        model=new Projection(g,w.Surface,45,w.VisualLinks,affected,cam,motion,"model",6);
        shell=new Projection(g,w.Shell,150,w.ShellLinks,affected,cam,motion,"shell",30);
        if(!w.Rules.Reference) {
            groundOrder=new LayerOrder(g,affected,motion);
            var active=new HashSet<Tri>(shell.Faces.Select(i=>w.Shell.Faces[i]));
            shellOrder=new LayerOrder(w.Shell,active.Contains,motion,w.ShellLinks);
        }
        foreach(int i in ids) {
            V q=g.Original[i],weight;
            int f=cam.Closest(q,w.Rules.CameraRange,out weight);
            Bin.Check(f>=0,"Missing trial cam sample");
            camera[i]=cam.Faces[f].Y(cam.Original,weight);
            f=w.Rules.Reference?w.Surface.Closest(q,12,out weight):w.Surface.Support(q,12,out weight);
            Bin.Check(f>=0,"Missing trial visual sample");
            var t=w.Surface.Faces[f];
            visualAtVertex[i]=new HeightSample{Ground=new Tri(i,i,i,0),W=new V(1,0,0),
                Other=t,U=weight,Before=q.Y-t.Y(w.Surface.Original,weight)};
            motion.Drift(visualAtVertex[i],w.VisualLinks,4,"model contact");
        }
    }

    string Violation(List<Edit> edits,float scale) {
        var g=world.Ground;
        foreach(int i in ids)proposed[i]=g.Points[i];
        foreach(var edit in edits) {
            int i=edit.Vertex;
            float y=g.Points[i].Y;
            float next=scale==1?edit.Y:y+(edit.Y-y)*scale;
            float original=g.Original[i].Y;
            if(Math.Abs(next-original)>world.Rules.MaxChange)return "height limit";
            if((next-camera[i])*(original-camera[i])<0)return "cam clearance";
            proposed[i].Y=next;
        }
        foreach(var link in world.FixedContacts)if(Math.Abs(link.Delta(g,proposed))>=4)return "fixed contact";
        if(!CamOverlap.Fits(camCorners,proposed,cam.Points))return "ground / cam corner";
        if(groundOrder!=null && !groundOrder.Fits(proposed))return "stacked ground";
        if(!model.Fits(g,proposed,6))return "model drift";
        if(!model.FitsCam(cam.Points))return "model / cam corner";
        if(!world.Rules.Reference)foreach(int f in model.Faces) {
            var t=world.Surface.Faces[f];
            if(!t.Changed(world.Surface.Original,model.Points))continue;
            var edited=t.Cross(model.Points);
            if(edited.Y<=0 || t.Cross(world.Surface.Original).Unit.Dot(edited.Unit)<=0.82f)return "model tilt";
        }
        foreach(int i in ids)if(visualAtVertex[i].Error(proposed,model.Points)>=3.9998f)return "model contact";
        if(!shell.Fits(g,proposed,30))return "shell drift";
        if(!shell.FitsCam(cam.Points))return "shell / cam corner";
        if(shellOrder!=null && !shellOrder.Fits(shell.Points))return "stacked shell";
        foreach(int f in faces)
            if(g.Faces[f].Changed(g.Original,proposed) && !g.TiltAllowed(f,g.Faces[f].Cross(proposed).Unit))return "ground tilt";
        foreach(int f in shell.Faces)
            if(world.Shell.Faces[f].Changed(world.Shell.Original,shell.Points) &&
               !world.Shell.TiltAllowed(f,world.Shell.Faces[f].Cross(shell.Points).Unit))return "shell tilt";
        return null;
    }
    public string Constrain(List<Edit> edits) {
        string reason=motion.Reduce(edits);
        string residual=Violation(edits,1);
        if(residual==null)return reason;
        float low=0,high=1;
        for(int i=0;i<10;i++) {
            float middle=(low+high)*0.5f;
            if(Violation(edits,middle)==null)low=middle;
            else high=middle;
        }
        foreach(var e in edits) {
            float y=world.Ground.Points[e.Vertex].Y;
            e.Y=y+(e.Y-y)*low;
        }
        return residual;
    }
}
}
