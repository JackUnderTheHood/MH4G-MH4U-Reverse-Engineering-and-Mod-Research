using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

namespace Terrain {
sealed class SeawayPlan {
    public const string Schema="MH4T/seaway/1";
    public string Format=Schema;
    public int[] Grade={100,100};
    public int[][] Light={LightOptions.Default.Pack(),LightOptions.Default.Pack()};
    public bool KeepSteppe=false;
    public string Checksum;
    public static readonly int[] Numbers={3,9};
    static int Index(int n) {
        Bin.Check(n==3 || n==9,"Unsupported Seaway room");
        return n==3?0:1;
    }
    public int Amount(int n){return Grade[Index(n)];}
    public LightOptions Lighting(int n){return LightOptions.Read(Light[Index(n)]);}
    public void Configure(int n,int percent,LightOptions settings){
        Bin.Check(percent>=0 && percent<=100,"Seaway grade must be between 0 and 100");
        int at=Index(n);Grade[at]=percent;Light[at]=settings.Pack();
    }
    public SeawayPlan Copy(){
        Validate();
        return new SeawayPlan{Grade=(int[])Grade.Clone(),Light=Light.Select(a=>(int[])a.Clone()).ToArray(),KeepSteppe=KeepSteppe};
    }
    public void Apply(SeawayRoom room) {
        Validate();
        room.SetGrade(Amount(room.Number));
        room.Model.Lighting.Options=Lighting(room.Number);
    }
    public void Validate(){
        Bin.Check(Format==Schema && Grade!=null && Grade.Length==2 && Light!=null && Light.Length==2 &&
            Grade.All(a=>a>=0 && a<=100),"Unrecognized Frozen Seaway plan");
        foreach(int n in Numbers)Lighting(n);
    }
    public string Digest(){
        Validate();
        return Bin.Hash(Encoding.UTF8.GetBytes(Schema+"\n"+Bin.Json(Grade)+"\n"+Bin.Json(Light)+"\n"+(KeepSteppe?"081":"stock")));
    }
    public static SeawayPlan Read(string path){
        Bin.Check(new FileInfo(path).Length<8192,"Oversized Seaway plan");
        var serializer=new JavaScriptSerializer{MaxJsonLength=8192,RecursionLimit=10};
        string json=File.ReadAllText(path);
        var keys=serializer.Deserialize<System.Collections.Generic.Dictionary<string,object>>(json);
        Bin.Check(keys!=null && keys.Count==5 && new[]{"Format","Grade","Light","KeepSteppe","Checksum"}.All(keys.ContainsKey),
            "Incomplete Seaway plan");
        var p=serializer.Deserialize<SeawayPlan>(json);
        Bin.Check(p!=null && p.Checksum==p.Digest(),"Seaway plan checksum mismatch");
        return p;
    }
    public void Save(Source source,string path) {
        Validate();Output.Guard(source,path);
        Bin.Check(Path.GetExtension(path).ToLowerInvariant()==".mhice","Choose an .mhice file");
        string temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        Checksum=Digest();
        try {
            File.WriteAllText(temp,Bin.Json(this));
            Bin.Check(Read(temp).Digest()==Checksum,"Plan read-back failed");
            if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
        } finally {
            if(File.Exists(temp))File.Delete(temp);
        }
    }
}
}
