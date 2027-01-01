using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
// Matched cameras and sections for the private JPN pair. Refuse a preview if
// re-encoding the reopened plan differs from the ZIP's surface or ground.
static partial class FieldSheets {
    const string Paper="#101921",Panel="#182631",Ink="#F3F6F7",Sub="#AEC0CE",Quiet="#7891A4",
        Edited="#71E6C2",Stock="#ECAF74",MeshLine="#284353";
    static readonly Dictionary<string,Brush> brushes=new Dictionary<string,Brush>();
    static Brush Paint(string rgb) {
        Brush v;
        if(!brushes.TryGetValue(rgb,out v)){
            v=(Brush)new BrushConverter().ConvertFromString(rgb);v.Freeze();brushes.Add(rgb,v);
        }
        return v;
    }
    static void Text(DrawingContext d,string s,double x,double y,double size,string color,bool bold=false,bool right=false) {
        var f=new FormattedText(s,CultureInfo.InvariantCulture,FlowDirection.LeftToRight,
            new Typeface(new FontFamily("Segoe UI"),FontStyles.Normal,bold?FontWeights.SemiBold:FontWeights.Normal,
                FontStretches.Normal),size,Paint(color),1.0);
        d.DrawText(f,new Point(right?x-f.Width:x,y));
    }
    static void Box(DrawingContext d,double x,double y,double w,double h,string color) {
        d.DrawRectangle(Paint(color),null,new Rect(x,y,w,h));
    }
    static void Line(DrawingContext d,double x,double y,double u,double v,string color,double width) {
        d.DrawLine(new Pen(Paint(color),width),new Point(x,y),new Point(u,v));
    }
    static void Chain(DrawingContext d,List<Point> points,string color,double width) {
        var geo=new StreamGeometry();
        using(var ctx=geo.Open()){
            ctx.BeginFigure(points[0],false,false);
            ctx.PolyLineTo(points.Skip(1).ToList(),true,false);
        }
        d.DrawGeometry(null,new Pen(Paint(color),width){LineJoin=PenLineJoin.Round},geo);
    }
    static void South(DrawingContext d,FieldLayout layout,FieldStats stats,bool old,int x) {
        var ids=FieldStats.SouthFaces(layout);
        var g=layout.World.Ground;var p=old?g.Original:g.Points;
        var points=ids.SelectMany(i=>Enumerable.Range(0,3).Select(j=>p[g.Faces[i][j]])).ToList();
        double left=points.Min(v=>v.X),right=points.Max(v=>v.X),top=points.Min(v=>v.Z),bottom=points.Max(v=>v.Z);
        double scale=Math.Min(416/(right-left),230/(bottom-top));
        Func<V,Point> project=v=>new Point(x+234+(v.X-(left+right)*.5)*scale,739+(v.Z-(top+bottom)*.5)*scale);
        Box(d,x,606,676,264,Panel);
        foreach(int id in ids.OrderBy(i=>i)){
            var t=g.Faces[id];var grade=Gradient.Of(t,p);
            if(grade.Area<=0)continue;
            double a=FloorMetrics.Angle(grade);
            var geo=new StreamGeometry();
            using(var ctx=geo.Open()){
                ctx.BeginFigure(project(p[t.A]),true,true);
                ctx.LineTo(project(p[t.B]),true,false);ctx.LineTo(project(p[t.C]),true,false);
            }
            string col=a<=10?Edited:a<=22?"#547388":"#AE685B";
            d.DrawGeometry(Paint(col),new Pen(Paint(MeshLine),.65),geo);
        }
        var m=stats.South;
        double frac=old?m.Before:m.After;
        double large=old?m.ConnectedBefore:m.ConnectedAfter;
        Text(d,"At or below 10°",x+452,638,17,Sub);
        Text(d,frac.ToString("0.0")+"%",x+450,661,37,old?Ink:Edited,true);
        Text(d,"Largest gentle patch",x+452,744,17,Sub);
        Text(d,(large/1e6).ToString("0.00")+" M",x+450,765,35,old?Ink:Edited,true);
        Text(d,"square game units",x+452,812,15,Quiet);
    }
    static void ProfilePlot(DrawingContext d,Collision orig,Collision newer,Collision local) {
        var steps=new List<V>();
        foreach(int i in new[]{0,2,3})foreach(var q in FieldWalk.Paths[i]) {
            if(steps.Count==0 || q.DistanceXZ(steps.Last())>0)steps.Add(q);
        }
        var dist=new List<float>{0};
        for(int k=1;k<steps.Count;k++)dist.Add(dist.Last()+steps[k].DistanceXZ(steps[k-1]));
        Func<double,double> x=v=>133+v/dist.Last()*1218;
        Func<double,double> y=v=>844-(v-1500)/7000*207;
        Box(d,36,606,1368,264,Panel);
        for(int i=2000;i<=8000;i+=2000) {
            Line(d,133,y(i),1351,y(i),MeshLine,1);
            Text(d,i.ToString("N0"),116,y(i)-12,16,Sub,false,true);
        }
        double turn=x(dist[Array.FindIndex(steps.ToArray(),v=>v.Z==-260)]);
        double cliff=x(dist[steps.FindIndex(v=>v.Z==-1760)]+220);
        Line(d,turn,657,turn,845,Quiet,1);
        Text(d,"Fork to 08",turn-99,634,17,Ink,true);
        Text(d,"Climb to 05",cliff+16,767,17,Edited,true);
        Line(d,cliff,740,cliff,781,Edited,1.5);
        Text(d,"From 04",151,749,17,Ink,true);
        Text(d,"To 05",1349,669,17,Ink,true,true);
        foreach(bool before in new[]{true,false}){
            var g=before?orig:newer;
            var path=new List<Point>();
            for(int k=1;k<steps.Count;k++) {
                var a=steps[k-1];var b=steps[k];int n=(int)Math.Ceiling(a.DistanceXZ(b)/8);
                for(int j=k==1?0:1;j<=n;j++){
                    float f=(float)j/n;
                    var q=a+(b-a)*f;
                    float h=FieldWalk.Height(g,q);
                    foreach(var tri in local.Faces){
                        V w;
                        if(tri.Project(local.Points,q,out w))h=Math.Max(h,tri.Y(local.Points,w));
                    }
                    if(h<1000 || h>9000) {
                        if(path.Count>1)Chain(d,path,before?Stock:Edited,before?5:3);
                        path.Clear();continue;
                    }
                    path.Add(new Point(x(dist[k-1]+a.DistanceXZ(b)*f),y(h)));
                }
            }
            if(path.Count>1)Chain(d,path,before?Stock:Edited,before?5:3);
        }
    }
    static byte[] Read(ZipArchive zip,Entry member,string arc){
        var entry=zip.Entries.Single(e=>e.Name==arc+".arc");
        using(var raw=new MemoryStream()) {
            using(var stream=entry.Open())stream.CopyTo(raw);
            var contents=new Arc(raw.ToArray());
            return contents.Raw(contents.Entries.Single(e=>e.Id==member.Id));
        }
    }
    static Collision Check(ZipArchive zip,FieldLayout l,string name){
        var mesh=l.World.Surface;var ground=l.World.Ground;
        byte[] m=FieldStreams.EncodeModel(mesh),g=ground.EncodeField(l.Route);
        if(l.Route){
            m=EarthworkModel.Append(new Model(m,mesh.Member),l.Bank);
            g=Collision.InspectField(g,ground.Member).AddCauseway(l.Bank);
        }
        var fromZip=Read(zip,ground.Member,"m01");
        Bin.Check(Read(zip,mesh.Member,name).SequenceEqual(m) && fromZip.SequenceEqual(g),"Different bytes for "+name);
        return Collision.InspectField(fromZip,ground.Member);
    }
    static void Draw(ZipArchive zip,FieldLayout l,string name,string destination) {
        bool four=l.Number==4;
        var g=Check(zip,l,name);
        var metrics=FieldStats.Measure(l);var local=new FieldPreview(l);
        var orig=new Collision(l.World.Ground.Bytes,l.World.Ground.Member);
        var panel=new DrawingVisual();
        using(var d=panel.RenderOpen()){
            Box(d,0,0,1440,952,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA "+l.Number.ToString("00")+"     /     JPN 1.2",36,21,17,Edited,true);
            Text(d,"TERRAIN EDITOR     0.5.1",1404,21,17,Sub,true,true);
            Text(d,four?"A broader, gentler south floor":"A continuous lower approach",34,46,36,Ink,true);
            string title=four?(metrics.South.ConnectedAfter/metrics.South.ConnectedBefore).ToString("0.00")+"× connected area":"One upper climb retained";
            Text(d,title,1404,54,26,Edited,true,true);
            for(int i=0;i<2;i++){
                int x=36+692*i;
                var camera=four?new Camera{Pivot=new V(-1350,-410,1390),Yaw=-1.39f,Pitch=.49f,Distance=3640}:
                    new Camera{Pivot=new V(0,4070,2090),Yaw=.045f,Pitch=.48f,Distance=6630};
                var view=new Renderer{Cam=camera,Field=local,ShowGround=false,Before=i==0};
                view.Render(l.World,1014,643);
                d.DrawImage(view.Bitmap,new Rect(x,110,676,428));
                Box(d,x+16,126,i==0?112:108,37,Paper);
                Text(d,i==0?"ORIGINAL":"EDITED",x+32,132,17,i==0?Stock:Edited,true);
            }
            if(four){
                Text(d,"South floor     /     241 ground faces",36,555,23,Ink,true);
                int j=0;
                foreach(string label in new[]{"Up to 10°","10° to 22°","Above 22°"}){
                    int x=933+161*j;
                    Box(d,x,569,14,14,new[]{Edited,"#547388","#AE685B"}[j]);
                    Text(d,label,x+22,562,18,Sub);j++;
                }
                South(d,l,metrics,true,36);South(d,l,metrics,false,728);
                Text(d,"Same camera above. The maps below use the same XZ projection and shared-edge connections. Thresholds are design choices.",36,887,17,Sub);
            }else{
                Text(d,"Surface height along the route from 04 to 05",36,555,23,Ink,true);
                Line(d,1076,576,1115,576,Stock,4);Text(d,"Original",1126,561,19,Sub);
                Line(d,1249,576,1288,576,Edited,4);Text(d,"Edited",1300,561,19,Sub);
                ProfilePlot(d,orig,g,local.Local.Ground);
                Text(d,"Height in game units against distance traveled. Vertical scale compressed. The local platform is in its preview position.",36,887,17,Sub);
            }
            Text(d,"Offline editor render     /     Reopened plan checked against the exported model and ground     /     In-game behavior unverified",36,914,16,Quiet);
        }
        var image=new RenderTargetBitmap(1440,952,96,96,PixelFormats.Pbgra32);image.Render(panel);
        var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(image));
        using(var file=new FileStream(Path.Combine(destination,name+"-comparison.png"),FileMode.CreateNew))encoder.Save(file);
    }
    [STAThread] static int Main(string[] args){
        try {
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            var source=Source.Default(Profile.All[0]);
            var dir=Path.Combine(args[0],"Fields-04-07-Approach-Azahar-all");
            var plan=FieldProject.Read(Path.Combine(dir,"Steppe.mhfield"));
            Output.Guard(source,args[1]);Directory.CreateDirectory(args[1]);
            using(var z=ZipFile.OpenRead(Path.Combine(dir,"JPN-Fields-04-07-Approach-Azahar.zip"))){
                foreach(var row in plan.Areas.Where(a=>a.Include)){
                    Bin.Check(row.Area=="m01a04" || row.Area=="m01a07","Use the 04 + 07 pair");
                    Draw(z,FieldLayout.Open(source,row),row.Area,args[1]);Console.WriteLine("Verified ZIP to preview   "+row.Area);
                }
            }
            return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
