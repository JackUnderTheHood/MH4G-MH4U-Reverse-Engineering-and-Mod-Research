using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// The native-height design keeps a separate river bed under both moving
// pieces. Legacy plans still build the raised, permanent deck.
sealed class BridgeDeck {
    const float Landing=-100;
    readonly BridgeProfile profile;
    readonly int firstLanding;
    public static float Height(V p,bool jump=false){return jump?Landing:-173+.0215f*(p.X-p.Z);}
    static V Inner(float x,float z){
        var p=new V(x,0,z);p.Y=Height(p);return p;
    }
    static readonly V[] deck={
        Inner(-475,-114),Inner(1827,-1928),Inner(2387,-1584),Inner(2379,-1429),
        Inner(1825,-497),Inner(687,638),Inner(300,602),Inner(-468,-21)
    };
    // Keep the drop clear of G1.2 and the nearby creature records, with
    // the original bridge and camera panels inside the flat landing.
    static readonly V[] platform={
        Inner(-475,-114),Inner(1811,-1951),Inner(2387,-1584),Inner(2379,-1429),
        Inner(1805,-564),Inner(687,638),Inner(300,602),Inner(-468,-21)
    };
    readonly V[] outer={
        new V(-531,-200,-322),new V(1840,-200,-2235),new V(2638,-200,-1760),new V(2620,-200,-1250),
        new V(2000,-200,-310),new V(815,-200,872),new V(200,-200,815),new V(-505,-200,261)
    };
    // Each exposed side has the eight stations of the low Area 02 step.
    // The lower edge is part of the outer apron. The upper edge belongs
    // to the same continuous bed as the original switchable panels.
    readonly List<V[]> low=new List<V[]>(),high=new List<V[]>();
    readonly List<V> points=new List<V>();
    readonly List<Tri> faces=new List<Tri>();
    static bool Inside(V p,bool jump){
        V[] loop=jump?platform:deck;
        for(int j=0;j<loop.Length;j++){
            V a=loop[j],b=loop[(j+1)%loop.Length];
            if((b-a).Cross(p-a).Y>=0)return false;
        }
        return true;
    }
    internal static void Seat(Model m,V place,bool east,bool jump){
        // Fit the surface beside its own highlights. Preserve the stack
        // order and the orientation of vertical bark and stone edges.
        for(int i=0;i<m.Points.Length;i++){
            V p=m.Original[i]+place;
            Bin.Check(Inside(p,jump),"Bridge outline drift");
            m.Points[i].Y=Height(p,jump)+.004f*(p.Y+(east?155:370))-place.Y;
        }
    }
    public BridgeDeck(bool jump,BridgeProfile raised){
        profile=raised;
        Bin.Check(profile==null || jump,"The high bridge needs the expanded outline");
        // The launch strips are offset along the deck. This leaves the
        // old crossing from 08 walkable and the monster stands clear of
        // the alternate ramp. The remaining long sides are graded.
        var counts=new[]{jump?13:8,2,1,4,jump?11:5,2,3,1};
        V center=Inner(948,-610);
        if(jump){
            // The old western shoulder was only 40 units deep at one end.
            // Leave enough run for a normal approach at full jump height.
            outer[0]=new V(-648,-200,-210);
            outer[7]=new V(-625,-200,160);
            center.Y=Landing;
        }
        int n=counts.Sum();
        if(profile!=null && profile.OpenFord)return;
        if(profile!=null){firstLanding=profile.Shape(outer,points,faces);return;}
        for(int band=0;band<4;band++)for(int j=0;j<counts.Length;j++){
            int k=(j+1)%counts.Length;
            V[] loop=band==0?outer:jump?platform:deck;
            for(int i=0;i<counts[j];i++){
                float t=(float)i/counts[j];
                if(jump && j==0)
                    t=i==0?0:i<=9?1/16f+(i-1)*13/256f:15/32f+(i-9)*17/128f;
                if(jump && j==4)
                    t=i<=3?i*11/96f:11/32f+(i-3)*21/256f;
                V p=loop[j]+(loop[k]-loop[j])*t;
                if(jump && band>0)p.Y=Landing;
                if(band>1)p+=(center-p)*((band-1)/3f);
                points.Add(p);
            }
        }
        points.Add(center);
        var apron=Enumerable.Range(n,n).ToArray();
        if(jump)foreach(int edge in new[]{0,4}){
            int start=counts.Take(edge).Sum()+(edge==0?1:3);
            var a=new V[SoilLedge.End+1];var b=new V[a.Length];
            for(int i=0;i<=SoilLedge.End;i++){
                int station=start+i;
                b[i]=points[n+station];
                a[i]=b[i]-new V(0,SoilLedge.Lift[i],0);
                if(i==0 || i==SoilLedge.End)continue;
                apron[station]=points.Count;
                points.Add(a[i]);
            }
            low.Add(a);high.Add(b);
        }
        var v=points.ToArray();
        for(int i=0;i<4*n;i++){
            int j=i%n==n-1?i-n+1:i+1;
            if(i<n && apron[i]!=i+n && apron[j]==j+n){
                // The closing diagonal runs to the high tip to keep the
                // final wedge as gentle as the rest of the approach.
                faces.Add(new Tri(i,apron[i],apron[j],0));
                faces.Add(new Tri(i,apron[j],j,0));
            }else if(i<n){
                faces.Add(new Tri(i,apron[i],j,0));
                faces.Add(new Tri(apron[i],apron[j],j,0));
            }else if(i>=3*n)faces.Add(new Tri(i,4*n,j,0));
            else{
                faces.Add(new Tri(i,i+n,j,0));
                faces.Add(new Tri(i+n,j+n,j,0));
            }
        }
        foreach(var f in faces){
            V a=f.Cross(v);
            Bin.Check(a.Y>1 && a.Unit.Y>.84f,"Invalid bridge grade "+f.A+" "+a.Unit.Y);
        }
    }
    public void Contacts(LedgeGround ground){
        for(int j=0;j<low.Count;j++)
            for(int i=1;i<SoilLedge.End;i++)ground.Add(low[j][i],high[j][i]);
    }
    public void Walls(StepSbc fit,int wall,int cap){
        if(profile!=null && !profile.OpenFord)profile.Walls(fit,fit.Source.Member.Leaf.EndsWith("-shell"));
        for(int j=0;j<low.Count;j++)SoilLedge.Walls(fit,wall,cap,low[j],high[j]);
    }
    public byte[] CompleteWalls(StepSbc fit,bool shell){
        byte[] data=fit.Write();
        if(profile==null || profile.OpenFord)return data;
        return profile.ExposedEnd(Collision.InspectField(data,fit.Source.Member),shell);
    }
    public Collision Fit(Collision c){
        var fit=new StepSbc(c,new int[0]);
        var cut=new List<int>();var keep=new List<Tri>();var attrs=new List<int>();
        var cutLoop=profile!=null && profile.OpenFord?outer.Select(p=>BridgeProfile.Margin(p,false)).ToArray():outer;
        LowStep.CutRing(cutLoop,fit,cut,keep,attrs);
        int slot=c.Member.Leaf.EndsWith("g00")?13:c.Member.Leaf.EndsWith("-shell")?12:0;
        if(profile!=null && profile.OpenFord)profile.FordBed(outer,fit,keep,attrs,slot);
        int start=fit.Points.Count;
        foreach(var p in points)fit.Add(p);
        foreach(var t in faces){
            keep.Add(new Tri(t.A+start,t.B+start,t.C+start,0));attrs.Add(slot);
        }
        Bin.Check(keep.Count>=cut.Count,"Insufficient bridge faces");
        fit.Replace(cut);
        for(int i=0;i<keep.Count;i++)fit.Face(keep[i].A,keep[i].B,keep[i].C,attrs[i]);
        return Collision.InspectField(fit.Write(),c.Member);
    }
    public void Paint(SurfacePatch rock,SurfacePatch cap,SurfacePatch sides){
        // The original mud, rock and water passes fully cover the ford.
        if(profile!=null && profile.OpenFord)return;
        int start=rock.Points.Count;
        int baseCap=cap.Points.Count-firstLanding;
        for(int i=0;i<points.Count;i++){
            V p=points[i];
            if(profile==null || i<firstLanding)p.Y-=1.8f;
            float value=(float)(69+7*Math.Cos(.004*p.X+.003*p.Z)+5*Math.Sin(.007*p.Z));
            if(profile!=null && i>=firstLanding){
                // Use the rock06 bank material of the original west ramp.
                value+=12;
                cap.Vertex(p,new V((p.X-p.Z)/840,(p.X+p.Z)/885,0),new V(value,value-5,value-9));
            }else rock.Vertex(p,new V((p.X-p.Z)/1140,(p.X+p.Z)/1120,0),new V(value,value-13,value-21));
        }
        foreach(var t in faces){
            if(profile!=null && t.A>=firstLanding)cap.Face(baseCap+t.A,baseCap+t.B,baseCap+t.C);
            else rock.Face(start+t.A,start+t.B,start+t.C);
        }
        if(profile!=null)profile.PaintSides(sides);
        for(int j=0;j<low.Count;j++){
            var shift=new V(0,1.8f,0);
            SoilLedge.Face(rock,true,low[j].Select(p=>p-shift).ToArray(),high[j].Select(p=>p-shift).ToArray());
        }
    }
}
}
