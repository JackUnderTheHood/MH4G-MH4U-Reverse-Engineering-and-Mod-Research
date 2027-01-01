using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
// Draw directly from the checked projects. These maps use an orthographic
// XZ projection so both states have the same scale, even on high platforms.
sealed class SteppeAtlas {
    const int Ink=0xeef4fa,Dim=0xafc1d3,Mint=0x7be5c3,Bg=0x101821,Panel=0x182430,Land=0x344556;
    const int W=1600,H=1080;
    static readonly Dictionary<int,Brush> colors=new Dictionary<int,Brush>();
    static Brush Tint(int rgb) {
        Brush paint;
        if(!colors.TryGetValue(rgb,out paint)) {
            paint=new SolidColorBrush(Color.FromRgb((byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb));
            paint.Freeze();colors.Add(rgb,paint);
        }
        return paint;
    }
    static void Label(DrawingContext d,string text,double x,double y,double size,int rgb=Ink,bool bold=false,bool right=false) {
        var t=new FormattedText(text,CultureInfo.InvariantCulture,FlowDirection.LeftToRight,
            new Typeface(bold?"Segoe UI Semibold":"Segoe UI"),size,Tint(rgb),1.0);
        d.DrawText(t,new Point(right?x-t.Width:x,y));
    }
    readonly Scene world;
    readonly Collision g;
    readonly FloorMetrics.Spot[] spots;
    readonly FloorMetrics metrics;
    readonly List<int> changed=new List<int>(),fixedFaces=new List<int>();
    readonly double cx,cz,scale;
    double all,low0,low1,outside,outsideLow;
    // The original SBC extends to a 20,000 x 20,000 square. Separate its
    // perimeter components using unambiguous pairs of native 2/4 edges.
    // These are geometric groups. Nothing here infers a playable surface.
    bool[] OuterComponents() {
        var next=adjacency=g.Faces.Select(t=>new List<int>()).ToArray();
        var pair=new Dictionary<long,List<int>>();
        var outsideFace=new bool[g.Faces.Length];
        var seeds=new Queue<int>();
        for(int f=0;f<g.Faces.Length;f++) {
            var t=g.Faces[f];
            for(int j=0;j<3;j++) {
                int i=t[j],k=t[(j+1)%3];
                var p=g.Original[i];
                if(!outsideFace[f] && (Math.Abs(p.X)==10000 || Math.Abs(p.Z)==10000)) {
                    outsideFace[f]=true;seeds.Enqueue(f);
                }
                var code=g.Bytes[g.FaceAt+32*f+24+j];
                if(code!=2 && code!=4)continue;
                long key=((long)Math.Min(i,k)<<32)|(uint)Math.Max(i,k);
                List<int> ids;
                if(!pair.TryGetValue(key,out ids))pair[key]=ids=new List<int>();
                ids.Add(f);
            }
        }
        foreach(var p in pair.Values)if(p.Count==2) {
            next[p[0]].Add(p[1]);next[p[1]].Add(p[0]);
        }
        while(seeds.Count>0)foreach(int f in next[seeds.Dequeue()])if(!outsideFace[f]) {
            outsideFace[f]=true;seeds.Enqueue(f);
        }
        return outsideFace;
    }
    SteppeAtlas(Scene w) {
        world=w;g=w.Ground;
        var exterior=OuterComponents();
        var interior=g.Faces.Where((t,j)=>!exterior[j]).SelectMany(t=>new[]{g.Original[t.A],g.Original[t.B],g.Original[t.C]});
        var lo=interior.Aggregate(V.Min);var hi=interior.Aggregate(V.Max);
        cx=(hi.X+lo.X)*.5;cz=(hi.Z+lo.Z)*.5;
        scale=Math.Min(707.0/(hi.X-lo.X),572.0/(hi.Z-lo.Z));
        spots=FloorMetrics.Spots(w);metrics=FloorMetrics.Measure(w);
        for(int f=0;f<g.Faces.Length;f++) {
            var t=g.Faces[f];
            var a=Gradient.Of(t,g.Original);var b=Gradient.Of(t,g.Points);
            if(exterior[f]) {
                Bin.Check(!t.Changed(g.Original,g.Points) && !w.Rules.Allowed(t.A) &&
                    !w.Rules.Allowed(t.B) && !w.Rules.Allowed(t.C),"Screened triangle at map perimeter");
                outside+=a.Area;
                if(FloorMetrics.Angle(a)<=10)outsideLow+=a.Area;
                continue;
            }
            if(t.Changed(g.Original,g.Points))changed.Add(f);else fixedFaces.Add(f);
            if(a.Area<=0)continue;
            all+=a.Area;
            if(FloorMetrics.Angle(a)<=10)low0+=a.Area;
            if(FloorMetrics.Angle(b)<=10)low1+=b.Area;
        }
        Bin.Check(changed.Count==metrics.ChangedFaces && spots.Length>0 &&
            Math.Abs((low1-low0)-(metrics.After.Under10-metrics.Before.Under10))<.01,"Atlas footprint mismatch");
    }
    Point Map(int x,V p) {return new Point(x+379+(p.X-cx)*scale,484+(p.Z-cz)*scale);}
    void Draw(DrawingContext d,int x,bool edit) {
        var p=edit?g.Points:g.Original;
        d.DrawRoundedRectangle(Tint(Panel),null,new Rect(x,128,758,702),10,10);
        Label(d,edit?"EDITED":"ORIGINAL",x+22,146,18,edit?Mint:Ink,true);
        Label(d,string.Format("{0:0.00}%   ≤10°   /   checked",100*(edit?metrics.After:metrics.Before).Under10/metrics.SurveyArea),x+736,143,21,edit?Mint:Ink,true,true);
        var inner=new Pen(Tint(0x1e2b38),.65);
        var gray=new Pen(Tint(Land),.75);
        var perimeter=new Pen(Tint(0x90a5b9),1.15);
        // Use the same stacking order for both views. Changed faces come
        // last so a floor under an overhang can still be located.
        foreach(var group in new[]{fixedFaces,changed}) {
            foreach(int f in group.OrderBy(i=>i==spots[0].Face?float.MaxValue:g.Faces[i].Low(g.Original).Y)) {
                var t=g.Faces[f];
                int color=group==fixedFaces?Land:Renderer.GradeColor(FloorMetrics.Angle(Gradient.Of(t,p)));
                var geometry=new StreamGeometry();
                using(var path=geometry.Open()) {
                    path.BeginFigure(Map(x,p[t.A]),true,true);
                    path.LineTo(Map(x,p[t.B]),true,false);
                    path.LineTo(Map(x,p[t.C]),true,false);
                }
                geometry.Freeze();
                d.DrawGeometry(Tint(color),group==fixedFaces?gray:inner,geometry);
            }
            foreach(int f in group) {
                var t=g.Faces[f];
                for(int j=0;j<3;j++)if(g.Bytes[g.FaceAt+32*f+24+j]==0)
                    d.DrawLine(perimeter,Map(x,p[t[j]]),Map(x,p[t[(j+1)%3]]));
            }
        }
        var site=Map(x,spots[0].Center);
        d.DrawEllipse(null,new Pen(Tint(Bg),6),site,11,11);
        d.DrawEllipse(null,new Pen(Tint(0xffffff),3),site,11,11);
        double dy=799;
        double length=1000*scale;
        var bar=new Pen(Tint(Dim),2);
        d.DrawLine(bar,new Point(x+24,dy),new Point(x+24+length,dy));
        foreach(double dx in new[]{24,24+length})d.DrawLine(bar,new Point(x+dx,dy-5),new Point(x+dx,dy+5));
        Label(d,"1,000 units",x+35+length,dy-12,16,Dim);
        Label(d,"+X right     /     +Z down",x+735,dy-13,17,Dim,false,true);
    }
    void Sheet(string path) {
        var art=new DrawingVisual();
        TextOptions.SetTextFormattingMode(art,TextFormattingMode.Display);
        var stop=spots[0];
        using(var d=art.RenderOpen()) {
            d.DrawRectangle(Tint(Bg),null,new Rect(0,0,W,H));
            Label(d,"ANCESTRAL STEPPE     /     M01     /     GROUND COLLISION",32,18,17,Mint,true);
            Label(d,"Area "+world.Area.Id.Substring(4)+"    ·    Where the terrain changed",30,47,34,Ink,true);
            Label(d,"MH4G  /  MH4U      •      0.4.1      •      OFFLINE",1568,18,17,Dim,false,true);
            int[] bounds={3,6,10,22,90};
            string[] labels={"≤3°","3–6°","6–10°","10–22°",">22°"};
            for(int i=0;i<bounds.Length;i++) {
                double x=813+i*107;
                d.DrawRoundedRectangle(Tint(Renderer.GradeColor(bounds[i])),null,new Rect(x,66,17,17),4,4);
                Label(d,labels[i],x+25,61,18);
            }
            d.DrawRoundedRectangle(Tint(Land),null,new Rect(1365,66,17,17),4,4);
            Label(d,"Unchanged face",1391,61,18);
            Draw(d,32,false);Draw(d,810,true);
            Label(d,"First N stop    /    Face "+stop.Face,33,855,23,Ink,true);
            Label(d,string.Format("X {0:0.0}     Z {1:0.0}      ·      {2:0.0}°  →  {3:0.0}°",stop.Center.X,stop.Center.Z,stop.Before,stop.After),33,895,20,Mint,true);
            Label(d,"Changed interior",550,855,23,Ink,true);
            Label(d,string.Format("{0:N0} of {1:N0} faces    ·    {2:0.00}% of area",changed.Count,changed.Count+fixedFaces.Count,metrics.ChangedArea*100/all),550,895,20,Mint,true);
            Label(d,"Whole interior    /    ≤10°",1105,855,23,Ink,true);
            Label(d,string.Format("{0:0.00}%   →   {1:0.00}% of area",low0*100/all,low1*100/all),1105,895,20,Mint,true);
            d.DrawLine(new Pen(Tint(Land),1),new Point(32,949),new Point(1568,949));
            Label(d,"The ring locates the first N stop. Colors show the slopes of changed triangles in both states. Pale lines trace original type 0 edges.",33,970,18,Dim);
            Label(d,"Checked covers faces touching screened points. Interior excludes components touching ±10,000 X or Z. XZ area counts floors separately.",33,1000,18,Dim);
            Label(d,"Changed faces draw on top. Minimap orientation may differ. Edge markers do not identify jump or climb triggers.",33,1030,18,Dim);
        }
        SaveImage(art,path,W,H);
    }
    // Enlarge the same footprint on both sides. The largest group before
    // the edit can be elsewhere, so describe only this group's old pieces.
    List<int>[] adjacency;
    List<HashSet<int>> Groups(V[] points) {
        var pool=new HashSet<int>();
        for(int f=0;f<g.Faces.Length;f++) {
            var t=g.Faces[f];
            if(!world.Rules.Allowed(t.A) && !world.Rules.Allowed(t.B) && !world.Rules.Allowed(t.C))continue;
            var grad=Gradient.Of(t,points);
            if(grad.Area>0 && FloorMetrics.Angle(grad)<=10)pool.Add(f);
        }
        var groups=new List<HashSet<int>>();
        while(pool.Count>0) {
            var work=new List<int>{pool.Min()};
            pool.Remove(work[0]);
            for(int j=0;j<work.Count;j++)foreach(int other in adjacency[work[j]])if(pool.Remove(other))work.Add(other);
            groups.Add(new HashSet<int>(work));
        }
        return groups.OrderByDescending(SizeOf).ToList();
    }
    double SizeOf(HashSet<int> group) {return group.Sum(i=>Gradient.Of(g.Faces[i],g.Original).Area);}
    static void SaveImage(DrawingVisual art,string path,int width,int height) {
        var pixels=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        pixels.Render(art);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(pixels));
        using(var file=new FileStream(path,FileMode.CreateNew))png.Save(file);
    }
    void JoinedFloor(string path) {
        var old=Groups(g.Original);
        var target=Groups(g.Points)[0];
        var pieces=old.Where(q=>q.Overlaps(target)).ToArray();
        var kept=new HashSet<int>(pieces.SelectMany(s=>s));
        Bin.Check(kept.IsSubsetOf(target) && Math.Abs(SizeOf(target)-metrics.After.Largest10)<.01 &&
            Math.Abs(SizeOf(old.First())-metrics.Before.Largest10)<.01,"Connected footprint mismatch");
        var vertices=target.SelectMany(i=>new[]{g.Faces[i].A,g.Faces[i].B,g.Faces[i].C}).Distinct().Select(k=>g.Original[k]).ToArray();
        V lo=vertices.Aggregate(V.Min),hi=vertices.Aggregate(V.Max);
        V center=(lo+hi)*.5f;
        double zoom=Math.Min(322.0/(hi.X-lo.X),520.0/(hi.Z-lo.Z));
        var examples=Enumerable.Range(0,spots.Length).Where(i=>target.Contains(spots[i].Face) && !kept.Contains(spots[i].Face)).Take(2).ToArray();
        Bin.Check(examples.Length==2 && pieces.Length>=2,"This locator expects the original Area 07 preset");
        var surrounding=new HashSet<int>(target);
        for(int pass=0;pass<4;pass++)foreach(int i in surrounding.ToArray())surrounding.UnionWith(adjacency[i]);
        var art=new DrawingVisual();
        TextOptions.SetTextFormattingMode(art,TextFormattingMode.Display);
        using(var d=art.RenderOpen()) {
            const int pale=0x7be5c3,gold=0xf7bb64,blue=0x68beff;
            d.DrawRectangle(Tint(Bg),null,new Rect(0,0,1410,958));
            Label(d,"ANCESTRAL STEPPE     /     AREA 07     /     GROUND COLLISION",35,18,17,pale,true);
            Label(d,"A longer stretch of gentle ground",33,48,34,Ink,true);
            Label(d,"TERRAIN EDITOR   0.4.1     /     OFFLINE",1376,18,16,Dim,true,true);
            int[] colors={pale,gold,blue};
            string[] keys={"Already ≤10°","Above 10° before","Newly ≤10°"};
            for(int i=0;i<3;i++) {
                double x=827+187*i;
                d.DrawRoundedRectangle(Tint(colors[i]),null,new Rect(x,68,16,16),4,4);
                Label(d,keys[i],x+24,62,17);
            }
            for(int state=0;state<2;state++) {
                int x=34+684*state;
                var pane=new Rect(x,119,658,665);
                var frame=new RectangleGeometry(pane,12,12);
                d.DrawGeometry(Tint(Panel),null,frame);
                Func<V,Point> place=p=>new Point(x+315+(p.X-center.X)*zoom,477+(p.Z-center.Z)*zoom);
                d.PushClip(new RectangleGeometry(new Rect(x+8,190,642,576)));
                var contour=new Pen(Tint(0x101f30),1.2);
                foreach(int k in surrounding.OrderBy(f=>target.Contains(f)?1:0)) {
                    var t=g.Faces[k];
                    int fill=!target.Contains(k)?0x273644:kept.Contains(k)?pale:state==0?gold:blue;
                    var geom=new StreamGeometry();
                    using(var ctx=geom.Open()) {
                        ctx.BeginFigure(place(g.Original[t.A]),true,true);
                        ctx.LineTo(place(g.Original[t.B]),true,false);
                        ctx.LineTo(place(g.Original[t.C]),true,false);
                    }
                    d.DrawGeometry(Tint(fill),contour,geom);
                }
                d.Pop();
                Label(d,state==0?"ORIGINAL":"EDITED",x+22,137,17,state==0?Dim:Mint,true);
                Label(d,state==0?pieces.Length+" separate patches":"1 connected patch",x+22,159,20,Ink,true);
                Label(d,string.Format("{0:N0} units²",SizeOf(state==0?kept:target)),x+636,141,25,state==0?Ink:Mint,true,true);
                foreach(int id in examples) {
                    var stop=spots[id];var p=place(stop.Center);
                    double lx=state==0?x+22:x+488;
                    var q=new Point(lx+74,p.Y);
                    d.DrawLine(new Pen(Tint(Bg),4),p,q);
                    d.DrawLine(new Pen(Tint(Ink),1.5),p,q);
                    d.DrawEllipse(null,new Pen(Tint(Bg),5),p,8,8);
                    d.DrawEllipse(Tint(state==0?gold:blue),new Pen(Tint(Ink),2),p,8,8);
                    d.DrawRoundedRectangle(Tint(Bg),new Pen(Tint(0x506577),1),new Rect(lx,p.Y-36,148,72),7,7);
                    Label(d,"N × "+(id+1)+"   /   f"+stop.Face,lx+12,p.Y-28,16,Dim,true);
                    Label(d,(state==0?stop.Before:stop.After).ToString("0.0")+"°",lx+11,p.Y-8,25,state==0?gold:blue,true);
                }
                double span=500*zoom;
                var pen=new Pen(Tint(Dim),2);
                d.DrawLine(pen,new Point(x+22,750),new Point(x+22+span,750));
                foreach(double xx in new[]{x+22,x+22+span})d.DrawLine(pen,new Point(xx,745),new Point(xx,755));
                Label(d,"500 units",x+30+span,737,17,Dim);
                Label(d,"+X right     /     +Z down",x+635,737,17,Dim,false,true);
            }
            Label(d,"Find this spot    /    Steppe pack…   →   Area 07   →   Preview   →   T   →   G   →   N twice",35,811,21,Ink,true);
            Label(d,"Press N twice more for the second marker. Drag the divider in X mode to compare the same ground.",35,850,18,Dim);
            Label(d,"The two plans show the same "+target.Count+" triangles. Totals count only faces at or below 10° inside this footprint, projected onto XZ.",35,882,18,Dim);
            Label(d,"The largest original patch in the checked area was elsewhere. This map does not measure walkability in the game.",35,914,18,Dim);
        }
        SaveImage(art,path,1410,958);
    }
    void Export(string root,StreamWriter points,StreamWriter totals) {
        Sheet(Path.Combine(root,world.Area.Id+".png"));
        if(world.Area.Id=="m01a07")JoinedFloor(Path.Combine(root,"area-07-connected.png"));
        int n=0;
        foreach(var s in spots) {
            var t=g.Faces[s.Face];
            double y0=((double)g.Original[t.A].Y+g.Original[t.B].Y+g.Original[t.C].Y)/3;
            points.WriteLine("{0},{1},{2},{3},{4:0.000},{5:0.000},{6:0.000},{7:0.000},{8:0.000},{9:0.000}",
                world.Area.Id,++n,s.Face,s.Vertex,s.Center.X,s.Center.Z,y0,s.Center.Y,s.Before,s.After);
        }
        totals.WriteLine("{0},{1},{2},{3:F6},{4:F6},{5:F6},{6:F6},{7:F6},{8},{9},{10:F6},{11:F6},{12:F6}",
            world.Area.Id,changed.Count,g.Faces.Length,metrics.SurveyArea,metrics.ChangedArea,all,low0,low1,n,changed.Count+fixedFaces.Count,all+outside,low0+outsideLow,low1+outsideLow);
        Console.WriteLine("{0}   {1} review stops   {2:0.00}% moved   {3:0.00}% -> {4:0.00}% at or below 10 degrees across interior g00",
            world.Area.Id,n,100*metrics.ChangedArea/all,100*low0/all,100*low1/all);
    }
    [STAThread] static int Main(string[] args) {
        Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
        try {
            var s=Source.Default(Profile.All.Single(p=>p.Region=="JPN"));
            Bin.Check(s.Verified,"Expected the pinned JPN update");
            string root=args[1];
            Output.Guard(s,root);
            Bin.Check(!Directory.Exists(root),"Choose a new atlas directory");
            Directory.CreateDirectory(root);
            using(var stops=new StreamWriter(Path.Combine(root,"stops.csv"),false,Encoding.ASCII))
            using(var totals=new StreamWriter(Path.Combine(root,"areas.csv"),false,Encoding.ASCII)) {
                stops.WriteLine("Area,N,Face,Vertex,X,Z,OriginalCenterY,EditedCenterY,OriginalSlopeDegrees,EditedSlopeDegrees");
                totals.WriteLine("Area,ChangedFaces,TotalFaces,CheckedXZ,ChangedXZ,InteriorXZ,OriginalInteriorUpTo10XZ,EditedInteriorUpTo10XZ,Stops,InteriorFaces,AllUpwardXZ,OriginalAllUpTo10XZ,EditedAllUpTo10XZ");
                foreach(var spec in AreaRules.Combat) {
                    var p=Project.Read(Path.Combine(args[0],spec.Id+".terrain"));
                    var w=p.Open(s);
                    Bin.Check(w.Area.Id==spec.Id && CheckResult.Run(w).Ok && p.EditSha==Project.From(w).EditSha,"Unverified floor");
                    new SteppeAtlas(w).Export(root,stops,totals);
                }
            }
            return 0;
        } catch(Exception error) {Console.Error.WriteLine(error);return 1;}
    }
}
}
