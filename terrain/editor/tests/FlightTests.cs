using System;
using System.IO;
using System.Linq;
using System.IO.Compression;
using System.Collections.Generic;
using System.Windows.Controls;
using System.Text;

namespace Terrain {
static partial class Tests {
    static Dictionary<int,int> FlightWords(string folder,Source s,bool luma){
        var path=Path.Combine(folder,"Flight");
        string file=Directory.GetFiles(path,s.Game.Region+"-Flight-*.zip").Single();
        var result=new Dictionary<int,int>();
        using(var zip=ZipFile.OpenRead(file)){
            var entry=zip.Entries.Single();
            Require(entry.FullName==FlightExport.Entry(s.Game,luma),"IPS title and platform");
            using(var b=new BinaryReader(entry.Open())){
                var buf=b.ReadBytes((int)entry.Length);
                Require(Encoding.ASCII.GetString(buf,0,5)=="PATCH" && Encoding.ASCII.GetString(buf,buf.Length-3,3)=="EOF" &&
                    (buf.Length-8)%9==0,"Small IPS structure");
                int previous=-1;
                for(int i=5;i<buf.Length-3;i+=9){
                    int offset=(buf[i]<<16)|(buf[i+1]<<8)|buf[i+2];
                    Require(buf[i+3]==0 && buf[i+4]==4 && previous<offset,"Single ordered float word");
                    result.Add(offset,(int)Bin.F(buf,i+5));previous=offset;
                }
            }
        }
        string report=File.ReadAllText(Path.Combine(path,s.Game.Region+"-flight.json"));
        Require(report.Contains(s.Game.Code) && report.Contains(Bin.Hash(File.ReadAllBytes(file))) &&
            FlightExport.Notice(folder).Contains("optional ZIP"),"Flight and terrain binding");
        using(var zip=ZipFile.OpenRead(Directory.GetFiles(folder,s.Game.Region+"-*.zip").Single()))
            Require(zip.Entries.All(e=>e.FullName.Contains("/romfs/") && !e.FullName.EndsWith(".ips")),"Pure RomFS package");
        return result;
    }
    static void TestFlightControls(string root,Source s,string ice,string lit){
        Require(s.Verified && s.Flights!=null && s.Flights.Fingerprint==s.Game.Code,"Verified flight update");
        Require(s.Flights.At(107).Offset==0xcce9f4 && s.Flights.At(108).Offset==0xccea0c &&
                s.Flights.At(107).Height==20000 && s.Flights.At(108).Height==10000,"Japanese approved words");
        Fails(()=>s.Flights.At(1707),"No day pit changes");
        Fails(()=>s.Flights.At(100),"No camp changes");
        Fails(()=>FlightExport.Encode(s,new FlightRoom[0]),"No empty IPS");
        Fails(()=>new FlightTable(s.Game,new byte[4],s.Game.Code),"Incomplete table input");
        Fails(()=>new FlightTable(s.Game,new byte[4],"not original"),"Reject unknown version");
        Fails(()=>FlightExport.Encode(new Source{Game=s.Game},new FlightRoom[0]),"Unverified input");
        Require(!Directory.GetFiles(Path.Combine(lit,"Flight"),"*.zip").Any() &&
            FlightExport.Notice(lit).Contains("retained"),"Lighting only stays isolated");
        var carry=FlightWords(ice,s,false);
        Require(carry.Count==5 && carry[0xcce9f4]==18288 && carry[0xccea0c]==9631,"Steppe + Seaway");
        var p=FieldProject.Terraces(7,8);
        var editor=new Editor();editor.Load(s);
        var ui=new FieldPanel(editor,p);
        var cache=new Dictionary<string,FieldLayout>();
        foreach(var choice in p.Areas.Where(a=>a.Include)){
            var layout=FieldLayout.Open(s,choice);
            ui.Choice=choice;ui.ShowLayout(layout,true);
            var text=ui.Get<TextBlock>("FlightY").Text;
            Require(text.Contains(layout.Number==7?"18288":"9631"),"Steppe preview "+choice.Area);
            var rows=new MonsterBook(s).Resolve(layout,choice.Seltas);
            var r=FlightRoom.Measure(s,100+layout.Number,layout.World,layout.Level.Physical,rows);
            Require(text==r.Caption && r.Changed && r.Height>=r.LowerBound,"Panel and export agree");
            int plateau=layout.Number==7?17288:8631;
            Require(r.SeltasHover==plateau && text.Contains("Seltas hover estimate") &&
                text.Contains(plateau.ToString()) && r.TransferTip.Contains((plateau+3000).ToString()) &&
                (string)ui.Get<TextBlock>("FlightY").ToolTip==r.TransferTip,"Separate command and hover");
            var ground=r.LaunchGround;
            r.LaunchGround=r.Height-400;
            Require(r.SeltasHover==r.Height+1600,"Seltas takeoff minimum");
            r.LaunchGround=null;
            Require(!r.SeltasHover.HasValue && !r.Caption.Contains("Seltas hover estimate"),"No ground, no prediction");
            r.LaunchGround=ground;
            Fails(()=>FlightExport.Encode(s,new[]{r,r}),"Duplicate flight rooms");
            int height=r.Height;
            r.Height=r.LowerBound-1;Fails(()=>FlightExport.Encode(s,new[]{r}),"Restricted height");
            r.Height=r.Word.Height+2001;Fails(()=>FlightExport.Encode(s,new[]{r}),"Flight cap");
            r.Height=height;
            Fails(()=>FlightExport.Encode(Source.Default(Profile.All[1]),new[]{r}),"Foreign update");
            cache.Add(choice.Area,layout);
        }
        ui.Window.Close();editor.Window.Close();
        string steppe=Output.Fields(s,new SourceLibrary(),p,root,false,false,null,cache);
        var trial=FlightWords(steppe,s,false);
        Require(trial.Count==2 && trial.All(t=>carry[t.Key]==t.Value),"Steppe-only profile");
        p.SyncMonsters(false);
        string isolated=Output.Fields(s,new SourceLibrary(),p,root,false,false);
        Require(!Directory.Exists(Path.Combine(isolated,"Flight")),"Preserve actor-off control");
        var seaway=new SeawayPlan();
        string classic=Output.Seaway(s,new SourceLibrary(),seaway,root,true,false);
        var words=FlightWords(classic,s,true);
        Require(words.Count==2 && words.ContainsKey(s.Flights.At(403).Offset) &&
            words.ContainsKey(s.Flights.At(409).Offset),"Legacy Seaway does not inherit Steppe");
        string title=Path.Combine(root,"check-flight",s.Game.Title);
        string folder=Directory.CreateDirectory(Path.Combine(title,"romfs")).FullName;
        Require(FlightExport.CheckOverlay(s.Game,folder).StartsWith("No standard"),"Missing patch notice");
        Fails(()=>FlightExport.CheckOverlay(Profile.All[1],folder),"Wrong title");
        foreach(string filename in new[]{"code.ips","exefs/code.ips"}){
            string path=Path.Combine(title,filename);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllText(path,"external");
            Require(FlightExport.CheckOverlay(s.Game,folder).Contains(filename) &&
                File.ReadAllText(path)=="external","Leave existing code alone");
        }
        Console.WriteLine("PASS   flight controls   calibrated 07 and 08, legacy export, no-op, foreign image and overlay fixtures");
    }
}
}
