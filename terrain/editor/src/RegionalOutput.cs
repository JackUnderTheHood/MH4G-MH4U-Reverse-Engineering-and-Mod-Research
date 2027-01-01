using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
static partial class Output {
    public static string AllRegions(Scene author,SourceLibrary sources,string parent,bool luma,IProgress<string> progress=null) {
        var project=Project.From(author);
        var library=sources.Copy();
        library.Remember(author.Source);
        var plans=new List<Plan>();
        var failures=new List<string>();
        string target=luma?"Luma3DS":"Azahar";
        string final=UnusedPath(author.Source,Path.GetFullPath(parent),project.Id+"-"+target+"-all");
        library.Protect(final);
        foreach(var p in Profile.All) {
            try {
                if(progress!=null)progress.Report("Checking "+p.Label+" v"+p.Version+"  ·  "+(plans.Count+failures.Count+1)+" of 3");
                var known=library.Known(p);
                var s=known!=null?known.Reload():library.Resolve(p);
                Guard(s,final);
                Bin.Check(s.Game==p && s.Verified,"A matching update is required for "+p.Title);
                plans.Add(Prepare(project.Open(s),project,author));
            } catch(Exception ex) {failures.Add(p.Region+"   "+ex.Message);}
        }
        Bin.Check(failures.Count==0,"No patches were written. Check the region sources or export just the active profile.\n\n"+
            string.Join("\n",failures));

        // All regions passed before the first write. Publish the directory only
        // after every ZIP and the common project have survived a read-back.
        if(progress!=null)progress.Report("Verifying three "+target+" ZIPs…");
        string temp=NewFolder(author.Source,Path.GetDirectoryName(final),".building-"+Guid.NewGuid().ToString("N"));
        var regions=new List<object>();
        foreach(var plan in plans) {
            var p=plan.World.Source.Game;
            string folder=Stage(plan,temp,luma);
            string zip=folder+".zip";
            regions.Add(new {
                region=p.Region,title=p.Title,version=p.Version,updateCodeSha256=plan.World.Source.UpdateHash,
                archive=Path.GetFileName(zip),sha256=Bin.Hash(File.ReadAllBytes(zip)),
                manifest=Path.GetFileName(folder)+"/manifest.json",manifestSha256=Bin.Hash(File.ReadAllBytes(Path.Combine(folder,"manifest.json"))),
                mainSha256=Bin.Hash(plan.Archives[0]),areaSha256=Bin.Hash(plan.Archives[1])
            });
        }
        string common=Path.Combine(temp,project.Id+".terrain");
        File.WriteAllText(common,Bin.Json(project));
        Bin.Check(Project.Read(common).EditSha==project.EditSha,"Staged project mismatch");
        var summary=new {
            format=1,status="Offline only. No installation, game or hardware test.",
            target=target,area=project.Id,originTitle=project.Title,geometrySha256=project.GeometrySha,editSha256=project.EditSha,
            project=Path.GetFileName(common),projectSha256=Bin.Hash(File.ReadAllBytes(common)),
            ground=author.Ground.Changes,shell=author.Shell.Changes,visual=author.Surface.Changes,
            protectedVertices=project.Masks.Length,regions=regions
        };
        File.WriteAllText(Path.Combine(temp,"regions.json"),Bin.Json(summary));
        File.WriteAllText(Path.Combine(temp,"README.txt"),
            "MH4G / MH4U    "+project.Id+"    "+target+"\r\n\r\n"+
            "One edit, three independent offline builds. Each ZIP is for a single title and contains two ARC files.\r\n"+
            "Choose only the ZIP for the matching title and revision. Read its sibling folder's INSTALL.txt first.\r\n"+
            "Back up any existing overlays. Do not place this whole directory in a game profile.\r\n"+
            "Keep regions.json, manifest.json and the .terrain project for verification and rollback.\r\n\r\n"+
            string.Join("\r\n",Profile.All.Select(p=>p.Label+"  v"+p.Version+"  "+p.Title))+"\r\n");
        Directory.Move(temp,final);
        return final;
    }
}
}
