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
static class LevelPlates {
    [STAThread] static int Main(string[] args) {
        try {
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            FieldSheets.Paired(args[0],args[1]);
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
static partial class FieldSheets {
    const string Gold="#FFBE72", Blue="#9BCEFF";
    static void SavePlate(DrawingVisual visual,string destination,string name,int height=952){
        var image=new RenderTargetBitmap(1440,height,96,96,PixelFormats.Pbgra32);
        image.Render(visual);
        var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(image));
        using(var file=new FileStream(Path.Combine(destination,name+".png"),FileMode.CreateNew))encoder.Save(file);
    }
    static void Match(ZipArchive z,FieldLayout l){
        var level=l.Level;
        Bin.Check(level!=null && level.Physical.Count==5,"Expected the full paired design");
        foreach(var c in level.Physical.Values)
            Bin.Check(Read(z,c.Member,"m01").SequenceEqual(c.Bytes),"SBC read-back mismatch");
        Bin.Check(Read(z,level.InfoMember,"m01").SequenceEqual(level.Info),"SIS read-back mismatch");
        foreach(var row in level.OutputModels)
            Bin.Check(Read(z,row.Key,l.World.Area.Id).SequenceEqual(row.Value),"MOD read-back mismatch");
        var d=Read(z,l.World.Shared.Find(FieldGathering.SetType,"m01d"),"m01");
        foreach(var s in l.Gathering.Sites)
            Bin.Check(s.File=="m01d" && V.Read(d,s.Offset-4).Equals(s.Position),"IPS read-back mismatch");
    }
    static bool PickFace(Collision g,int j,bool four) {
        int k=FieldLayout.Slot(g,j);
        return four?k!=3:k!=0 && k!=17;
    }
    static float LevelAt(Collision g,Collision extra,V point,bool four){
        float h=float.NegativeInfinity;
        for(int j=0;j<g.Faces.Length;j++){
            V w;var t=g.Faces[j];
            if(t.Project(g.Points,point,out w) && PickFace(g,j,four))h=Math.Max(h,t.Y(g.Points,w));
        }
        if(extra!=null)foreach(var t in extra.Faces) {
            V w;
            if(t.Project(extra.Points,point,out w))h=Math.Max(h,t.Y(extra.Points,w));
        }
        return h;
    }
    // Keep the original gaps where the section intersects no original layer.
    static void Transect(DrawingContext d,FieldLayout l,FieldPreview view) {
        var four=l.Number==4;
        var steps=new List<V>();
        if(four)steps.AddRange(new[]{new V(-50,0,-3450),new V(0,0,-2700),new V(-130,0,-2240),
                new V(-840,0,-1440),new V(-1280,0,-620),new V(-1300,0,620),new V(-1100,0,1310),
                new V(410,0,1520),new V(1470,0,2020),new V(2250,0,3200)});
        else foreach(int i in new[]{0,2,3})foreach(var q in FieldWalk.Paths[i])
            if(steps.Count==0 || q.DistanceXZ(steps.Last())>0)steps.Add(q);
        var dist=new List<float>{0};
        for(int k=1;k<steps.Count;k++)dist.Add(dist.Last()+steps[k].DistanceXZ(steps[k-1]));
        Func<double,double> x=v=>134+v/dist.Last()*1214;
        Func<double,double> y=v=>837-(four?(v+2100.0)/2100:(v-1350.0)/7150)*205;
        Box(d,36,606,1368,262,Panel);
        foreach(int mark in four?new[]{-2000,-1400,-800,-200}:new[]{2000,4000,6000,8000}){
            Line(d,134,y(mark),1348,y(mark),MeshLine,1);
            Text(d,mark.ToString("N0"),115,y(mark)-12,16,Sub,false,true);
        }
        foreach(bool before in new[]{true,false}){
            var g=before?new Collision(l.World.Ground.Bytes,l.World.Ground.Member):l.Level.Physical["g00"];
            var path=new List<Point>();
            for(int k=1;k<steps.Count;k++) {
                var a=steps[k-1];var b=steps[k];int count=(int)Math.Ceiling(a.DistanceXZ(b)/8);
                for(int j=k==1?0:1;j<=count;j++){
                    float f=(float)j/count;
                    float h=LevelAt(g,!four && before?view.Local.Ground:null,a+(b-a)*f,four);
                    if(float.IsInfinity(h)){
                        Bin.Check(before,"Missing edited floor in route");
                        if(path.Count>1)Chain(d,path,Stock,4);
                        path.Clear();continue;
                    }
                    Bin.Check(y(h)>=606 && y(h)<868,"Section outside plot");
                    path.Add(new Point(x(dist[k-1]+a.DistanceXZ(b)*f),y(h)));
                }
            }
            if(path.Count>1)Chain(d,path,before?Stock:Edited,before?4.2:3.6);
        }
        double at=x(dist[four?6:steps.FindIndex(v=>v.Z==-260)]);
        Line(d,at,666,at,835,Quiet,1);
        Text(d,four?"09 entrance":"04 entrance",141,714,18,Ink,true);
        Text(d,four?"West court":"Turn to 08",at-12,four?725:672,18,Ink,true,true);
        Text(d,four?"08 entrance":"05 entrance",1346,700,18,Ink,true,true);
        Text(d,four?"Raised channel":"One level across the gap",164,659,18,Edited,true);
        Text(d,four?"Centerline height from 09 through the west court to 08. The lower passage beneath the east bridge is separate.":
            "Centerline height from 04 to 05. The stock section includes the detached platform in its preview position.",36,885,17,Sub);
        Text(d,"Vertical axis in game units. The cameras track the floor. Offline editor renders only. Native movement and transitions are untested.",36,914,16,Quiet);
    }
    static void Comparison(FieldLayout l,string directory) {
        bool four=l.Number==4;
        var local=new FieldPreview(l);
        var panel=new DrawingVisual();
        using(var d=panel.RenderOpen()){
            Box(d,0,0,1440,952,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA "+l.Number.ToString("00")+"     /     JPN 1.2",36,18,17,Edited,true);
            Text(d,"TERRAIN EDITOR     0.6.0",1404,18,17,Sub,true,true);
            Text(d,four?"West basin and entrance from 09":"A single floor across Area 07",34,44,36,Ink,true);
            Text(d,four?"09 arrival     Y  −1,920   →   −200":"04   /   05   /   08     at Y  8,000",1404,54,25,Edited,true,true);
            for(int i=0;i<2;i++){
                bool old=i==0;
                int x=36+692*i;
                var camera=four?new Camera{Pivot=new V(-1620,old?-1280:-140,-1260),Distance=1060,Yaw=.72f,Pitch=.30f}:
                    new Camera{Pivot=new V(130,old?4600:8000,-530),Distance=8350,Pitch=.70f,Yaw=-.12f};
                var view=new Renderer{Field=local,ShowGround=false,Cam=camera,Before=old};
                view.Render(l.World,1014,630);
                d.DrawImage(view.Bitmap,new Rect(x,112,676,420));
                Box(d,x+14,126,old?112:96,37,Paper);
                Text(d,old?"ORIGINAL":"EDITED",x+29,132,17,old?Stock:Edited,true);
            }
            Text(d,"Ground height along the route",36,553,24,Ink,true);
            Line(d,1076,573,1115,573,Stock,4.2);Text(d,"Original",1126,558,19,Sub);
            Line(d,1249,573,1288,573,Edited,3.6);Text(d,"Edited",1300,558,19,Sub);
            Transect(d,l,local);
        }
        SavePlate(panel,directory,l.World.Area.Id+"-comparison");
    }
    sealed class Marker {
        public Point P;
        public Rect Tag;
        public string Label,Color;
        public bool Gate;
    }
    static Rect PickLabel(List<Marker> pins,Marker p,Rect bounds) {
        var best=Rect.Empty;double cost=double.PositiveInfinity;
        double width=p.Label.Length>2?49:33;
        for(int height=28;height<=164;height+=7)for(int i=0;i<16;i++) {
            double a=(i%2==0?1:-1)*((i+1)/2)*Math.PI/8,dx=Math.Cos(a),dy=Math.Sin(a);
            var box=new Rect(p.P.X+height*dx-width/2,p.P.Y+.77*height*dy-11.5,width,23);
            if(!bounds.Contains(box))continue;
            var buffer=box;buffer.Inflate(5,4);
            bool taken=false;double charge=height+i*.25;
            foreach(var m in pins){
                if(buffer.IntersectsWith(new Rect(m.P.X-6,m.P.Y-6,12,12)) || (!m.Tag.IsEmpty && buffer.IntersectsWith(m.Tag))){taken=true;break;}
                if(m==p)continue;
                for(int f=1;f<10;f++){
                    var mid=new Point(p.P.X+height*dx*f/10,p.P.Y+.77*height*dy*f/10);
                    if(m.Tag.Contains(mid) || (m.P-mid).Length<8)charge+=90;
                }
            }
            if(!taken && charge<cost){cost=charge;best=box;}
        }
        Bin.Check(!best.IsEmpty,"No space for "+p.Label);
        return best;
    }
    static string SiteColor(GatherSite s){return s.Review?Gold:Edited;}
    static void AtlasHalf(DrawingContext d,FieldLayout l,int left){
        bool four=l.Number==4;
        var g=l.Level.Physical["g00"];
        var sites=l.Gathering.Sites;
        var ids=Enumerable.Range(0,g.Faces.Length).Where(j=>PickFace(g,j,four)).OrderBy(j=>g.Points[g.Faces[j].A].Y).ToArray();
        var ps=ids.SelectMany(j=>new[]{g.Points[g.Faces[j].A],g.Points[g.Faces[j].B],g.Points[g.Faces[j].C]}).ToList();
        double x0=ps.Min(q=>q.X),x1=ps.Max(q=>q.X),z0=ps.Min(q=>q.Z),z1=ps.Max(q=>q.Z);
        double scale=Math.Min(408/(x1-x0),548/(z1-z0));
        Func<V,Point> map=q=>new Point(left+225+scale*(q.X-(x0+x1)/2),454+scale*(q.Z-(z0+z1)/2));
        Box(d,left,113,676,652,Panel);
        Text(d,"Area "+l.Number.ToString("00"),left+17,124,24,Ink,true);
        Text(d,l.Gathering.Changed+" of "+sites.Count+" heights adjusted",left+430,130,17,Edited,true,true);
        Line(d,left+448,134,left+448,745,MeshLine,1);
        Text(d,"Site",left+462,137,15,Sub,true);
        Text(d,"Stock Y",left+578,137,15,Sub,true,true);
        Text(d,"New Y",left+658,137,15,Sub,true,true);
        foreach(int j in ids) {
            var t=g.Faces[j];
            var geo=new StreamGeometry();
            using(var ctx=geo.Open()){
                ctx.BeginFigure(map(g.Points[t.A]),true,true);
                ctx.LineTo(map(g.Points[t.B]),true,false);ctx.LineTo(map(g.Points[t.C]),true,false);
            }
            var shade=Gradient.Of(t,g.Points);
            string color=shade.Area<=0 || FloorMetrics.Angle(shade)>20?"#2A4151":"#385569";
            d.DrawGeometry(Paint(color),new Pen(Paint("#304C5F"),.66),geo);
        }
        var pins=new List<Marker>();
        foreach(var s in sites)pins.Add(new Marker{P=map(s.Position),Label=s.Label,Color=SiteColor(s),Tag=Rect.Empty});
        foreach(var a in l.Gates.Where(q=>q.Arrival))
            pins.Add(new Marker{P=map(a.Position),Label=a.Peer.ToString("00"),Color=Blue,Tag=Rect.Empty,Gate=true});
        foreach(var p in pins){
            p.Tag=PickLabel(pins,p,new Rect(left+6,164,436,583));
            var target=new Point(p.Tag.X+p.Tag.Width/2,p.Tag.Y+p.Tag.Height/2);
            Line(d,p.P.X,p.P.Y,target.X,target.Y,p.Color,1.35);
        }
        foreach(var p in pins){
            d.DrawRoundedRectangle(Paint(Paper),null,p.Tag,4,4);
            Text(d,p.Label,p.Tag.X+(p.Label.Length>2?8:7),p.Tag.Y,15,p.Color,true);
            if(p.Gate){
                d.DrawRectangle(Paint(Blue),new Pen(Paint(Paper),2),new Rect(p.P.X-6,p.P.Y-6,12,12));
            }else d.DrawEllipse(Paint(p.Color),new Pen(Paint(Paper),1.8),p.P,5.5,5.5);
        }
        for(int i=0;i<sites.Count;i++){
            var s=sites[i];int y=175+i*40;
            Line(d,left+461,y-9,left+658,y-9,MeshLine,1);
            Text(d,s.Label,left+462,y,17,SiteColor(s),true);
            Text(d,s.Original.Y.ToString("N0"),left+578,y,17,Sub,false,true);
            Text(d,s.Position.Y.ToString("N0"),left+658,y,17,Ink,true,true);
        }
    }
    static void GatheringSheet(List<FieldLayout> rooms,string destination){
        var panel=new DrawingVisual();
        using(var d=panel.RenderOpen()){
            Box(d,0,0,1440,965,Paper);
            Text(d,"ANCESTRAL STEPPE     /     GATHERING     /     JPN 1.2",36,18,17,Edited,true);
            Text(d,"TERRAIN EDITOR     0.6.0",1404,18,17,Sub,true,true);
            Text(d,"Where to check gathering in the field",34,44,36,Ink,true);
            string[] names={"Follows G00","Review first","Entrance"};
            string[] colors={Edited,Gold,Blue};
            for(int i=0;i<3;i++){
                int x=new[]{917,1069,1280}[i];
                if(i<2)d.DrawEllipse(Paint(colors[i]),null,new Point(x,73),6,6);
                else Box(d,x-6,67,12,12,Blue);
                Text(d,names[i],x+15,59,18,Sub);
            }
            AtlasHalf(d,rooms.Single(l=>l.Number==4),36);
            AtlasHalf(d,rooms.Single(l=>l.Number==7),728);
            Text(d,"Under the bridge",37,787,21,Gold,true);
            Text(d,"G2.3 keeps its original height on the lower path.",37,821,18,Ink);
            Text(d,"F2 follows the raised entrance from 09.",37,846,18,Ink);
            Text(d,"Three estimated supports",728,787,21,Gold,true);
            Text(d,"F1 and G2.2 use two possible platform heights.",728,821,18,Ink);
            Text(d,"G2.1 uses the original rock edge by the east entrance.",728,846,18,Ink);
            Line(d,36,889,1404,889,MeshLine,1);
            Text(d,"F = fixed record     /     G = grouped candidate     /     Y rounded to game units     /     +X right, +Z down     /     Arrival numbers identify neighboring areas.",36,899,16,Sub);
            Text(d,"All 27 XZ positions and the four reward tables are unchanged. Quest selection, prompts and collection still require in-game testing.",36,927,16,Sub);
        }
        SavePlate(panel,destination,"gathering",965);
    }
    public static void Paired(string root,string destination){
        var source=Source.Default(Profile.All[0]);
        Output.Guard(source,destination);Directory.CreateDirectory(destination);
        var dir=Path.Combine(root,"Fields-04-07-Level-Azahar-all");
        var plan=FieldProject.Read(Path.Combine(dir,"Steppe.mhfield"));
        var rooms=new List<FieldLayout>();
        using(var zip=ZipFile.OpenRead(Path.Combine(dir,"JPN-Fields-04-07-Level-Azahar.zip"))){
            foreach(var row in plan.Areas.Where(a=>a.Include)){
                var l=FieldLayout.Open(source,row);
                Match(zip,l);
                rooms.Add(l);
                Comparison(l,destination);
                Console.WriteLine("Verified ZIP to preview   "+row.Area);
            }
        }
        Bin.Check(rooms.Count==2,"Use the 04 + 07 pair");
        GatheringSheet(rooms,destination);
    }
}
}
