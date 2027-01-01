using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
sealed class Camera {
    public V Pivot,Eye,Forward,Right,Up;
    public float Distance=4400,Yaw=-0.35f,Pitch=0.92f,Focal;
    public int W,H;
    // Off-axis projection centers the same location in each comparison pane.
    public float CenterX=.5f;
    public void Set(int width,int height) {
        W=width;H=height;Focal=1.02f*height;
        float c=(float)Math.Cos(Pitch);
        Forward=new V((float)Math.Sin(Yaw)*c,-(float)Math.Sin(Pitch),-(float)Math.Cos(Yaw)*c);
        Right=new V((float)Math.Cos(Yaw),0,(float)Math.Sin(Yaw));Up=Right.Cross(Forward);
        Eye=Pivot-Forward*Distance;
    }
    public V Project(V p) {
        V a=p-Eye;float d=Forward.Dot(a);
        if(d<1)return new V(0,0,-1);
        return new V(W*CenterX+Right.Dot(a)*Focal/d,H*0.5f-Up.Dot(a)*Focal/d,1/d);
    }
    public V Ray(float x,float y) {
        return (Forward+Right*((x-W*CenterX)/Focal)+Up*((H*0.5f-y)/Focal)).Unit;
    }
    public void Orbit(float x,float y,bool fly) {
        V oldEye=Eye;Yaw+=x;Pitch=Math.Max(-1.54f,Math.Min(1.56f,Pitch+y));
        Set(W,H);if(fly)Pivot=oldEye+Forward*Distance;
    }
}
sealed partial class Renderer {
    public Camera Cam=new Camera();
    public bool Visual=true,Textured=true,Wire,Normals,Before,Contours,Changes,Grades,HideSelection,ShowGround=true;
    public double GradeArea,LowArea;
    public bool[] GradeMask;
    public bool Cutaway=true;
    Collision priorityMesh;
    bool[] foreground;
    float[] contextDepth;
    int[] slopeColors;
    public bool FrontFloors {get{return Grades && Cutaway && priorityMesh!=null;}}
    V[] paintAttributes=new V[0];
    SurfaceLayers layers;
    public readonly HashSet<string> Extra=new HashSet<string>();
    public int Selected=-1,Vertex=-1;
    public int[] Pixels;
    public float[] Depth;
    int width,height;
    public WriteableBitmap Bitmap;
    public int ContourSpacing {get{return Cam.Distance<900?10:Cam.Distance<2700?25:Cam.Distance<5500?50:Cam.Distance<11000?100:200;}}
    static readonly V sun=new V(-0.45f,0.83f,-0.31f).Unit;
    static int Tint(int color,float light) {
        int r=(int)((color>>16&255)*light),g=(int)((color>>8&255)*light),b=(int)((color&255)*light);
        return (Math.Min(r,255)<<16)|(Math.Min(g,255)<<8)|Math.Min(b,255);
    }
    static int Blend(int a,int b,int t) {
        int n=256-t;
        return (((a&0xff00ff)*n+(b&0xff00ff)*t)>>8&0xff00ff) | (((a&0x00ff00)*n+(b&0x00ff00)*t)>>8&0xff00);
    }
    public void Render(Scene w,int x,int y) {
        width=Math.Max(2,x);height=Math.Max(2,y);Cam.Set(width,height);
        if(Bitmap==null || Bitmap.PixelWidth!=width || Bitmap.PixelHeight!=height) {
            Pixels=new int[width*height];Depth=new float[Pixels.Length];
            Bitmap=new WriteableBitmap(width,height,96,96,PixelFormats.Bgr32,null);
        }
        Array.Clear(Depth,0,Depth.Length);
        for(int i=0;i<height;i++) {
            int c=Blend(0x253345,0x111922,i*255/height);
            for(int j=i*width;j<(i+1)*width;j++)Pixels[j]=c;
        }
        GradeArea=LowArea=0;priorityMesh=null;
        if(w!=null) {
            bool model=Visual && w.Surface!=null && !Grades;
            if(model)DrawMesh(Field==null?w.Surface:Field.Surface(Before),true,Wire,0x536d78,0x202c32);
            if(model && Field!=null)FieldModels();
            if(model && w.AreaPieces!=null)
                foreach(var piece in w.AreaPieces)DrawMesh(piece,true,Wire,0x756a5a,0x202c32);
            if(w.Ground!=null) {
                if(Field!=null)FieldGround(w,model);
                else if(Grades)DrawGrades(w);
                else if(!model || ShowGround)DrawMesh(w.Ground,!model,true,0x45676b,model?0x85ffdf:0x8ed3ce);
                foreach(string key in Extra)if(w.Layers.ContainsKey(key))
                    DrawMesh(Field==null?w.Layers[key]:Field.CollisionLayer(key,Before),false,true,0,key=="cam"?0xff72a4:key=="g00-shell"?0xa4acff:key=="w00"?0xff824d:0xffdb70);
                var floor=Field==null?w.Ground:Field.CollisionLayer("g00",Before);
                var p=Before?floor.Original:floor.Points;
                if(Contours && !FrontFloors)DrawContours(p,floor.Faces);
                if(!HideSelection && Selected>=0 && Selected<floor.Faces.Length) {
                    var t=floor.Faces[Selected];
                    V a=Cam.Project(p[t.A]),b=Cam.Project(p[t.B]),c=Cam.Project(p[t.C]);
                    Submit(p,t,a,b,c,null,null,0xf6b951,1,76);
                    Edge(p[t.A],p[t.B],a,b,0xffd277,255,true);
                    Edge(p[t.B],p[t.C],b,c,0xffd277,255,true);
                    Edge(p[t.C],p[t.A],c,a,0xffd277,255,true);
                }
                for(int i=0;i<p.Length;i++) {
                    bool masked=floor==w.Ground && w.Mask!=null && w.Mask[i];
                    bool compare=Changes && !Grades && !Before;
                    float baseline=p[i].Y;
                    if(compare){
                        if(floor==w.Ground)baseline=w.Ground.Original[i].Y;
                        else{
                            V bary;
                            int face=w.Ground.Support(p[i],20000,out bary);
                            if(face>=0)baseline=w.Ground.Faces[face].Y(w.Ground.Original,bary);
                        }
                    }
                    if((!HideSelection && i==Vertex) || (masked && !Before) || (compare && Math.Abs(p[i].Y-baseline)>.001f))
                        Dot(Cam.Project(p[i]),i==Vertex && !HideSelection?5:3,masked && !Before?0xff6283:i==Vertex && !HideSelection?0xffda88:
                            p[i].Y>baseline?0xffa338:0x48bbff);
                }
            }
        }
        Bitmap.WritePixels(new Int32Rect(0,0,width,height),Pixels,width*4,0);
    }
    internal static int GradeColor(double degrees) {
        return degrees<=3?0xb5f79d:degrees<=6?0x55d8ad:degrees<=10?0x60c7ff:degrees<=22?0xffbf61:0xfa7872;
    }
    void DrawGrades(Scene w) {
        var g=w.Ground;
        var p=Before?g.Original:g.Points;
        if(Cutaway && w.Writable && !w.Rules.Reference)priorityMesh=g;
        if(slopeColors==null || slopeColors.Length!=g.Faces.Length) {
            foreground=new bool[g.Faces.Length];slopeColors=new int[g.Faces.Length];
        }
        if(projected.Length<p.Length)projected=new V[p.Length];
        for(int i=0;i<p.Length;i++)projected[i]=Cam.Project(p[i]);
        for(int i=0;i<g.Faces.Length;i++) {
            var t=g.Faces[i];
            slopeColors[i]=0;foreground[i]=false;
            if(GradeMask!=null && !GradeMask[i])continue;
            var grad=Gradient.Of(t,p);
            if(grad.Area==0)continue;
            double angle=FloorMetrics.Angle(grad);
            bool site=GradeMask!=null || w.Writable && (w.Rules.Allowed(t.A) || w.Rules.Allowed(t.B) || w.Rules.Allowed(t.C));
            if(site){GradeArea+=grad.Area;if(angle<=10)LowArea+=grad.Area;}
            foreground[i]=FrontFloors && (site || t.Changed(g.Original,g.Points));
            int color=GradeColor(angle);
            if(w.Writable && !site)color=Blend(0x243039,color,24);
            slopeColors[i]=color;
        }
        // In cutaway mode, draw screened and edited faces over unedited
        // ceilings. Each pass retains its own depth and native face order.
        for(int pass=0;pass<=(FrontFloors?1:0);pass++) {
            if(pass==1) {
                if(contextDepth==null || contextDepth.Length!=Depth.Length)contextDepth=new float[Depth.Length];
                Array.Copy(Depth,contextDepth,Depth.Length);Array.Clear(Depth,0,Depth.Length);
            }
            BeginBatches();
            for(int i=0;i<g.Faces.Length;i++) {
                if(slopeColors[i]==0 || foreground[i]!=(pass==1))continue;
                var t=g.Faces[i];
                V a=projected[t.A],b=projected[t.B],c=projected[t.C];
                if((a.Z<=0 && b.Z<=0 && c.Z<=0) || t.Cross(p).Dot(Cam.Eye-p[t.A])<=0)continue;
                Submit(p,t,a,b,c,null,null,slopeColors[i],1,0);
            }
            DrawBatches();
            if(Wire)for(int i=0;i<g.Faces.Length;i++) {
                if(foreground[i]!=(pass==1) || (GradeMask!=null && !GradeMask[i]))continue;
                var t=g.Faces[i];
                for(int j=0;j<3;j++) {
                    int a=t[j],b=t[(j+1)%3];
                    Edge(p[a],p[b],projected[a],projected[b],0x0b202a,135,false);
                }
            }
            if(Contours && FrontFloors)DrawContours(p,g.Faces,pass);
            if(pass==1)for(int i=0;i<Depth.Length;i++)if(Depth[i]==0)Depth[i]=contextDepth[i];
        }
    }
    void DrawContours(V[] points,Tri[] faces,int pass=-1) {
        int spacing=ContourSpacing;
        for(int i=0;i<faces.Length;i++) {
            if(pass!=-1 && foreground[i]!=(pass==1))continue;
            var t=faces[i];
            float y0=t.Low(points).Y,y1=t.High(points).Y;
            if(y1<=y0 || y1>100000 || y0< -100000 || t.Cross(points).Y<=0)continue;
            for(int y=(int)Math.Ceiling(y0/spacing)*spacing;y<y1;y+=spacing) {
                V a=new V();bool found=false;
                for(int k=0;k<3;k++) {
                    var p=points[t[k]];var q=points[t[(k+1)%3]];
                    // Half-open edges produce exactly two intersections at a
                    // shared vertex without duplicating a horizontal edge.
                    if((p.Y>y)==(q.Y>y))continue;
                    var v=Cam.Project(p+(q-p)*((y-p.Y)/(q.Y-p.Y)));
                    if(!found){a=v;found=true;continue;}
                    bool major=y%(5*spacing)==0;
                    var offset=new V(0,1,0);
                    Line(a+offset,v+offset,0x0b2e36,major?200:135,false);
                    Line(a,v,major?0xf5ffaa:0xd9fff3,major?222:148,false);
                    break;
                }
            }
        }
    }
    // A restrained, perspective-correct approximation for the reviewed
    // colour bytes. No lighting or shader equivalence is assumed.
    // Preview only. This switch never changes project settings or exported data.
    public bool BaseLight;
    static V Modulation(Model mesh,int i,byte[] b){
        int at=mesh.Offset[i]+24;
        if(mesh.Member.Leaf=="m01a09d")
            return new V(.59f+b[at]*.0118f,.59f+b[at+1]*.0118f,.59f+b[at+2]*.0118f);
        return new V(.36f+b[at]*.0105f,.36f+b[at+1]*.0105f,.36f+b[at+2]*.0105f);
    }
    static Dye SurfaceDye(Model input,Model packed,Tri t,byte[] adjusted){
        // Insertions can shift later groups in the packed model.
        int delta=packed.Groups[t.Part].Start-input.Groups[t.Part].Start;
        var data=adjusted??packed.Bytes;
        return new Dye(Modulation(packed,t.A+delta,data),Modulation(packed,t.B+delta,data),Modulation(packed,t.C+delta,data));
    }
    static int Modulate(int rgb,Dye paint,float a,float b,float c,float depth){
        V factors=(paint.A*a+paint.B*b+paint.C*c)*(1/depth);
        return unchecked((int)0xff000000) |
            Math.Min(255,(int)(((rgb>>16)&255)*factors.X))<<16 |
            Math.Min(255,(int)(((rgb>>8)&255)*factors.Y))<<8 |
            Math.Min(255,(int)((rgb&255)*factors.Z));
    }
    Model ColorModel(Model m){
        if(m==null || Field==null || Field.Layout.Level==null || !Field.Layout.Level.Terraced ||
            Changes || !Textured)return null;
        if(m==Field.Bank)return m;
        if(Field.Layout.Number==9)return m.Member.Leaf=="m01a09d"?m:null;
        if(Field.Layout.Number==8)return m==Field.Surface(Before)?m:null;
        if(Field.Layout.Number==7){
            if(m!=Field.Layout.World.Surface)return null;
            return Before?m:Field.Layout.Level.Models[m.Member.Id];
        }
        if(Field.Layout.Number!=4)return null;
        Model outModel;
        if(!Field.Layout.Level.Models.TryGetValue(m.Member.Id,out outModel))return null;
        return Before?m:outModel;
    }
    void DrawMesh(Mesh mesh,bool fill,bool lines,int solid,int line) {
        V[] p=Before?mesh.Original:mesh.Points;
        if(projected.Length<p.Length)projected=new V[p.Length];
        for(int i=0;i<p.Length;i++)projected[i]=Cam.Project(p[i]);
        Model model=mesh as Model;
        if(model!=null)ChooseLayers(model);
        Model dye=ColorModel(model);
        TerrainLighting adaptive=null;
        if(model!=null && fill && Textured && (!Changes || Field==null)){
            if(Field==null)adaptive=model.Lighting;
            else if(model==Field.Surface(Before) || (model==Field.Bank && Field.Flat))adaptive=Field.Layout.Lighting;
        }
        byte[] adjusted=adaptive==null || Before || BaseLight?null:adaptive.Colors;
        V[] attributes=model==null?null:model.UV;
        // Keep the source UV stream immutable. The temporary third component
        // carries height displacement through near clipping and interpolation.
        if(fill && Changes && !Before) {
            if(paintAttributes.Length<p.Length)paintAttributes=new V[p.Length];
            for(int i=0;i<p.Length;i++) {
                paintAttributes[i]=model==null?new V():model.UV[i];
                paintAttributes[i].Z=p[i].Y-mesh.Original[i].Y;
            }
            attributes=paintAttributes;
        }
        // Area 06 has two coincident passes for the pool. An opaque
        // fallback material conceals the submerged trail to Area 10.
        bool ice3=model!=null && model.Member.Leaf=="m04a03d";
        bool ice9=model!=null && model.Member.Leaf=="m04a09d";
        bool pool=fill && Field!=null && Field.Layout.Number==6 && mesh==Field.Layout.World.Surface;
        if(fill)BeginBatches();
        if(fill)for(int i=0;i<mesh.Faces.Length;i++) {
            if(pool && mesh.Faces[i].Part<2)continue;
            // Fog and reflection passes cannot be drawn as opaque walls.
            // Omit them from the textured editor preview only.
            int group=mesh.Faces[i].Part;
            if(Textured && ((ice3 && ((group>=44 && group<=46) || group==51 || group==68)) ||
                (ice9 && (group==57 || (group>=27 && group<=37)))))continue;
            if(Field!=null && Field.Omit(mesh,i))continue;
            var t=mesh.Faces[i];
            V a=projected[t.A],b=projected[t.B],c=projected[t.C];
            if(a.Z<=0 && b.Z<=0 && c.Z<=0)continue;
            V cross=t.Cross(p);
            if(cross.Dot(Cam.Eye-p[t.A])<=0)continue;
            V n=cross.Unit;
            // Narrow bands from retired terrain walls have a geometric
            // normal almost parallel to the ground. Use the stored normal
            // only when all three corners really encode an upper surface.
            if(UsesPackedFloorNormal(model,adaptive,t,p,n))
                n=(model.Normals[t.A]+model.Normals[t.B]+model.Normals[t.C]).Unit;
            float light=0.50f+0.54f*Math.Max(0,n.Dot(sun))+0.16f*Math.Max(0,n.Y);
            if(model==null) {
                int surface=Blend(0x344c5d,0x88bba2,(int)Math.Max(5,Math.Min(250,(p[t.A].Y+1400)*0.09f)));
                Submit(p,t,a,b,c,attributes,null,surface,light,0);
            } else {
                SurfaceLayers.Detail detail=null;
                if(Textured && !layers.Include(i,p,out detail))continue;
                var part=model.Groups[t.Part];
                Texture tex=Textured?part.Texture:null;
                int col=n.Y<0.58f?0x807c70:solid;
                if(part.TextureName!=null && part.TextureName.Contains("_gra"))col=0x728865;
                if(part.TextureName!=null && part.TextureName.Contains("_roc"))col=0x908775;
                // Inserted triangles have no original height to subtract.
                if(Changes && !Before && Field!=null && model==Field.Bank){
                    tex=null;detail=null;col=0x24C5B3;
                }
                Dye paint=null;
                bool lit=adaptive!=null && adaptive.Shows(t.Part);
                if(lit)light*=adaptive.ReferenceGain;
                if(part.Stride>=28 && (lit || (dye!=null && (model==Field.Bank || Field.Layout.Number==4 ||
                    (Field.Layout.Number==9 && LevelDesign.BedMaterial(t.Part)) ||
                    LevelDesign.SoilPart(Field.Layout.Number,t.Part))))){
                    paint=SurfaceDye(model,dye??model,t,lit?adjusted:null);
                }
                if(detail!=null && adaptive!=null && adaptive.Shows(detail.Paint.Part)){
                    // Blend two real material passes after shading each with
                    // its own RGB stream. The original alpha remains the weight.
                    if(paint==null){var white=new V(1,1,1);paint=new Dye(white,white,white);}
                    paint.Overlay=SurfaceDye(model,dye??model,detail.Paint,adjusted);
                }
                Submit(p,t,a,b,c,attributes,tex,col,light,0,detail,paint);
            }
        }
        if(fill)DrawBatches();
        // Tint the corresponding visible fragments once, without hiding
        // subsurface geometry, borrowing the sky texture or changing picks.
        if(pool)foreach(var t in mesh.Faces){
            if(t.Part!=0 || t.Cross(p).Dot(Cam.Eye-p[t.A])<=0)continue;
            Submit(p,t,projected[t.A],projected[t.B],projected[t.C],null,null,0x54b2b3,1,85);
        }
        if(lines || (Normals && fill))for(int i=0;i<mesh.Faces.Length;i++) {
            if(Field!=null && Field.Omit(mesh,i))continue;
            var t=mesh.Faces[i];
            V a=projected[t.A],b=projected[t.B],c=projected[t.C];
            bool xray=!fill && mesh.Member.Leaf.IndexOf("-a-g00",StringComparison.Ordinal)<0 &&
                (Field==null || mesh!=Field.Bank || Extra.Contains("cam") || Extra.Contains("g00-shell"));
            int opacity=model!=null?155:fill?142:175;
            if(lines) {
                int ink=Field!=null && Field.RampLayer && Field.IsRamp(mesh,i)?0xFF9539:line;
                Edge(p[t.A],p[t.B],a,b,ink,opacity,xray);
                Edge(p[t.B],p[t.C],b,c,ink,opacity,xray);
                Edge(p[t.C],p[t.A],c,a,ink,opacity,xray);
            }
            if(Normals && fill) {
                V start=(p[t.A]+p[t.B]+p[t.C])*(1f/3);
                Line(Cam.Project(start),Cam.Project(start+t.Cross(p).Unit*42),0x94bcff,210,false);
            }
        }
    }
    static bool UsesPackedFloorNormal(Model m,TerrainLighting lighting,Tri t,V[] p,V n){
        return m!=null && lighting!=null && lighting.PackedBed && lighting.Shows(t.Part) &&
            n.Y<.8f && t.High(p).Y-t.Low(p).Y<=5 &&
            UpperNormal(m.Normals[t.A]) && UpperNormal(m.Normals[t.B]) && UpperNormal(m.Normals[t.C]);
    }
    static bool UpperNormal(V n){
        return n.Y>=.81f && Math.Abs(n.Length-1)<.03f;
    }
    static Texture Mip(Texture tex,V a,V b,V c,float det) {
        float texArea=Math.Abs((b.X-a.X)*(c.Y-a.Y)-(b.Y-a.Y)*(c.X-a.X));
        while(tex.Coarser!=null && texArea*tex.Width*tex.Height>Math.Abs(det)*2.8f)tex=tex.Coarser;
        return tex;
    }
    void Triangle(V a,V b,V c,V ta,V tb,V tc,Texture tex,int color,float light,int overlay,int first,int last,SurfaceLayers.Detail detail,Dye paint) {
        if(a.Z<=0 || b.Z<=0 || c.Z<=0)return;
        int x0=Math.Max(0,(int)Math.Min(a.X,Math.Min(b.X,c.X))),x1=Math.Min(width-1,(int)Math.Max(a.X,Math.Max(b.X,c.X)));
        int y0=Math.Max(first,(int)Math.Min(a.Y,Math.Min(b.Y,c.Y))),y1=Math.Min(last,(int)Math.Max(a.Y,Math.Max(b.Y,c.Y)));
        if(x1<x0 || y1<y0)return;
        // One near-camera corner can project thousands of pixels off screen.
        // Subtracting two large edge products in float leaves a broken seam
        // even on triangles sharing exact endpoints. Round only after testing.
        double bx=(double)b.X-a.X,by=(double)b.Y-a.Y,cx=(double)c.X-a.X,cy=(double)c.Y-a.Y;
        double area=bx*cy-by*cx;
        if(Math.Abs(area)<0.00001)return;
        float det=(float)area;
        if(tex!=null)tex=Mip(tex,ta,tb,tc,det);
        V sa=new V(),sb=new V(),sc=new V();
        Texture top=null;
        if(detail!=null) {
            top=Mip(detail.Map,detail.A,detail.B,detail.C,det);
            sa=detail.A*a.Z;sb=detail.B*b.Z;sc=detail.C*c.Z;
        }
        double du=cy/area,dv=-by/area,eu=-cx/area,ev=bx/area;
        int lit=Tint(color,light);
        bool showChange=Changes && !Before && (ta.Z!=0 || tb.Z!=0 || tc.Z!=0);
        ta=ta*a.Z;tb=tb*b.Z;tc=tc*c.Z;
        for(int y=y0;y<=y1;y++) {
            double sx=du*(x0+.5-a.X)+eu*(y+.5-a.Y),sy=dv*(x0+.5-a.X)+ev*(y+.5-a.Y);
            int k=y*width+x0;
            for(int x=x0;x<=x1;x++,k++,sx+=du,sy+=dv) {
                double remain=1-sx-sy;
                if(remain< -.00001 || sx< -.00001 || sy< -.00001)continue;
                float r=(float)remain,u=(float)sx,v=(float)sy;
                float depth=r*a.Z+u*b.Z+v*c.Z;
                if(overlay>0) {
                    if(depth*1.03f>=Depth[k])Pixels[k]=Blend(Pixels[k],color,overlay);
                    continue;
                }
                if(depth<=Depth[k])continue;
                int rgb=lit;
                if(tex!=null) {
                    float s=(ta.X*r+tb.X*u+tc.X*v)/depth,t=(ta.Y*r+tb.Y*u+tc.Y*v)/depth;
                    int baseColor=tex.Get(s,t);
                    if(tex.Cutout!=null && baseColor<0)continue;
                    if(top!=null && paint!=null && paint.Overlay!=null){
                        V overlayUV=(sa*r+sb*u+sc*v)*(1/depth);
                        int weight=Math.Max(0,Math.Min(256,(int)overlayUV.Z));
                        rgb=Blend(Modulate(Tint(baseColor,light),paint,a.Z*r,b.Z*u,c.Z*v,depth),
                            Modulate(Tint(top.Get(overlayUV.X,overlayUV.Y),light),paint.Overlay,a.Z*r,b.Z*u,c.Z*v,depth),weight);
                    }else{
                        if(top!=null) {
                            V overlayUV=(sa*r+sb*u+sc*v)*(1/depth);
                            int weight=Math.Max(0,Math.Min(256,(int)overlayUV.Z));
                            baseColor=Blend(baseColor,top.Get(overlayUV.X,overlayUV.Y),weight);
                        }
                        rgb=Tint(baseColor,light);
                        if(paint!=null)rgb=Modulate(rgb,paint,a.Z*r,b.Z*u,c.Z*v,depth);
                    }
                }else if(paint!=null)rgb=Modulate(rgb,paint,a.Z*r,b.Z*u,c.Z*v,depth);
                if(showChange) {
                    float delta=(ta.Z*r+tb.Z*u+tc.Z*v)/depth;
                    float magnitude=Math.Abs(delta);
                    int alpha=(int)Math.Min(192,Math.Min(96*magnitude,92+4*magnitude));
                    rgb=Blend(rgb,delta>0?0xff481b:0x0185ff,alpha);
                }
                Depth[k]=depth;
                Pixels[k]=rgb;
            }
        }
    }
    void Dot(V p,int r,int color) {
        if(p.Z<=0)return;
        for(int i=-r;i<=r;i++)for(int j=-r;j<=r;j++) {
            int x=(int)p.X+j,y=(int)p.Y+i;
            if(x<0||x>=width||y<0||y>=height||i*i+j*j>r*r)continue;
            int at=y*width+x;if(Depth[at]<=p.Z*1.05f)Pixels[at]=i*i+j*j>(r-1)*(r-1)?0x251e19:color;
        }
    }
    void Line(V a,V b,int color,int strength,bool xray) {
        if(a.Z<=0 || b.Z<=0 || (a.X<0 && b.X<0) || (a.Y<0 && b.Y<0) ||
            (a.X>=width && b.X>=width)||(a.Y>=height && b.Y>=height))return;
        if(!ClipLine(ref a,ref b))return;
        float dx=b.X-a.X,dy=b.Y-a.Y;
        int count=Math.Min(12000,(int)Math.Max(Math.Abs(dx),Math.Abs(dy))+1);
        for(int j=0;j<=count;j++) {
            float f=(float)j/count;int x=(int)(a.X+dx*f),y=(int)(a.Y+dy*f);
            if(x<0||x>=width||y<0||y>=height)continue;
            int i=x+y*width;float z=a.Z+f*(b.Z-a.Z);
            if(xray || z*1.009f>=Depth[i])Pixels[i]=Blend(Pixels[i],color,strength);
        }
    }
    public int Pick(Mesh mesh,float x,float y,out V hit,out int vertex,V[] snapshot=null) {
        V ray=Cam.Ray(x,y);
        var p=snapshot??(Before?mesh.Original:mesh.Points);
        hit=new V();int best=-1;float distance=float.MaxValue;vertex=-1;
        bool bestFront=false;
        for(int i=0;i<mesh.Faces.Length;i++) {
            if(Field!=null && Field.Omit(mesh,i))continue;
            bool front=FrontFloors && mesh==priorityMesh && foreground[i];
            if(bestFront && !front)continue;
            var t=mesh.Faces[i];V e=p[t.B]-p[t.A],f=p[t.C]-p[t.A],h=ray.Cross(f);
            float d=e.Dot(h);if(d<=0.0001f)continue;
            // At a shared vertex the float eye and ray can miss all faces
            // by a few ulps. Match the tolerance used by Tri.Project.
            const float epsilon=.00002f;
            var q=Cam.Eye-p[t.A];float u=q.Dot(h)/d;if(u< -epsilon || u>1+epsilon)continue;
            float v=ray.Dot(q.Cross(e))/d;if(v< -epsilon || u+v>1+epsilon)continue;
            float z=f.Dot(q.Cross(e))/d;
            if(z*Cam.Forward.Dot(ray)<1 || (bestFront==front && z>=distance))continue;
            bestFront=front;
            best=i;distance=z;hit=Cam.Eye+ray*z;
            vertex=t.A;
            for(int k=1;k<3;k++)if((p[t[k]]-hit).Length<(p[vertex]-hit).Length)vertex=t[k];
        }
        return best;
    }
}
}
