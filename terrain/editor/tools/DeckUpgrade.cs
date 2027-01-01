using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;

namespace Terrain {
// Export an earlier plan with the current desktop assembly, then explicitly
// upgrade a copy and compare both sets of raw game files with the releases.
static class DeckUpgrade {
    const string Pack="Fields-04-06-07-08-09-Terraces-Actors-Seltas-Azahar-all";
    static string Published(string version,string suffix=""){
        return Path.GetFullPath(Path.Combine("exports","Steppe-Fields-v"+version,Pack.Replace("-Azahar",suffix+"-Azahar")));
    }
    static void Compare(string actual,string expected){
        int count=0;
        foreach(string name in Directory.GetFiles(expected,"*.zip")){
            string tag=Path.GetFileName(name);
            using(var a=ZipFile.OpenRead(name))
            using(var b=ZipFile.OpenRead(Path.Combine(actual,tag))){
                Bin.Check(a.Entries.Count==9 && b.Entries.Count==9,"Unexpected archive count");
                foreach(var item in a.Entries){
                    var other=b.Entries.Single(f=>f.FullName==item.FullName);
                    using(var one=item.Open())
                    using(var two=other.Open())
                    using(var h=System.Security.Cryptography.SHA256.Create())
                        Bin.Check(h.ComputeHash(one).SequenceEqual(h.ComputeHash(two)),tag+" "+item.FullName);
                    count++;
                }
            }
        }
        Bin.Check(count==27,"ZIP coverage");
        foreach(string relative in new[]{"Steppe.mhfield"}.Concat(Directory.GetDirectories(expected)
                    .Select(p=>Path.Combine(Path.GetFileName(p),"placements.json")))){
            Bin.Check(File.ReadAllBytes(Path.Combine(expected,relative)).SequenceEqual(
                      File.ReadAllBytes(Path.Combine(actual,relative))),relative);
        }
    }
    [STAThread] static int Main(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            string dest=Path.GetFullPath(args[0]);
            var source=Source.Default(Profile.All[0]);
            Output.Guard(source,dest);
            Bin.Check(!File.Exists(dest) && !Directory.Exists(dest),"Use an empty project test location");
            var lib=new SourceLibrary();lib.Remember(source);
            var cache=new Dictionary<string,FieldLayout>();
            Console.WriteLine("Desktop   "+Bin.Hash(File.ReadAllBytes(typeof(FieldProject).Assembly.Location)));
            foreach(string prior in new[]{"0.7.8","0.8.0"}){
                bool lights=prior=="0.8.0";
                string from=Published(prior,lights?"-Lit":"");
                var original=FieldProject.Read(Path.Combine(from,"Steppe.mhfield"));
                var next=original.Copy();next.UpgradeTerraces();
                if(!lights)next.SetLight(next.Areas.Single(q=>q.Area=="m01a04"),LightOptions.Default);
                string target=Published("0.8.1",lights?"-Native04-Lit":"-Native04-Lit04");
                foreach(var plan in new[]{original,next,original}){
                    var folder=Output.Fields(source,lib,plan,dest,true,false,null,cache);
                    Compare(folder,plan==next?target:from);
                    Console.WriteLine("PASS   "+(plan==next?"0.8.1":prior)+"   27 ARCs, placements and saved plan");
                }
                Bin.Check(original.Revision=="0.7.8" && next.Revision=="0.8.1","Prior plan changed");
            }
            Console.WriteLine("PASS   upgrade and return to previous recipe");
            return 0;
        }catch(Exception error){Console.Error.WriteLine(error);return 1;}
    }
}
}
