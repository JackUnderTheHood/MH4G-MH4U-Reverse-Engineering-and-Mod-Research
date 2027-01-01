using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    float Influence(V p,AreaSurface.Sample r) {
        if(Dunes)return Fade((4100-r.Outside)/2530)*Fade((8800-Math.Abs(p.Y-r.Y))/6100);
        if(Number==4)return Fade((765-p.Y)/365)*Fade((1250-r.Outside)/1040);
        if(Number==6)return Fade((880-(p.Y-r.Y))/300)*Fade((2150-r.Outside)/1490);
        if(Number==3)return Fade((1070-p.Y)/680)*Fade((1610-r.Outside)/1050);
        if(Number==7)return Fade((1510-p.Y)/560)*Fade((4550-r.Outside)/3640);
        if(Number==9)return Fade((1670-p.Y)/930)*Fade((2170-r.Outside)/1780);
        return Fade((7400-r.Outside)/4900)*Fade((14700-Math.Abs(p.Y-r.Y))/10600);
    }
    float Drift(V p,AreaSurface.Sample r,bool wall=false){
        if(Dunes)return DuneShift(p,r,wall);
        float weight=Influence(p,r);
        if(weight==0)return 0;
        float delta=r.Delta;
        if(!wall || Number==4 || Number==6 || Number==3 || Number==9){
            float a=Fade(Math.Max((r.Outside-40)/660,(Math.Abs(p.Y-r.Y)-220)/1230));
            if(a>0)delta+=a*(Floor.MeanShift(p,570)-delta);
        }
        return delta*weight;
    }
    bool Frozen(Collision c,int i,bool shell) {
        int slot=FieldLayout.Slot(c,i);
        if(c.Role(c.Faces[i])!=0)return true;
        if(Dunes)return false;
        if(Number==4)return shell?!new[]{0,1,6,9,12,13}.Contains(slot):
            !(Primary[4].Contains(slot) || slot==18 || slot==22 || slot==24);
        if(Number==6)return shell?Zone(c,i)!=1:!Primary[6].Contains(slot) && slot!=14 && slot!=16;
        if(Number==3 && !shell)return slot==0 || slot==3 || slot==6;
        if(Number==7 && !shell)return slot==19;
        if(Code==1509)return shell?slot==2 || slot==3:slot==0 || slot==1 || slot==3 || slot==4 || slot==6;
        if(Code==209)return shell?slot==2 || slot==3 || slot==5:slot==1 || slot==2 || slot==8 || slot==13;
        return false;
    }
    float OtherFloor(Collision c,int i,V p,bool shell){
        float y;
        if(tied.TryGetValue(p,out y))return y;
        var r=Floor.At(p);
        if(Dunes)return SandSupport(c,i,p,r,shell);
        int kind=c.Kind(i),zone=Zone(c,i);
        if(kind==122 || kind==123 || kind==10){
            // Secondary walk strips must not leave a sloping ghost step
            // on a level floor. Where a rise survives, match its profile.
            if(Number==1 || Number==4 || Number==5 || Number==6)return r.Target;
            if(Number==7 && p.Z> -600 && zone==1)return Datum;
            if(Number==8 && p.X>950)return Datum;
            if(Code==209 && (FieldLayout.Slot(c,i)==3 || (zone==3 && retired.Min(q=>q.DistanceXZ(p))<240)))return r.Target;
            if(Number==3 || Number==7 || Number==8 || Number==9){
                var near=steps.OrderBy(t=>p.DistanceXZ(c==Ground?c.Original[t[0]]:Ground.Original[t[0]])).First();
                V a=Ground.Original[near[0]],b=Ground.Original[near[1]];
                if(p.DistanceXZ(a)<380){
                    float u=Math.Min(1,Math.Max(0,(p.Y-a.Y)/(b.Y-a.Y)));
                    return Ground.Points[near[0]].Y+u*(Ground.Points[near[1]].Y-Ground.Points[near[0]].Y);
                }
                return r.Target;
            }
        }
        if(Number==4 && kind==126)return Datum+(p.Y-195)*.003f;
        if(!shell && ((Number==1 && (kind==93 || kind==115)) ||
            (Number==8 && kind==125) || (Number==9 && kind==93)))return p.Y+StripShift(HighStrip(p));
        if(kind==125 || kind==93 || kind==115 || kind==126)return p.Y+r.Delta;
        if(shell && zone>0 && zone!=5 && kind!=63 && r.Outside<180 && Math.Abs(p.Y-r.Y)<330){
            if(Number==7)return Datum+(zone==3?200:0);
            if(Number==4 || Number==5 || Number==6)return Datum;
            if(Code==1509 && c.Material(i)==10)return r.Target;
            return r.Target;
        }
        if(zone==0 && kind==0 && !shell){
            if(Number==7 && p.Y< -3000)return p.Y;
            if(Number==6 && (p.Y< -1750 || p.Y>1400))return p.Y;
            if(Math.Abs(p.Y-r.Y)>1400)return p.Y;
        }
        return p.Y+Drift(p,r);
    }
    void SolvePart(Collision c,string layer){
        bool shell=layer=="g00-shell",ground=layer=="g00" || shell;
        bool camera=layer=="cam";
        int[] touch=Enumerable.Repeat(-1,c.Points.Length).ToArray();
        var pinned=new HashSet<V>();
        var clamp=new HashSet<V>();
        for(int i=0;i<c.Faces.Length;i++){
            var t=c.Faces[i];
            if(c.Role(t)!=0)continue;
            bool fixedY=ground && Frozen(c,i,shell);
            for(int k=0;k<3;k++){
                int j=t[k];
                if(fixedY){pinned.Add(c.Original[j]);continue;}
                if(touch[j]<0 || (ground?Zone(c,i)>0:StepWall(c.Kind(i))))touch[j]=i;
            }
        }
        for(int j=0;j<c.Points.Length;j++){
            V p=c.Original[j];int i=touch[j];
            if(i<0 || pinned.Contains(p))continue;
            float y;
            if(ground && tied.TryGetValue(p,out y)){clamp.Add(p);}
            else if(ground)y=OtherFloor(c,i,p,shell);
            else if(camera)y=p.Y+Drift(p,Floor.At(p));
            else if(ShelfWall(c.Kind(i),p))y=p.Y+ShelfShift(p);
            else y=WallHeight(p,StepWall(c.Kind(i)));
            c.Points[j].Y=y;
        }
        if(c==Ground)foreach(var p in tied.Keys){
            if(pinned.Contains(p) && tied[p]!=p.Y)throw new InvalidOperationException(Name+" protected support at "+p);
        }
        // Never weld two switch parts just because a rock and its floor
        // touch in the intact state. Work only in the static part's range.
        if(c.Faces.Any(f=>c.Role(f)==0)){
            int rec=72+c.StaticPart()*72,start=Bin.I(c.Bytes,rec+60),count=Bin.I(c.Bytes,rec+64);
            var part=new Mesh{Original=c.Original.Skip(start).Take(count).ToArray(),
                Points=c.Points.Skip(start).Take(count).ToArray(),
                Faces=c.Faces.Where(f=>c.Role(f)==0).Select(t=>new Tri(t.A-start,t.B-start,t.C-start,0)).ToArray()};
            LevelDesign.KeepFacing(part,pinned,margin:.0015,fitted:clamp);
            Array.Copy(part.Points,0,c.Points,start,count);
        }
        if(c==Ground)foreach(int j in Floor.Nodes)
            Bin.Check(c.Points[j].Y==tied[c.Original[j]],"Unexpected primary floor adjustment");
    }
    void FitLayers(){
        foreach(string key in new[]{"w00","w00-shell"})World.Layers[key]=ClearBands(World.Layers[key]);
        foreach(string key in SeawayRoom.LayerNames)SolvePart(World.Layers[key],key);
    }
    internal void BakeCollision(){
        foreach(string layer in SeawayRoom.LayerNames){
            var original=World.Layers[layer];
            Collision result=original;
            if((Stage==5 || Number==10) && original.Changes>0)result=original.ValleyGrid();
            else if(original.Changes>0)result=Collision.InspectField(original.EncodeField(levelRoom:true,areaSet:true),original.Member);
            if(Jump!=null && layer!="cam")result=Jump.FitLocal(result);
            if(Dunes && Number==2 && layer=="w00")result=RetireDuneCrests(result);
            if(layer=="g00-shell" && ShellSamples(result.Member.Leaf)>0)result=FitActorShell(result);
            Physical[layer]=result;
        }
    }
}
}
