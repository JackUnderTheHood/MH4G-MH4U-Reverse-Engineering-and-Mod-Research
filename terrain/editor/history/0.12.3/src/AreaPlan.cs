using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

namespace Terrain {
// A portable recipe contains no archive paths, filenames or arbitrary writes.
// Every room must resolve to one of the pinned retail pairs in AreaCatalog.
sealed class AreaChoice {
    public int Code,Trim,Lift,Detail;
    public bool Include,Step,Still;
    public int[] Light;
    internal static bool CanStep(int id){return id==201 || id==206 || id==409 || id==1501;}
    internal static int MinTrim(int id){return !CanTrim(id)?0:id==209?-50:-100;}
    internal static int MaxTrim(int id){return CanTrim(id)?100:0;}
    internal static bool CanTrim(int id){return id!=1502 && id!=1506 && id!=1807 && id%100!=10;}
    internal static AreaChoice Default(int id){
        return new AreaChoice{Code=id,Trim=0,Detail=65,Include=true,Step=CanStep(id),Still=AreaFit.HasFlow(id),
            Lift=id==1508?12:0,Light=LightOptions.Default.Pack()};
    }
    internal void Validate(){
        Bin.Check(AreaCatalog.Codes.Contains(Code) && Trim>=MinTrim(Code) && Trim<=MaxTrim(Code) && Trim%25==0
            && Detail>=0 && Detail<=100 && Lift>=0 && Lift<=(Code==1508?24:0) && (!Step || CanStep(Code)) && (!Still || AreaFit.HasFlow(Code)),
            "Unrecognized room settings");
        LightOptions.Read(Light);
    }
    // .NET Framework may enumerate public fields in the order first
    // observed by reflection. Reading a v1 file can place Detail last.
    // Use an explicit order for the checksum, preview key and saved text.
    internal object Fields(){
        return new{Code,Trim,Lift,Detail,Include,Step,Still,Light};
    }
    internal AreaChoice Copy(){
        Validate();var copy=(AreaChoice)MemberwiseClone();
        copy.Light=(int[])Light.Clone();return copy;
    }
    internal AreaFit Fit(Source src,bool compare=false){
        Validate();
        var a=new AreaFit(src,Code,Trim,Step);
        a.BakeCollision();a.BuildSupports();a.Gather();a.PrepareRoutes();
        a.ShapeModel();a.BakeVisual(LightOptions.Read(Light),Lift,Detail,compare);
        return a;
    }
}
sealed class AreaPlan {
    const string Schema="MH4T/areas/3";
    // Saved settings stay compatible. Mount 03 exports paired vine tags.
    // The optional flight export has its own schema and release revision.
    internal const string Version="0.12.3";
    public string Format=Schema;
    public AreaChoice[] Rooms=AreaCatalog.Codes.Select(AreaChoice.Default).ToArray();
    public bool KeepSteppe,KeepIce;
    public string Checksum;
    internal bool Migrated;
    internal AreaChoice Choice(int id){return Rooms.Single(c=>c.Code==id);}
    internal int[] Selected(){return Rooms.Where(c=>c.Include).Select(c=>c.Code).ToArray();}
    internal void Select(params int[] stages){
        Bin.Check(stages.All(AreaCatalog.Stages.Contains),"Unknown stage set");
        foreach(var c in Rooms)c.Include=stages.Contains(c.Code/100);
        if(stages.Contains(4))KeepIce=false;
    }
    internal AreaPlan Copy(){
        Validate();
        return new AreaPlan{Migrated=Migrated,Rooms=Rooms.Select(c=>c.Copy()).ToArray(),KeepSteppe=KeepSteppe,KeepIce=KeepIce};
    }
    internal void Validate(){
        Bin.Check(Format==Schema && Rooms!=null && Rooms.All(c=>c!=null) &&
            Rooms.Select(c=>c.Code).SequenceEqual(AreaCatalog.Codes),"Incomplete room set");
        foreach(var room in Rooms)room.Validate();
        Bin.Check(!KeepIce || !Rooms.Any(c=>c.Include && c.Code/100==4),"Cannot carry Seaway 0.9.0 and rebuild that stage together");
    }
    internal string SetName(){
        var ids=Selected();
        if(ids.SequenceEqual(AreaCatalog.Codes))return "Combined";
        if(ids.SequenceEqual(AreaCatalog.Codes.Where(c=>c/100==17 || c/100==18)))return "Dunes";
        if(ids.SequenceEqual(AreaCatalog.Codes.Where(c=>c/100==2 || c/100==15)))return "Hollows";
        if(ids.SequenceEqual(AreaCatalog.Codes.Where(c=>c/100==4)))return "Seaway";
        if(ids.SequenceEqual(AreaCatalog.Codes.Where(c=>c/100==5)))return "Mount";
        return "Custom";
    }
    internal string BaseName(){return (KeepSteppe?"Steppe081":"Stock")+(KeepIce?"-Ice090":"");}
    object[] Rows(){return Rooms.Select(r=>r.Fields()).ToArray();}
    string Document(){return Bin.Json(new{Format,Rooms=Rows(),KeepSteppe,KeepIce,Checksum});}
    internal string Digest(){
        Validate();
        return Bin.Hash(Encoding.UTF8.GetBytes(Schema+"\n"+Bin.Json(Rows())+"\n"+BaseName()));
    }
    internal static AreaPlan Read(string path){
        Bin.Check(new FileInfo(path).Length<=32768,"Oversized terrain set");
        var serializer=new JavaScriptSerializer{MaxJsonLength=32768,RecursionLimit=10};
        string json=File.ReadAllText(path).Trim();
        var p=serializer.Deserialize<AreaPlan>(json);
        if(p!=null && p.Format=="MH4T/areas/2"){
            // A pre-Mount plan never opts the user into new stages.
            Bin.Check(p.Rooms!=null && p.Rooms.All(r=>r!=null) &&
                p.Rooms.Select(r=>r.Code).SequenceEqual(AreaCatalog.Codes.Where(k=>k/100!=5)),"Incomplete 0.10.x room set");
            string digest=Bin.Hash(Encoding.UTF8.GetBytes(p.Format+"\n"+Bin.Json(p.Rows())+"\n"+p.BaseName()));
            Bin.Check(digest==p.Checksum && p.Document()==json,"Invalid 0.10.x terrain set");
            var next=new AreaPlan{KeepSteppe=p.KeepSteppe,KeepIce=p.KeepIce,Migrated=true};
            for(int i=0;i<next.Rooms.Length;i++){
                int k=next.Rooms[i].Code;
                if(k/100==5)next.Rooms[i].Include=false;
                else next.Rooms[i]=p.Choice(k).Copy();
            }
            next.Validate();return next;
        }
        if(p!=null && p.Format=="MH4T/areas/1"){
            // The earlier recipe has a smaller room list and no Detail.
            // Validate its own canonical representation before conversion.
            Bin.Check(p.Rooms!=null && p.Rooms.All(r=>r!=null) &&
                p.Rooms.Select(r=>r.Code).SequenceEqual(AreaCatalog.Codes.Where(k=>k!=1506 && k/100!=5)),"Incomplete 0.10.0 room set");
            var old=p.Rooms.Select(c=>new{c.Code,c.Trim,c.Lift,c.Include,c.Step,c.Still,c.Light}).ToArray();
            string digest=Bin.Hash(Encoding.UTF8.GetBytes(p.Format+"\n"+Bin.Json(old)+"\n"+p.BaseName()));
            Bin.Check(digest==p.Checksum && Bin.Json(new{p.Format,Rooms=old,p.KeepSteppe,p.KeepIce,p.Checksum})==json,
                "Invalid 0.10.0 terrain set");
            var next=new AreaPlan{KeepSteppe=p.KeepSteppe,KeepIce=p.KeepIce,Migrated=true};
            for(int i=0;i<next.Rooms.Length;i++){
                int k=next.Rooms[i].Code;
                if(k==1506 || k/100==5){next.Rooms[i].Include=false;continue;}
                next.Rooms[i]=p.Choice(k).Copy();next.Rooms[i].Detail=65;
            }
            next.Validate();return next;
        }
        Bin.Check(p!=null && p.Checksum==p.Digest() && p.Document()==json,"Incomplete or modified terrain set");
        return p;
    }
    internal void Save(Source s,string path){
        Validate();Output.Guard(s,path);
        Bin.Check(String.Equals(Path.GetExtension(path),".mhset",StringComparison.OrdinalIgnoreCase),"Choose an .mhset file");
        string temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        Checksum=Digest();
        try{
            File.WriteAllText(temp,Document());
            Bin.Check(Read(temp).Digest()==Checksum,"Plan read-back failed");
            if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
        }finally{if(File.Exists(temp))File.Delete(temp);}
    }
}
}
