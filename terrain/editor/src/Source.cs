using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Collections.Generic;

namespace Terrain {
sealed class Profile {
    public string Region,Title,Version,Code,UpdateFile,Main,Area;
    public string Update { get { return "0004000E"+Title.Substring(8); } }
    public string Label { get { return (Region=="JPN"?"MH4G ":"MH4U ")+Region; } }
    const string WestMain="3f16f8ab8fa1ee15eaa08d6d109491efe425c06883b5c1dd94a38c5297b491a7";
    const string WestArea="fa85bcfecf1c60c18b22195a2f69e7d87e2607cef74ad78f64ce9fd788abce62";
    public static readonly Profile[] All={
        new Profile{Region="JPN",Title="000400000011D700",Version="1.2",UpdateFile="00000004",
          Code="eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5",
          Main="41ef3a66095f7b93371a9a48b6e3f626b9a3d8cde2a5c35a7c5e1b05ef299a91",Area="0222605a9dd9184a312f9834429539e48e0814618d0b488a52a355274cdeb07c"},
        new Profile{Region="USA",Title="0004000000126300",Version="1.1",UpdateFile="00000002",
          Code="a6d5278c851b6a6695d28626ecb1b031cbaf59e7f92d0656ba0b5b509ecdfe3f",Main=WestMain,Area=WestArea},
        new Profile{Region="EUR",Title="0004000000126100",Version="1.1",UpdateFile="00000000",
          Code="4ffd2ebb8c7d212a8a33cd222ccc85e8e337db9ee1ea1467189899e485017722",Main=WestMain,Area=WestArea}
    };
}
sealed class Resource {
    public string File,Key,Layer;
    public long Offset,Size;
    public byte[] Read() { return Bin.Read(File,Offset,Size); }
}
sealed class Area {
    public string Id,Prefix;
    public Resource Shared,Visual;
    public string Map { get { return Id.Substring(0,3); } }
    public bool Village { get { return Id[0]=='v'; } }
    public bool QR { get { return Shared!=null && Shared.Key.EndsWith("qr.arc"); } }
    public override string ToString() { return Id+(QR?"   ·   QR":""); }
}
sealed class Source {
    public static readonly string Titles=Environment.GetEnvironmentVariable("MH4T_TITLE_ROOT");
    public static readonly string Dump=Environment.GetEnvironmentVariable("MH4T_ROMFS_ROOT");
    public static string OverlayRoot(Profile p) {
        string mods=Environment.GetEnvironmentVariable("MH4T_AZAHAR_MODS");
        return String.IsNullOrWhiteSpace(mods)?null:Path.Combine(mods,p.Title,"romfs");
    }
    public Profile Game;
    public Resource EnemyData;
    public readonly Resource[] QuestData=new Resource[2];
    public string StagePrefix {get{return Game.Region=="JPN"?"data/":"loc/data/";}}
    void RegisterExtra(Resource r) {
        if(r.Key=="data/em_data.arc")EnemyData=r;
        for(int i=0;i<2;i++)if(r.Key==StagePrefix+"quest0"+i+".arc")QuestData[i]=r;
    }
    public string Root,UpdateHash="",Evidence="Unconfirmed update";
    public string UpdateRoot,CodeFile,UpdateFolder;
    internal FlightTable Flights {get;private set;}
    void IdentifyCode(byte[] image,string evidence) {
        UpdateHash=Bin.Hash(image);
        Evidence=evidence;
        Flights=Verified?new FlightTable(Game,image,UpdateHash):null;
    }
    public bool Verified { get { return UpdateHash==Game.Code; } }
    public string Label { get { return Game.Label+(Verified?"  v"+Game.Version:"  ·  update ?"); } }
    public Dictionary<string,Resource> Files=new Dictionary<string,Resource>(StringComparer.OrdinalIgnoreCase);
    public List<Area> Areas=new List<Area>();
    static readonly Regex Stage=new Regex(@"^(?:[mv]\d{2})(?:a\d{2}(?:qr)?)?\.arc$",RegexOptions.IgnoreCase);
    public static string App(string root,Profile game,bool update) {
        return Path.Combine(root,update?"0004000e":"00040000",game.Title.Substring(8),"content",(update?game.UpdateFile:"00000000")+".app");
    }
    // A selected title directory can contain multiple games. Match explicit IDs first.
    public static Profile Identify(string root,Profile preference) {
        string path=Path.GetFullPath(root).TrimEnd('\\');
        foreach(var p in Profile.All) if(path.IndexOf(p.Title,StringComparison.OrdinalIgnoreCase)>=0 ||
            path.EndsWith("\\"+p.Title.Substring(8),StringComparison.OrdinalIgnoreCase))return p;
        var choices=Profile.All.Where(p=>Directory.Exists(Path.Combine(root,p.Title)) || File.Exists(App(root,p,false))).ToArray();
        if(choices.Length>0)return choices.Contains(preference)?preference:choices[0];
        string f=Path.Combine(path,"m01.arc");
        if(!File.Exists(f)) f=Path.Combine(path,"data","m01.arc");
        if(File.Exists(f) && Bin.Hash(Bin.Read(f,0,new FileInfo(f).Length))==Profile.All[0].Main)return Profile.All[0];
        return preference;
    }
    public static Source Default(Profile game) {
        string root=Environment.GetEnvironmentVariable("MH4T_"+game.Region+"_SOURCE");
        if(String.IsNullOrWhiteSpace(root)) {
            if(Directory.Exists(Dump) && Directory.Exists(Path.Combine(Dump,game.Title)))root=Dump;
            else if(Directory.Exists(Titles))root=Titles;
        }
        Bin.Check(!String.IsNullOrWhiteSpace(root) && Directory.Exists(root),"Select the "+game.Region+" RomFS folder or set MH4T_"+game.Region+"_SOURCE.");
        var s=Open(root,game,Titles);
        string code=Environment.GetEnvironmentVariable("MH4T_"+game.Region+"_CODE");
        if(!String.IsNullOrWhiteSpace(code))s.SelectCode(code);
        return s;
    }
    public static Source Open(string root,Profile game,string titleRoot) {
        var s=new Source{Game=game,Root=Path.GetFullPath(root).TrimEnd('\\')};
        var dir=new DirectoryInfo(s.Root);
        if(dir.Name.Equals(game.Title.Substring(8),StringComparison.OrdinalIgnoreCase) && dir.Parent!=null &&
           dir.Parent.Name=="00040000")s.Root=dir.Parent.Parent.FullName;
        if(File.Exists(App(s.Root,game,false))) {
            s.Mount(App(s.Root,game,false),false,true);
            titleRoot=s.Root;
        } else {
            string baseDir=s.Root;
            if(Directory.Exists(Path.Combine(baseDir,game.Title))) baseDir=Path.Combine(baseDir,game.Title);
            if(Path.GetFileName(baseDir).Equals("data",StringComparison.OrdinalIgnoreCase))baseDir=Path.GetDirectoryName(baseDir);
            if(Path.GetFileName(baseDir).Equals("loc",StringComparison.OrdinalIgnoreCase))baseDir=Path.GetDirectoryName(baseDir);
            s.Root=baseDir;
            s.Folder(baseDir,"Base");
            string upd=Path.Combine(Path.GetDirectoryName(baseDir)??baseDir,game.Update);
            if(Directory.Exists(upd)){s.UpdateFolder=upd;s.Folder(upd,"Update");}
            string code=Path.Combine(upd,"exefs",".code");
            if(File.Exists(code)) {
                s.IdentifyCode(Bin.Read(code,0,new FileInfo(code).Length),"Sibling update ExeFS");
            }
            if(titleRoot==null && !String.IsNullOrWhiteSpace(Dump) && string.Equals(baseDir,Path.Combine(Dump,game.Title),StringComparison.OrdinalIgnoreCase))
                titleRoot=Titles;
        }
        s.UpdateRoot=titleRoot;
        if(titleRoot!=null && File.Exists(App(titleRoot,game,true)))
            s.Mount(App(titleRoot,game,true),true,true);
        s.Index();
        Bin.Check(s.Areas.Count>0,"No stage archives found. Select a title root, an extracted RomFS or its data folder.");
        return s;
    }
    public void SelectCode(string file) {
        byte[] code=Bin.Read(file,0,new FileInfo(file).Length);
        Bin.Check(Bin.Hash(code)==Game.Code,"The selected decompressed update image does not match "+Game.Label);
        IdentifyCode(code,"User-selected update image");CodeFile=Path.GetFullPath(file);
    }
    public Source Reload() {
        var fresh=Open(Root,Game,UpdateRoot);
        if(CodeFile!=null)fresh.SelectCode(CodeFile);
        return fresh;
    }
    void Folder(string root,string layer) {
        foreach(string folder in new[]{"data","loc/data","snake/data","snake/loc/data","eng/data","fre/data","ger/data","ita/data","spa/data"}) {
            string path=Path.Combine(root,folder);
            if(!Directory.Exists(path))continue;
            foreach(string file in Directory.EnumerateFiles(path,"*.arc")) {
                string leaf=Path.GetFileName(file).ToLowerInvariant();
                if(leaf=="em_data.arc" || leaf=="quest00.arc" || leaf=="quest01.arc")
                    RegisterExtra(new Resource{Key=folder+"/"+leaf,Layer=layer,File=file,Size=new FileInfo(file).Length});
                if(!Regex.IsMatch(leaf,@"^[mv]\d\d"))continue;
                string key=folder+"/"+leaf;
                Files[key]=new Resource{Key=key,Layer=layer,File=file,Size=new FileInfo(file).Length};
            }
        }
    }
    static byte[] Expand(byte[] packed) {
        int n=packed.Length,extra=Bin.I(packed,n-4),tag=Bin.I(packed,n-8);
        int a=n-(tag>>24),stop=n-(tag&0xffffff);
        Bin.Check(extra>0 && extra<33554432 && a<=n-8 && stop>=0 && stop<a,"Unexpected BLZ footer");
        byte[] bytes=new byte[n+extra];packed.CopyTo(bytes,0);int b=bytes.Length;
        while(a>stop) {
            int flags=bytes[--a];
            for(int bit=128;bit>0 && a>stop;bit>>=1) {
                if((flags&bit)==0)bytes[--b]=bytes[--a];
                else {
                    int pair=Bin.H(bytes,a-=2),distance=(pair&4095)+3;
                    for(int j=(pair>>12)+3;j>0;j--) { b--; bytes[b]=bytes[b+distance]; }
                }
            }
        }
        Bin.Check(b==stop,"BLZ length mismatch");return bytes;
    }
    void Mount(string file,bool update,bool assets) {
        byte[] h=Bin.Read(file,0,512);
        string id=update?Game.Update:Game.Title;
        Bin.Check(Bin.Name(h,256,4)=="NCCH" && (h[399]&4)!=0 && BitConverter.ToUInt64(h,280)==Convert.ToUInt64(id,16),
            "Unrecognized or encrypted NCCH for "+id);
        if(update) {
            long exe=512L*Bin.U(h,416);
            byte[] x=Bin.Read(file,exe,512);
            Bin.Check(Bin.Name(x,0,8)==".code","Missing update code entry");
            byte[] z=Bin.Read(file,exe+512+Bin.U(x,8),Bin.U(x,12));
            IdentifyCode(Expand(z),"NCCH "+id+" / BLZ SHA-256");
        }
        if(!assets)return;
        long start=Bin.U(h,432)*512L,end=start+Bin.U(h,436)*512L;
        Bin.Check(end<=new FileInfo(file).Length && Bin.Name(Bin.Read(file,start,4),0,4)=="IVFC","RomFS bounds");
        start+=4096;
        byte[] head=Bin.Read(file,start,40);
        int d=Bin.I(head,12),ds=Bin.I(head,16),a=Bin.I(head,28),n=Bin.I(head,32),b=Bin.I(head,36);
        Bin.Check(Bin.I(head,0)==40 && d>=40 && ds>0 && (long)d+ds<=a && n>0 && (long)a+n<=b && b<=0x400000 && start+b<=end,"RomFS directory bounds");
        byte[] dirs=Bin.Read(file,start+d,ds),files=Bin.Read(file,start+a,n);
        var seen=new HashSet<string>();
        for(int i=0;i<n;) {
            int parent=Bin.I(files,i),width=Bin.I(files,i+28);
            long offset=BitConverter.ToInt64(files,i+8),length=BitConverter.ToInt64(files,i+16);
            Bin.Check(width>=0 && width<=n-i-32 && width%2==0 && offset>=0 && length>=0 && offset<=end-start-b-length,"RomFS entry bounds");
            string name=Encoding.Unicode.GetString(files,i+32,width).ToLowerInvariant();
            i+=32+((width+3)&~3);
            bool auxiliary=name=="em_data.arc" || name=="quest00.arc" || name=="quest01.arc";
            if(!auxiliary && !Regex.IsMatch(name,@"^[mv]\d\d.*\.arc$"))continue;
            for(int depth=0;parent!=0;depth++) {
                Bin.Check(depth<64 && parent>=0 && parent<=ds-24,"RomFS parent");
                int w=Bin.I(dirs,parent+20);
                Bin.Check(w>=0 && w<=ds-parent-24,"RomFS folder name");
                name=Encoding.Unicode.GetString(dirs,parent+24,w)+"/"+name;
                parent=Bin.I(dirs,parent);
            }
            Bin.Check(seen.Add(name),"Duplicate RomFS path");
            var record=new Resource{File=file,Layer=update?"Update":"Base",Key=name,Offset=start+b+offset,Size=length};
            if(auxiliary)RegisterExtra(record);else Files[name]=record;
        }
    }
    Resource Resolve(string leaf) {
        Resource r;
        foreach(string layer in new[]{"Update","Base"})
            foreach(string p in new[]{"loc/data/","data/"})
                if(Files.TryGetValue(p+leaf,out r) && r.Layer==layer)return r;
        return null;
    }
    void Index() {
        var names=Files.Keys.Where(k=>k.StartsWith("data/")||k.StartsWith("loc/data/"))
            .Select(Path.GetFileName).Where(k=>Stage.IsMatch(k)).Distinct().OrderBy(k=>k).ToList();
        var ids=new HashSet<string>(names.Where(k=>k.Length>=10).Select(k=>k.Substring(0,6)));
        foreach(string main in names.Where(k=>k.Length==7 && k[0]=='m')) {
            var a=new Arc(Resolve(main).Read());
            foreach(var e in a.Entries.Where(e=>e.Type==Entry.SBC && Regex.IsMatch(e.Leaf,@"^m\d\da\d\dd-a-g00$")))
                ids.Add(main.Substring(0,3)+e.Leaf.Substring(3,3));
        }
        foreach(string id in ids.OrderBy(s=>s)) {
            var visual=Resolve(id+".arc");
            var main=id[0]=='v'?visual:(Resolve(id+"qr.arc")??Resolve(id.Substring(0,3)+".arc"));
            Areas.Add(new Area{Id=id,Prefix=id+(id[0]=='v'?"":"d"),Shared=main,Visual=visual});
        }
    }
}
}
