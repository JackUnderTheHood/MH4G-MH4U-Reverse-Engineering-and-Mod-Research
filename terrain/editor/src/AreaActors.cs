using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    static float? ShellHeight(Collision c,V p){
        V w;int i=c.Support(p,2400,out w);
        if(i<0)return null;
        return c.Faces[i].Y(c.Original,w);
    }
    internal MonsterPoint Place(MonsterRecord r){
        Bin.Check(r.Stage==Stage && r.Area==Number,"Actor belongs to another room");
        if(Stage==5)return MountActor(r);
        V p=r.Point;
        var row=new MonsterPoint{Record=r,Result=p,OldY=p.Y,NewY=p.Y,
            Surface="Separate layer",Method="Original coordinates"};
        V w;
        int i=Floor.Support(p,float.MaxValue,out w);
        float baseY=i<0?p.Y:Floor.Faces[i].Y(Floor.Original,w);
        V aux;
        int other=Ground.Support(p,float.MaxValue,out aux);
        float extraY=other<0?p.Y:Ground.Faces[other].Y(Ground.Original,aux);
        bool separate=false;
        if(Stage!=4 && other>=0){
            int kind=Ground.Kind(other);
            bool upper=Ground.Role(Ground.Faces[other])!=0 || (!Dunes && (Number==4 && p.Y>650 ||
                Number==6 && Zone(Ground,other)==2 || Number==3 && p.Y>930 ||
                Number==9 && p.Y>1580 || Number==1 && kind==126));
            separate=upper && (i<0 || Math.Abs(extraY-p.Y)+10<Math.Abs(baseY-p.Y));
        }
        if(separate && Upper!=null && Number==4 && p.Y>650){
            V upWeight;int upper=Upper.Support(p,1500,out upWeight);
            if(upper>=0){
                other=Upper.SourceFaces[upper];aux=upWeight;
                extraY=Ground.Faces[other].Y(Ground.Original,aux);
            }
        }
        if(r.Target && p.Equals(new V()))row.Method="Retain zero vector";
        else if(separate || i<0){
            if(other>=0){
                Tri t=Ground.Faces[other];
                row.OldY=extraY;row.NewY=t.Y(Ground.Points,aux);
                row.Surface=Ground.Role(t)!=0?"Switch part":separate?"Independent sheet":"Outside primary bed";
                if(Math.Abs(row.NewY-row.OldY)>.001f && Math.Abs(extraY-p.Y)<230){
                    row.Method="Follow adjacent surface";row.Result.Y+=row.NewY-row.OldY;
                }
            }
        }else{
            row.Surface=AreaCatalog.Stage(Stage)+" floor";
            row.OldY=baseY;row.NewY=FinalY(p,Floor.Faces[i].Y(Floor.Points,w));
            float gap=p.Y-baseY,dy=row.NewY-baseY;
            if(Math.Abs(dy)<.001f)row.Method="Unchanged bed";
            else if(r.QuestRock){
                row.Method="Retain rock depth";row.Result.Y=row.NewY+gap;
            }else if(r.Target && gap< -100){
                row.Method="Retain remote depth";row.Result.Y=p.Y+dy;
            }else {
                row.Method=gap<0?"Seat on bed":"Retain clearance";
                row.Result.Y=row.NewY+Math.Max(0,gap);
            }
        }
        if(Number==10 && !p.Equals(new V()) && !separate && i>=0){
            row.Result.X+=ValleyDelta(Floor.Faces[i],w);
            if(row.Result.X!=p.X)row.Method="Follow shelf";
        }
        if(r.CaveWallTarget){
            // The exact edge misses both floor queries and can select the
            // overhead sheet. Sample just inside the wall at both heights.
            Bin.Check(Code==208 && p.Equals(new V(-512,2618,-3080)) && i<0,"Unexpected wall target");
            V q=p+new V(0,0,8);
            var seat=Floor.At(q);
            Bin.Check(seat.Outside==0 && Math.Abs(seat.Y-p.Y)<2 && seat.Face==1032,
                "Unexpected wall foot in "+Name);
            q.Y=seat.Target;
            float? shell=ShellHeight(Physical["g00-shell"],q);
            Bin.Check(shell.HasValue && Math.Abs(shell.Value-q.Y)<2,"Unpaired support under wall target");
            row.Surface="Sunken 08 wall foot";row.Method="Follow wall foot";
            row.OldY=seat.Y;row.NewY=q.Y;
            q.Y=Math.Max(q.Y,shell.Value);
            row.Result=q;
        }
        row.OldShell=ShellHeight(World.Shell,p);
        row.NewShell=ShellHeight(Physical["g00-shell"],row.Result);
        // A submerged target outside the primary bed can still belong to
        // a continuous bank. Require both original collision sheets and
        // matching displacement. Leave aerial and sentinel points alone.
        if(r.Target && !p.Equals(new V()) && i<0 && other>=0 && row.Result.Equals(p) &&
            !separate && p.Y<extraY-230 && p.Y>extraY-500 && row.OldShell.HasValue && row.NewShell.HasValue){
            float dy=row.NewY-row.OldY;
            if(Math.Abs(dy)>1 && Math.Abs(row.NewShell.Value-row.OldShell.Value-dy)<10){
                row.Result.Y+=dy;
                row.Method="Retain adjacent depth";
                row.NewShell=ShellHeight(Physical["g00-shell"],row.Result);
            }
        }
        Bin.Check((row.Result.X==p.X || (Number==10 && Math.Abs(row.Result.X-p.X)<1650)) &&
            row.Result.Z==p.Z+(r.CaveWallTarget?8:0) &&
            Math.Abs(row.Result.Y)<100000 && !float.IsNaN(row.Result.Y),"Invalid monster position");
        return row;
    }
}
}
