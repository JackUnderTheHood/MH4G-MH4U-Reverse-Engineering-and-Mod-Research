using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal readonly Source Input;
    internal readonly int Stage,Number,Code;
    internal readonly string Name;
    internal readonly Scene World;
    internal readonly SeawayRoom Ice;
    internal readonly Landing[] Gates;
    internal readonly LowStep Jump;
    internal readonly Dictionary<string,Collision> Physical=new Dictionary<string,Collision>();
    internal Collision Ground {get{return World.Ground;}}
    internal Model Model {get{return World.Surface;}}
    internal byte[] Visual;
    internal AreaFit(Source source,int code,int trim=0,bool jump=true) {
        Input=source;Code=code;Stage=code/100;Number=code%100;Name=AreaCatalog.Name(Stage,Number);
        Bin.Check(AreaCatalog.Codes.Contains(code) && trim>=-100 && trim<=100 && (code!=1502 || trim==0),"Unsupported room settings");
        if(Stage==4){
            Ice=new SeawayRoom(source,Number,true,trim);
            World=Ice.World;
            AreaCatalog.Check(World,Stage,Number);
            Reference=Ice.Gates.Single(x=>x.Arrival && x.Peer==Ice.Anchor).Position;
            Reference.Y=Ice.Bed(Reference,false);
            Gates=Ice.Gates;Datum=Ice.Datum;
            Floor=new AreaSurface(Ground,i=>Ice.SupportFaces.Contains(i));
            RetiredWalls=Number==3?112:192;
            steps.AddRange(Ice.Pairs);
            if(jump && Number==9)Jump=LowStep.Local(new V(1050,Datum,1840),new V(1,0,.04f));
        }else{
            var area=source.Areas.SingleOrDefault(a=>a.Id==Name);
            Bin.Check(area!=null && area.Shared!=null && area.Visual!=null,"Missing room "+Name);
            World=new Scene(source,area);
            AreaCatalog.Check(World,Stage,Number);
            foreach(string key in SeawayRoom.LayerNames){
                var c=World.Layers[key];
                World.Layers[key]=Collision.InspectField(c.Bytes,c.Member);
            }
            World.Ground=World.Layers["g00"];World.Shell=World.Layers["g00-shell"];
            Gates=Landing.Read(World);
            if(Code==1506){
                Bin.Check(trim==0,"The Volcanic 06 pass is lighting only");
                Floor=new AreaSurface(Ground,i=>Zone(Ground,i)==1 && (Ground.Kind(i)==0 || Ground.Kind(i)==4));
                Reference=new V(660,73,-472);
                Datum=Reference.Y=Floor.At(Reference).Y;
                return;
            }
            if(Stage==5){SetMount(trim);return;}
            if(Dunes){SetDesert(trim);return;}
            SetFloor(trim);
            if(Number==2)FillInlet();else FitLayers();
            if(Number==3)FitPosts();
            // Keep the front helper strip away from the shared Aptonoth
            // points in 01 and from the Nerscylla and Genprey points in 06.
            // The 105 degree axis also clears the rocks east of the corridor.
            if(jump && Number==1)Jump=LowStep.Local(new V(1980,Datum,560),new V(-.25881904f,0,.9659258f));
            if(jump && Number==6)Jump=LowStep.Local(new V(-260,Datum,-750),new V(0,0,1));
        }
    }
    internal static bool StepWall(int kind){return kind==4 || kind==6 || kind==247;}
    internal static bool CanRemoveWall(string name,int kind){
        if(kind==253)return name=="m17a02d-a-w00" || name=="m18a02d-a-w00";
        return (name.StartsWith("m05a03d-a-w00") && (kind==81 || kind==115 || kind==126 || kind==127 || kind==241)) ||
            (name=="m05a03d-a-g00" && kind==126) || StepWall(kind) || ((name.StartsWith("m17a04d-a-") || name.StartsWith("m18a04d-a-")) && NorthWallKind(kind)) ||
            (name.StartsWith("m15a02d-a-") && kind==85);
    }
}
}
