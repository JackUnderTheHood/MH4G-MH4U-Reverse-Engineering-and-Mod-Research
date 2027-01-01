using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// The two routes are authored in different coordinate systems. A threshold
// belongs to its owning room even when its peer is also in this plan.
sealed partial class SeawayRoom {
    internal static readonly string[] LayerNames={"g00","w00","g00-shell","w00-shell","cam"};
    static readonly string[,] Banks={
        {"506bc24a774835d5ea4faaa79e9b6e1cc396a04b76901acd20023ffdd877c924",
         "7539ea32fb5bdfbfc042efbe77cc15b679c62c6fc44fc2d62969c381276a9267",
         "d6f2e3a2f64c43d852bdd42fa85986ac5fd54a0da7b16d5d5fe4850a32b1211f"},
        {"51e8cd27b51bbfaf11477a0536120ff22dd6d6e2861dbfca28a7c6ae8fc676f9",
         "d62b6bf6f3d5924e06cbe18ea6dde73c7dba7e4a8cde5b22ddc3fc46fca74367",
         "eaf9915935f49ddcc8d090253d35c824a8dada2b519f41b7099a13d0554eba12"}};
    readonly bool openInterior;
    public readonly Scene World;
    public readonly int Number,Anchor;
    public readonly float Datum;
    public readonly Landing[] Gates;
    public readonly int[] SupportFaces;
    public readonly Mesh Floor;
    public Collision Ground {get{return World.Ground;}}
    public Model Model {get{return World.Surface;}}
    public readonly List<int[]> Pairs=new List<int[]>();
    public readonly Dictionary<int,int> DropRims=new Dictionary<int,int>();
    public readonly Dictionary<int,float> Drops=new Dictionary<int,float>();
    readonly Dictionary<Mesh,V[]> solution=new Dictionary<Mesh,V[]>();
    public int Percent {get;private set;}
    public static int Attribute(Collision c,int i){
        int slot=Bin.H(c.Bytes,c.FaceAt+32*i+18),count=Bin.H(c.Bytes,18);
        Bin.Check(slot<count,"Unknown collision attribute");
        return c.Bytes[c.Grid-40-32*(count-slot)];
    }
    public SeawayRoom(Source input,int area):this(input,area,false,0) {}
    internal SeawayRoom(Source input,int area,bool open,int offset) {
        Bin.Check(area==3 || area==9,"Choose Frozen Seaway 03 or 09");
        Number=area;Anchor=area==3?6:3;
        string id="m04a0"+area;
        var room=input.Areas.SingleOrDefault(r=>r.Id==id);
        Bin.Check(room!=null && room.Shared!=null && room.Shared.Key==input.StagePrefix+"m04.arc" &&
            room.Visual!=null && room.Visual.Key==input.StagePrefix+id+".arc","Missing original Frozen Seaway archives for "+id);
        World=new Scene(input,room);
        int row=input.Game.Region=="JPN"?0:1;
        Bin.Check(World.Shared.Sha==Banks[row,0] && World.Visual.Sha==Banks[row,area==3?1:2] &&
            World.Layers.Count==5 && World.Surface!=null,"Unrecognized Frozen Seaway archives. Select an original source for "+input.Game.Label+".");
        foreach(string key in LayerNames){
            var layer=World.Layers[key];
            Bin.Check(layer.Member.Leaf==id+"d-a-"+key && layer.Parts==1 && Bin.I(layer.Bytes,140)==0,
                "Unexpected collision member in "+id);
            World.Layers[key]=Collision.InspectField(layer.Bytes,layer.Member);
        }
        World.Ground=World.Layers["g00"];World.Shell=World.Layers["g00-shell"];
        Gates=Landing.Read(World);
        SupportFaces=Enumerable.Range(0,Ground.Faces.Length).Where(i=>{
            int attr=Attribute(Ground,i);
            return (attr==0 || attr==4) && Ground.Original[Ground.Faces[i].A].Y!=VoidY;
        }).ToArray();
        Bin.Check(SupportFaces.Length==(area==3?494:936),"Unexpected floor topology");
        Floor=new Mesh{Original=Ground.Original,Points=Ground.Points,Faces=SupportFaces.Select(i=>Ground.Faces[i]).ToArray()};
        var arrival=Gates.Single(g=>g.Arrival && g.Peer==Anchor);
        Datum=Bed(arrival.Position,false);
        Bin.Check(Math.Abs(Datum-(Number==3?1060.361:2453.381))<.005,"Entry surface mismatch");
        Bin.Check(offset>=-100 && offset<=100 && (open || offset==0),"Unsupported Seaway datum");
        openInterior=open;
        if(open)Datum+=(Number==9?200:0)+offset;
        SolveBed();
        if(open)ClearInterior();
        PrepareRoutes();
        SolveLayers();
        SolveModel();
        foreach(Mesh m in World.Layers.Values.Cast<Mesh>().Concat(new[]{Model}))solution.Add(m,(V[])m.Points.Clone());
        Percent=100;
        SetGrade(100);
    }

    static float Blend(float a,float b,int percent) {
        return percent==100?b:percent==0?a:a+(b-a)*(percent*.01f);
    }
    internal static float Fade(float x){
        x=Math.Max(0,Math.Min(1,x));return x*x*(3-2*x);
    }
    float VoidY {get{return Number==3?-4500:-2000;}}
    public float Bed(V p,bool edited) {
        V w;int i=Floor.Support(p,25000,out w);
        Bin.Check(i>=0,"No visible ground at "+p);
        return Floor.Faces[i].Y(edited?Floor.Points:Floor.Original,w);
    }
    public void SetGrade(int percent){
        Bin.Check(percent>=0 && percent<=100,"Grade correction is outside 0 to 100");
        Percent=percent;
        foreach(var item in solution){
            var m=item.Key;
            for(int i=0;i<m.Points.Length;i++)m.Points[i].Y=Blend(m.Original[i].Y,item.Value[i].Y,percent);
        }
        if(percent>0)ConnectStrip();
        Model.Lighting.Invalidate();
        UpdatePlacements();
    }
}
}
