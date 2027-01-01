using System;
using System.IO;
using System.IO.Compression;
using System.Linq;

namespace Terrain {
static partial class Tests {
    static void MatchScene(Scene a,Scene b,string test) {
        Require(a.Ground.Points.SequenceEqual(b.Ground.Points) && a.Surface.Points.SequenceEqual(b.Surface.Points)
            && a.Mask.SequenceEqual(b.Mask) && a.Shell.Points.SequenceEqual(b.Shell.Points),test);
    }
    static void CheckSet(string root,Scene author,bool luma) {
        var common=Project.Read(Path.Combine(root,"m01a01.terrain"));
        Require(common.Title==author.Origin.Title && Project.From(author).EditSha==common.EditSha,"common project identity");
        Require(Directory.GetFiles(root,"*.zip").Length==3 && File.Exists(Path.Combine(root,"regions.json")),"regional outputs");
        foreach(var profile in Profile.All) {
            string name=Path.Combine(root,profile.Region+"-m01a01-"+(luma?"Luma3DS":"Azahar"));
            Require(File.ReadAllBytes(Path.Combine(root,"m01a01.terrain")).SequenceEqual(
                File.ReadAllBytes(Path.Combine(name,"edit.terrain"))),"same project in all exports");
            var target=common.Open(Source.Default(profile));
            MatchScene(author,target,"ported "+profile.Label);
            using(var zip=ZipFile.OpenRead(name+".zip")) {
                string path=(luma?"luma/titles/":"load/mods/")+profile.Title+"/romfs/"+(profile.Region=="JPN"?"data/":"loc/data/");
                Require(zip.Entries.Count==2 && zip.GetEntry(path+"m01.arc")!=null && zip.GetEntry(path+"m01a01.arc")!=null,"title paths "+profile.Region);
                foreach(var item in zip.Entries) {
                    byte[] actual;
                    using(var reader=new BinaryReader(item.Open()))actual=reader.ReadBytes((int)item.Length);
                    var arc=new Arc(actual);
                    if(item.Name=="m01.arc") {
                        foreach(var layer in target.Layers) {
                            var c=layer.Value;
                            var bytes=arc.Raw(arc.Find(Entry.SBC,c.Member.Leaf));
                            var expected=c==target.Ground || c==target.Shell?c.Encode():c.Bytes;
                            Require(bytes.SequenceEqual(expected),"target-owned "+layer.Key);
                        }
                    } else {
                        var model=target.Surface;
                        Require(model.Encode().SequenceEqual(arc.Raw(arc.Find(Entry.MOD,model.Member.Leaf))),"target-owned model");
                    }
                }
            }
        }
    }
    static void TestRegions(string root) {
        var originals=Profile.All.Select(Source.Default).ToArray();
        var lib=new SourceLibrary();
        foreach(var s in originals)lib.Remember(s);
        var sample=Trial(originals[0]);sample.Example();
        var portable=Project.From(sample);
        var legacy=Project.From(sample);
        legacy.Schema=1;legacy.Lighting=null;legacy.GeometrySha=legacy.EditSha=null;
        var previous="exports/M1/JPN.terrain";
        if(File.Exists(previous))legacy=Project.Read(previous);
        foreach(var s in originals) {
            Require(CommonGeometry.Measure(Trial(s))==CommonGeometry.Expected,"common fingerprint "+s.Game.Label);
            MatchScene(sample,legacy.Open(s),"v1 origin replay "+s.Game.Label);
        }
        foreach(var s in originals) {
            var authored=Trial(s);
            var tool=new Landscape();
            var b=new BrushSettings{Radius=178,Strength=0.65f};
            var hit=Hit(authored,410);
            tool.Begin(authored,b,hit,true);tool.Advance(hit,0.095f);tool.End(false);
            authored.Mask[191]=true;
            var json=Project.From(authored);
            Require(json.Schema==3 && json.Lighting.SequenceEqual(LightOptions.Default.Pack()) && json.Title==s.Game.Title && json.EditSha!=portable.EditSha,"custom edit provenance");
            foreach(var to in originals) {
                var mapped=json.Open(to);
                MatchScene(authored,mapped,"edit and mask "+s.Game.Region+" to "+to.Game.Region);
                var roundtrip=Project.From(mapped);
                Require(json.EditSha==roundtrip.EditSha && json.Title==roundtrip.Title && roundtrip.GeometrySha==json.GeometrySha,
                    "stable region-independent edit hash");
                MatchScene(authored,roundtrip.Open(s),"round trip "+s.Game.Region+" and "+to.Game.Region);
            }
        }
        var invalid=Project.From(sample);invalid.GeometrySha="wrong";
        Fails(()=>invalid.Open(originals[1]),"wrong geometry key");
        invalid=Project.From(sample);invalid.Edits[0].Y+=0.5f;
        Fails(()=>invalid.Open(originals[2]),"unaccounted changes");
        invalid=Project.From(sample);invalid.Masks=new[]{410,410};
        Fails(()=>invalid.Open(originals[0]),"invalid mask");
        invalid=Project.From(sample);invalid.Code=Profile.All[1].Code;
        Fails(()=>invalid.Open(originals[1]),"foreign revision");
        invalid=Project.From(sample);invalid.VisualSha=Profile.All[2].Area;
        Fails(()=>invalid.Open(originals[2]),"unrelated archive");
        legacy.Masks=new[]{698};Fails(()=>legacy.Open(originals[1]),"legacy mask out of range");
        var altered=Trial(originals[1]);altered.Ground.Bytes[altered.Ground.VertAt+12]^=1;
        Fails(()=>Project.From(altered),"changed native vertex data");
        var tool2=new Landscape();
        var brush=new BrushSettings{Radius=112};
        var q=Hit(sample,410);
        tool2.Begin(sample,brush,q,true);tool2.End(false);
        sample.History(false);
        var moved=Project.Switch(sample,originals[2]);
        Require(moved.Dirty && moved.Undo.Count==sample.Undo.Count && moved.Redo.Count==sample.Redo.Count,"switch preserves history");
        moved.History(true);
        Require(moved.Ground.Points[410].Y<sample.Ground.Points[410].Y,"redo after switch");
        moved.History(false);moved.History(false);
        Require(moved.Ground.Changes==0 && sample.Ground.Changes==4,"isolated undo after switch");
        moved.History(true);
        MatchScene(sample,moved,"round-trip history");
        string first=Output.AllRegions(sample,new SourceLibrary(),root,false);
        CheckSet(first,sample,false);
        string second=Output.AllRegions(moved,lib,root,true);
        CheckSet(second,moved,true);
        string customRoot=Path.Combine(root,"custom");
        var custom=Trial(originals[1]);
        var gesture=new Landscape();var center=Hit(custom,410);
        var brush2=new BrushSettings{Radius=220,Delta=21,Strength=0.74f,Falloff=1.3f};
        gesture.Begin(custom,brush2,center,true);gesture.Advance(center,0.145f);gesture.End(false);
        custom.Mask[319]=true;
        Require(CheckResult.Run(custom).Ok,"secondary flow candidate");
        string customSet=Output.AllRegions(custom,lib,customRoot,false);
        CheckSet(customSet,custom,false);
        string repeated=Output.AllRegions(custom,lib,customRoot,false);
        Require(customSet!=repeated && File.Exists(Path.Combine(customSet,"regions.json")),"no overwrite");
        string privateInput=Path.Combine(root,"test-inputs",originals[2].Game.Title);
        var eur=Trial(originals[2]);
        foreach(var resource in new[]{eur.Area.Shared,eur.Area.Visual}) {
            string file=Path.Combine(privateInput,resource.Key);
            Directory.CreateDirectory(Path.GetDirectoryName(file));
            File.WriteAllBytes(file,resource.Read());
        }
        var unverified=Source.Open(privateInput,Profile.All[2],null);
        Require(!unverified.Verified && Source.Identify(privateInput,Profile.All[0])==Profile.All[2],"identify extracted EUR");
        var bad=lib.Copy();bad.Remember(unverified);
        string refused=Path.Combine(root,"refused");
        Fails(()=>Output.AllRegions(sample,bad,refused,false),"unconfirmed regional source");
        Require(!Directory.Exists(refused),"no partial output on rejection");
        Fails(()=>Output.AllRegions(sample,bad,privateInput,false),"one destination overlaps foreign source");
        Fails(()=>unverified.SelectCode(Path.Combine(privateInput,eur.Area.Visual.Key)),"wrong update evidence");
        string code=Environment.GetEnvironmentVariable("MH4T_EUR_CODE");
        if(File.Exists(code)) {
            unverified.SelectCode(code);
            Require(unverified.Reload().Verified,"manual update selection survives reload");
            var manual=portable.Open(unverified);
            var isolated=Output.Patch(manual,Path.Combine(root,"manual"),false);
            foreach(string key in new[]{eur.Area.Shared.Key,eur.Area.Visual.Key}) {
                string relative=Path.Combine("load","mods",unverified.Game.Title,"romfs",key);
                Require(File.ReadAllBytes(Path.Combine(isolated,relative)).SequenceEqual(
                    File.ReadAllBytes(Path.Combine(first,"EUR-m01a01-Azahar",relative))),"manual EUR same as automatic EUR");
            }
            Console.WriteLine("Manual source   extracted EUR pair and a separately selected update image");
        }
        var payload=eur.Area.Visual.Read();
        payload[payload.Length-1]^=1;
        File.WriteAllBytes(Path.Combine(privateInput,eur.Area.Visual.Key),payload);
        Fails(()=>portable.Open(unverified),"mismatching target SHA");
        Fails(()=>Output.AllRegions(sample,bad,refused,false),"changed target after source selection");
        Require(!Directory.Exists(refused),"no publication after target mismatch");
        foreach(var s in originals) {
            var again=Trial(s);
            Require(again.Shared.Sha==s.Game.Main && again.Visual.Sha==s.Game.Area,"original input hash retained");
        }
        Console.WriteLine("Regions   legacy + 9 transfers, independent pairs, two platforms, secondary flow and failed preflight");
    }
}
}
