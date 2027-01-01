using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// The crossing has two moving pieces. Rebase the upper surface on the
// lower native ground under each contact, then carry the same displacement
// to the other layers. Do not turn the deck into a permanent second floor.
sealed partial class BridgeProfile {
    const float Bed=LevelDesign.BasinY;
    readonly Mesh east,west;
    readonly V edgeA,edgeB;
    readonly Dictionary<V,float> shift=new Dictionary<V,float>();
    public readonly Dictionary<Entry,byte[]> Scripts=new Dictionary<Entry,byte[]>();
    public readonly Dictionary<string,V> Origins=new Dictionary<string,V>();
    static int Role(Collision c,int k){return Bin.I(c.Bytes,140+72*k);}
    public BridgeProfile(Collision c,bool ford=false){
        Bin.Check(c.Member.Leaf=="m01a04d-a-g00" && c.Original.Length==1092 &&
            c.Faces.Length==2043 && c.Parts==3,"Unrecognized native bridge");
        OpenFord=ford;
        if(ford){riverSource=c;return;}
        var top=new List<Tri>();
        var baseFaces=new List<Tri>();
        for(int i=0;i<c.Faces.Length;i++){
            Tri t=c.Faces[i];
            if(c.Bytes[FieldLayout.Attribute(c,i)]==123)continue;
            if(Role(c,t.Part)==0)baseFaces.Add(t);
            else top.Add(t);
        }
        var d=new V[c.Original.Length];
        foreach(int id in top.SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct()){
            V p=c.Original[id],w;
            float lo=Single.MaxValue;
            foreach(Tri t in baseFaces){
                if(!t.Project(c.Original,p,out w))continue;
                float y=t.Y(c.Original,w);
                if(y> -1600 && y< -565)lo=Math.Min(lo,y);
            }
            Bin.Check(lo<p.Y-150 && p.Y-lo<1050,"No river bed under bridge vertex "+id);
            d[id]=new V(p.X,Bed-lo,p.Z);
        }
        east=new Mesh{Original=d,Faces=top.Where(t=>Role(c,t.Part)==1).ToArray()};
        west=new Mesh{Original=d,Faces=top.Where(t=>Role(c,t.Part)==3).ToArray()};
        Bin.Check(east.Faces.Length==23 && west.Faces.Length==34,"Unexpected upper contacts");
        FitSlopes(c.Original,d,top);
        foreach(var patch in new[]{east,west})foreach(var t in patch.Faces)for(int j=0;j<3;j++){
            V p=d[t[j]];shift[new V(p.X,patch==east?1:0,p.Z)]=p.Y;
        }
        edgeA=c.Original[1071];edgeB=c.Original[1076];
        Ends(c.Original);
    }
    // A flat bed increases the slope over the original western trough.
    // Project only excessive gradients onto a 0.86 rise/run bound. Keep
    // the seams fixed and give the western base anchor additional weight.
    static void FitSlopes(V[] source,V[] delta,List<Tri> walk){
        var faces=new List<Tri>(walk);
        // The eastern shell spans this narrow triangle with a different
        // diagonal. Its three vertices also belong to the primary panel.
        faces.Add(new Tri(15,5,18,0));
        // The coarse west shell skips three vertices in the trough.
        // Hold their discrepancy to the original range across both meshes.
        int[] middle={1068,1072,1076};
        var chords=new[]{new Tri(1062,1063,1067,0),new Tri(1058,1060,1064,0),new Tri(1070,1064,1055,0)};
        var weights=new V[3];
        for(int k=0;k<3;k++)
            Bin.Check(chords[k].Project(source,source[middle[k]],out weights[k]),"Moved west chord");
        var y=delta.Select((p,i)=>(double)p.Y+source[i].Y).ToArray();
        var weight=Enumerable.Repeat(1.0,source.Length).ToArray();
        foreach(int k in new[]{0,2,4,1054,1055,1070})weight[k]=0;
        weight[1061]=.4;
        for(int pass=0;pass<64;pass++){
            double peak=0;
            foreach(var t in faces){
                var u=source[t.B]-source[t.A];var v=source[t.C]-source[t.A];
                double area=(double)u.X*v.Z-(double)u.Z*v.X;
                double b=y[t.B]-y[t.A],c=y[t.C]-y[t.A];
                double x=(b*v.Z-c*u.Z)/area,z=(c*u.X-b*v.X)/area;
                double grade=Math.Sqrt(x*x+z*z);
                peak=Math.Max(peak,grade);
                if(grade<=.86)continue;
                double jb=(x*v.Z-z*v.X)/(area*grade),jc=(z*u.X-x*u.Z)/(area*grade),ja=-jb-jc;
                double amount=(grade-.86)/(ja*ja*weight[t.A]+jb*jb*weight[t.B]+jc*jc*weight[t.C]);
                y[t.A]-=amount*weight[t.A]*ja;
                y[t.B]-=amount*weight[t.B]*jb;
                y[t.C]-=amount*weight[t.C]*jc;
            }
            double gap=0;
            for(int k=0;k<3;k++){
                var t=chords[k];V w=weights[k];int id=middle[k];
                double miss=y[t.A]*w.X+y[t.B]*w.Y+y[t.C]*w.Z-y[id];
                double excess=Math.Max(0,Math.Abs(miss)-31)*Math.Sign(miss);
                gap=Math.Max(gap,Math.Abs(excess));
                // Share the correction with the western rim. Both end
                // contacts of this chord meet the fixed bank.
                if(k==2){
                    excess/=1+w.Y*w.Y;
                    y[t.B]-=excess*w.Y;
                }
                y[id]+=excess;
            }
            if(peak<.860001 && gap<.0001)break;
        }
        for(int i=0;i<y.Length;i++){
            if(delta[i].Y==0)continue;
            Bin.Check(Math.Abs(y[i]-source[i].Y-delta[i].Y)<33,"Excessive bridge grade correction");
            delta[i].Y=(float)(y[i]-source[i].Y);
        }
    }
    // All layers use barycentric interpolation on the very same source
    // triangles. Clamp the fascia and the camera corners to the nearest
    // edge when they extend beyond the walking surface.
    public float Lift(V p,bool right){
        var key=new V(p.X,right?1:0,p.Z);
        float value;
        if(shift.TryGetValue(key,out value))return value;
        var patch=right?east:west;
        var v=patch.Original;
        float distance=Single.MaxValue;
        value=0;
        foreach(Tri t in patch.Faces){
            V w;
            if(t.Project(v,p,out w)){value=t.Y(v,w);break;}
            for(int j=0;j<3;j++){
                V a=v[t[j]],b=v[t[(j+1)%3]],r=b-a;
                float u=Math.Max(0,Math.Min(1,((p.X-a.X)*r.X+(p.Z-a.Z)*r.Z)/(r.X*r.X+r.Z*r.Z)));
                V q=a+r*u;
                float gap=q.DistanceXZ(p);
                if(gap<distance){distance=gap;value=q.Y;}
            }
        }
        Bin.Check(value>=515 && value<1060,"Invalid bridge displacement "+p);
        shift[key]=value;return value;
    }
    public void MoveParts(Collision c){
        string leaf=c.Member.Leaf;
        bool main=leaf.EndsWith("-g00"),alt=leaf.EndsWith("-g00-shell");
        for(int i=0;i<c.Parts;i++){
            int role=Role(c,i);
            if(role==0)continue;
            int rec=72+i*72,a=Bin.I(c.Bytes,rec+60),count=Bin.I(c.Bytes,rec+64);
            for(int j=a;j<a+count;j++){
                V p=c.Original[j];
                if(OpenFord){c.Points[j]=p;continue;}
                // The even shell parts represent the exposed channel. The
                // three upper vertices of each abutment are shared exactly.
                if(alt && (role==2 || role==4))p.Y=Bed;
                else if(main && role==3 && j>=1082)p.Y=banks[ramp[j-1082]].Y;
                else p.Y+=Lift(p,role<=2);
                c.Points[j]=p;
            }
        }
    }
    public void FitModel(Model model,Entry entry,byte[] scene,bool right,V origin){
        // Preserve the break timeline, strike dimensions, motion, effects
        // and sound IDs. Only the absolute position Y words can move.
        Bin.Check(Bin.Hash(scene)==(right?
            "b36d427cdb120396564adf0d5648474ac99466004c86a82752c128ac1e238a7c":
            "0fb5600236bcfa26223c63f287a4b71b1910f267a6ca6129da94702e3d95a3aa"),"Unknown bridge scene");
        var data=(byte[])scene.Clone();
        int edits=0;
        for(int i=0;i<Bin.H(scene,6);i++){
            int r=24+i*24;
            int name=Bin.I(scene,20)+Bin.I(scene,r+8);
            string key=Bin.Name(scene,name,Math.Min(40,scene.Length-name));
            // Both authenticated scenes enable the separate world-space
            // camera test position. Keep its offset under the moving deck.
            if(key!="mBasePos" && key!="mCameraCheckPos" &&
               key!="mKowareSeReqPos" && key!="KowareEftPos")continue;
            Bin.Check(Bin.H(scene,r)==0x1407,"Unexpected bridge position stream");
            for(int k=0;k<Bin.H(scene,r+2);k++){
                int pos=Bin.I(scene,r+20)+k*16;
                V p=V.Read(scene,pos);
                p.Y+=Lift(p,right);
                Bin.Set(data,pos+4,p.Y);
                edits++;
                if(key=="mBasePos")Origins.Add(model.Member.Leaf,p);
            }
        }
        Bin.Check(edits==7,"Incomplete bridge position keys");
        Scripts.Add(entry,data);
        V place=Origins[model.Member.Leaf];
        for(int i=0;i<model.Original.Length;i++){
            V p=model.Original[i]+origin;
            float rise=Lift(p,right);
            // The native west lip overlaps the walking rim by 45 units.
            // Fit both material copies to the same outer contact edge.
            if(!right && (i==186 || i==213)){
                V d=edgeB-edgeA;
                float u=((p.X-edgeA.X)*d.X+(p.Z-edgeA.Z)*d.Z)/(d.X*d.X+d.Z*d.Z);
                V q=edgeA+d*u;
                Bin.Check(u>0 && u<1 && q.DistanceXZ(p)<11 && Math.Abs(q.Y-p.Y)<46,"Unexpected west lip");
                p.Y=q.Y;
            }
            model.Points[i].Y=p.Y+rise-place.Y;
        }
    }
}
}
