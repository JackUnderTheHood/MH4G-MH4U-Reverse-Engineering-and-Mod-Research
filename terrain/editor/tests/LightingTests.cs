using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace Terrain {
static partial class Tests {
    static void LightClick(LightPanel panel,string name){
        var b=panel.Get<ButtonBase>(name);
        Require(b.IsEnabled,"active light control "+name);
        var toggle=b as ToggleButton;
        if(toggle!=null)toggle.IsChecked=toggle.IsChecked!=true;
        b.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
    }
    static void VerifyLightBytes(Model mesh,TerrainLighting light,byte[] baseline,byte[] output,bool moved){
        var expected=(byte[])baseline.Clone();
        int changed=0;
        for(int j=0;j<mesh.Groups.Length;j++){
            Part g=mesh.Groups[j];
            for(int i=g.Start;i<g.Start+g.Count;i++){
                if(g.Stride<27)continue;
                int at=mesh.Offset[i]+24;
                if(baseline[at]==output[at] && baseline[at+1]==output[at+1] && baseline[at+2]==output[at+2])continue;
                uint format=Bin.U(baseline,Bin.I(baseline,52)+48*j+20);
                Require(light.Shows(j) && ((g.Stride==28 && format==0x59DC400B) || (g.Stride==32 && format==0x3F78800C)) &&
                    mesh.Normals[i].Y>=.42f && (sbyte)output[at-11]>=54 && (!moved || mesh.Original[i].Y!=mesh.Points[i].Y),"qualified RGB target");
                for(int c=0;c<3;c++){
                    Require(output[at+c]<=127 && output[at+c]==light.Colors[at+c],"bounded preview RGB");
                    expected[at+c]=output[at+c];
                }
                changed++;
            }
        }
        Require(changed==light.Changed && changed>0 && light.Brighter+light.Darker==changed &&
            expected.SequenceEqual(output),"only the reported RGB bytes changed");
    }
    static void SkyTests(){
        V up=new V(0,1,0),o=new V();
        V[] roof={new V(-900,160,-900),new V(900,160,-900),new V(900,160,900),new V(-900,160,900)};
        var probe=new SkyProbe(roof,new[]{new Tri(0,1,2,0),new Tri(2,3,0,0)});
        Require(probe.Cover(roof,o,up)>.90f,"a low ceiling covers the sky");
        Require(probe.Cover(roof,new V(0,172,0),up)==0,"ground above the ceiling is in the open");
        var wall=roof.Select(p=>new V(85,p.X+950,p.Z)).ToArray();
        probe=new SkyProbe(wall,new[]{new Tri(0,1,2,0),new Tri(2,3,0,0)});
        float shade=probe.Cover(wall,o,up);
        Require(shade>.23f && shade<.7f,"a cliff shades part of the field");
        var high=wall.Select(p=>p+up*3000).ToArray();probe.Refit(high);
        Require(probe.Cover(high,o,up)==0,"distant or raised mesh no longer blocks local light");
        probe.Refit(wall);
        Require(probe.Cover(wall,o,up)==shade,"refit is reversible");
    }
    static void LightBrushUI(string dir){
        var e=new Editor();e.Start(null);
        var w=e.World;var light=w.Surface.Lighting;var panel=e.Lights;
        Require(w.Light.Same(LightOptions.Default) && panel.Get<CheckBox>("AutoLight").IsChecked==true &&
            light.Changed==0 && !w.Dirty && w.Surface.Encode().SequenceEqual(w.Surface.Bytes),"new project light defaults");
        Press(e,"Example");
        Screen(e,Path.Combine(dir,"sample.png"),1450,900);
        Require(light.Changed>0,"automatic first stroke");
        var project=Project.From(w);
        Require(project.Schema==3 && project.Lighting.SequenceEqual(LightOptions.Default.Pack()),"versioned light settings");
        var lit=w.Surface.Encode();
        var ground=w.Ground.Encode();var shell=w.Shell.Encode();
        int count=w.Undo.Count;
        LightClick(panel,"BaseLight");
        Require(e.View.BaseLight && !e.View.Changes && e.View.Visual && e.View.Textured,"base comparison uses textured view");
        var pixels=e.View.Pixels.ToArray();var depth=e.View.Depth.ToArray();
        Require(lit.SequenceEqual(w.Surface.Encode()) && Project.From(w).EditSha==project.EditSha,"comparison leaves output untouched");
        LightClick(panel,"BaseLight");
        int changed=pixels.Where((p,i)=>p!=e.View.Pixels[i]).Count();
        Require(changed>500 && depth.SequenceEqual(e.View.Depth) && !e.View.BaseLight && count==w.Undo.Count,"same-depth light preview");
        LightClick(panel,"AutoLight");
        var baseline=w.Surface.Encode();
        Require(!w.Light.Enabled && light.Changed==0 && !baseline.SequenceEqual(lit) && pixels.SequenceEqual(e.View.Pixels),"disabled means preview base");
        Press(e,"Undo");
        Require(lit.SequenceEqual(w.Surface.Encode()) && w.Light.Enabled,"undo lighting");
        VerifyLightBytes(w.Surface,light,baseline,lit,true);
        Press(e,"Redo");Require(baseline.SequenceEqual(w.Surface.Encode()),"redo disabling the light");
        Press(e,"Undo");LightClick(panel,"TuneLight");
        Require(panel.Get<StackPanel>("LightSliders").Visibility==Visibility.Visible,"visible lighting controls");
        panel.Get<Slider>("LightStrength").Value=0;
        Require(baseline.SequenceEqual(w.Surface.Encode()),"zero strength");
        panel.Get<Slider>("LightStrength").Value=93;
        panel.Get<Slider>("LightExposure").Value=-24;
        panel.Get<Slider>("LightShade").Value=91;
        Require(w.Light.Same(new LightOptions(true,93,-24,91)) && light.Darker>0,"manual darkening");
        var tuned=w.Surface.Encode();
        Require(!tuned.SequenceEqual(lit) && w.Ground.Encode().SequenceEqual(ground) && w.Shell.Encode().SequenceEqual(shell),"lighting leaves collision alone");
        Screen(e,Path.Combine(dir,"brush-lighting.png"),1450,1000);
        string path=Path.Combine(dir,"tuned.terrain");
        Project.Save(w,path);
        Require(!w.Dirty && Project.Read(path).Open(w.Source).Surface.Encode().SequenceEqual(tuned),"lighting project round trip");
        LightClick(panel,"ResetLight");
        Require(lit.SequenceEqual(w.Surface.Encode()) && w.Dirty,"automatic settings restored exactly");
        Press(e,"Undo");Require(!w.Dirty && tuned.SequenceEqual(w.Surface.Encode()),"undo restores the saved light");
        Press(e,"Reset");Require(w.Surface.Lighting.Changed==0 && w.Surface.Encode().SequenceEqual(w.Surface.Bytes),"terrain reset leaves no colour");
        Press(e,"Undo");Require(w.Surface.Encode().SequenceEqual(tuned),"undo terrain reset");
        var linked=Project.Switch(w,Source.Default(Profile.All[1]));
        Require(linked.Light.Same(w.Light) && linked.Surface.Lighting.Digest()==light.Digest() && !linked.Dirty,"portable light state");
        linked.History(false);linked.History(true);
        Require(!linked.Dirty && linked.Surface.Lighting.Digest()==light.Digest(),"round trip with history");
        File.WriteAllBytes(Path.Combine(dir,"sample-base.mod"),baseline);
        File.WriteAllBytes(Path.Combine(dir,"sample-lit.mod"),lit);
        Console.WriteLine("Lighting   Area 01   "+changed+" different pixels at identical depth");
    }
    static void BrushLightingData(string dir){
        var source=Source.Default(Profile.All[0]);
        var log=new List<object>();int count=0;
        foreach(var area in source.Areas.Where(a=>AreaRules.Get(a.Id)!=null)){
            var w=new Scene(source,area);
            var model=w.Surface;var light=model.Lighting;
            if(w.Rules.Reference)w.Example();else w.GradeFloor();
            var bytes=model.Encode();
            var digest=light.Digest();
            Require(w.Writable && w.Light.Enabled && light.Changed>0 && light.Changed<=model.Changes,"eligible changed surface "+area.Id);
            var settings=w.Light;w.Light=LightOptions.Off;
            var baseline=model.Encode();
            w.Light=settings;
            VerifyLightBytes(model,light,baseline,bytes,true);
            light.Serial=true;w.Synchronize();
            Require(bytes.SequenceEqual(model.Encode()) && digest==light.Digest(),"serial lighting "+area.Id);
            light.Serial=false;w.Synchronize();
            Require(bytes.SequenceEqual(model.Encode()) && digest==light.Digest(),"repeat lighting "+area.Id);
            var project=Project.From(w);
            foreach(var profile in Profile.All.Skip(1)){
                var other=project.Open(Source.Default(profile));
                Require(digest==other.Surface.Lighting.Digest() && other.Light.Same(w.Light),"regional light "+area.Id);
            }
            var clock=Stopwatch.StartNew();
            for(int i=0;i<5;i++){
                w.Synchronize();
                Require(light.Changed>0,"repeated light calculation");
            }
            clock.Stop();
            log.Add(new{area=area.Id,changes=model.Changes,lighting=light.Report(),replayMs=clock.Elapsed.TotalMilliseconds/5});
            Console.WriteLine("Lighting   "+area.Id+"   "+light.Changed+" RGB vertices   "+(clock.Elapsed.TotalMilliseconds/5).ToString("0.00")+" ms per warm update");
            w.History(false);Require(light.Changed==0 && !w.Dirty && model.Encode().SequenceEqual(model.Bytes),"clear brush light "+area.Id);
            w.History(true);Require(model.Encode().SequenceEqual(bytes),"restore brush light "+area.Id);
            count++;
        }
        Require(count==8,"brush light coverage");
        File.WriteAllText(Path.Combine(dir,"brush.json"),Bin.Json(log));
        var a1=Trial(source);
        a1.Example();
        var original=Project.From(a1);
        var defaultColors=a1.Surface.Lighting.Colors.ToArray();
        var noShadow=new LightOptions(true,80,0,0);
        var fullShadow=new LightOptions(true,80,0,100);
        a1.SetLight(noShadow);var off=a1.Surface.Encode();a1.SetLight(fullShadow);
        Require(!a1.Surface.Encode().SequenceEqual(off),"local shade slider changes the calculation");
        a1.SetLight(LightOptions.Default);
        Require(defaultColors.SequenceEqual(a1.Surface.Lighting.Colors),"shade tuning does not accumulate");
        var invalid=Project.From(a1);
        invalid.Lighting[3]=1;Fails(()=>invalid.Validate(),"lighting edit digest");
        foreach(var bad in new[]{null,new int[0],new[]{2,1,80,0,65},new[]{1,3,80,0,65},new[]{1,1,80,33,65},
            new[]{1,1,101,0,65},new[]{1,1,80,0,-1},new[]{1,1,80,0,100,1}}){
            var broken=Project.From(a1);broken.Lighting=bad;
            Fails(()=>broken.Validate(),"unsupported light parameters");
        }
        invalid=Project.From(a1);invalid.Schema=2;
        Fails(()=>invalid.Validate(),"cannot hide lighting in v2");
        var older=Project.Read("exports/M1-v0.4.1/m01a01-Azahar-all/m01a01.terrain");
        var prior=older.Open(source);
        Require(older.Schema==2 && !prior.Light.Enabled && prior.Surface.Lighting.Changed==0 &&
            Project.From(prior).EditSha==older.EditSha,"legacy brush identity");
        prior.SetLight(LightOptions.Default);
        Require(Project.From(prior).Schema==3 && prior.Dirty && prior.Surface.Lighting.Changed>0,"opt in to lighting on v2");
        prior.History(false);
        Require(!prior.Dirty && Project.From(prior).EditSha==older.EditSha,"restore old intent");
        var cancel=Trial(source);
        cancel.Begin(cancel.AnchorFace,cancel.Center);cancel.Dab(new BrushSettings(),cancel.Center,cancel.AnchorFace);
        Require(cancel.Surface.Lighting.Changed>0,"live lighting before release");
        cancel.Cancel();Require(cancel.Surface.Lighting.Changed==0 && !cancel.Dirty,"cancelled light");
        var locked=new BrushSettings{Tool=Tool.Protect};
        cancel.Begin(cancel.AnchorFace,cancel.Center);cancel.Dab(locked,cancel.Center,cancel.AnchorFace);cancel.Finish();
        cancel.Begin(cancel.AnchorFace,cancel.Center);cancel.Dab(new BrushSettings(),cancel.Center,cancel.AnchorFace);cancel.Finish();
        Require(cancel.Ground.Changes==0 && cancel.Surface.Lighting.Changed==0,"protected ground unchanged");
        foreach(var tool in new[]{Tool.Raise,Tool.Lower,Tool.Flatten,Tool.Smooth,Tool.Target,Tool.Ramp,Tool.Step,Tool.Soften}){
            var scene=Trial(source);int face=scene.AnchorFace;
            var brush=new BrushSettings{Tool=tool,Radius=510,Delta=75,Height=scene.Center.Y+70};
            scene.Begin(face,scene.Center);scene.Dab(brush,scene.Center,face);
            if(tool==Tool.Ramp)scene.Dab(brush,scene.Ground.Points[543],face);
            scene.Finish();
            Require(scene.Surface.Changes>0 && scene.Surface.Lighting.Changed>0,"automatic brush lighting "+tool);
        }
        var clone=original.Open(source);
        var raw=clone.Surface.Bytes;
        for(int j=0;j<clone.Surface.Groups.Length;j++)raw[Bin.I(raw,52)+48*j+20]^=1;
        var guarded=new TerrainLighting(clone,LightOptions.Default);
        Require(guarded.Changed==0 && raw.SequenceEqual(guarded.Colors),"unknown formats never receive colour");
        var previewOnly=new Scene(source,source.Areas.Single(a=>a.Id=="m01a05"));
        Require(!previewOnly.Writable && previewOnly.Surface.Lighting==null,"unsupported area stays read-only");
    }
    static void FieldLightingUI(string dir){
        var e=new Editor();e.Start(null);
        var ui=new FieldPanel(e);var p=ui.Project;
        Require(p.Format=="MH4T/field/2" && p.Areas.All(c=>c.Light.Same(LightOptions.Default)),"lighting enabled for new field plans");
        var row=p.Areas.Single(a=>a.Area=="m01a07");
        ui.Choice=row;var l=FieldLayout.Open(ui.Source,row);
        ui.ShowLayout(l,true);FieldSize(ui,1420,920);
        var visible=ui.Edited.Pixels.ToArray();var depth=ui.Edited.Depth.ToArray();
        var result=l.Lighting.Colors;
        var digest=p.Digest();
        LightClick(ui.Lights,"BaseLight");
        Require(ui.Edited.BaseLight && ui.Project.Digest()==digest && depth.SequenceEqual(ui.Edited.Depth) &&
            visible.Where((v,i)=>v!=ui.Edited.Pixels[i]).Count()>1000,"field lighting comparison");
        LightClick(ui.Lights,"BaseLight");
        Require(visible.SequenceEqual(ui.Edited.Pixels),"return to lit field");
        LightClick(ui.Lights,"TuneLight");
        ui.Lights.Get<Slider>("LightShade").Value=25;
        ui.Lights.Get<Slider>("LightExposure").Value=16;
        Require(ui.Choice.Light.Exposure==16 && ui.Choice.Light.Shade==25 && ui.Project.Digest()!=digest &&
            ui.Project.Areas.Where(c=>c!=ui.Choice).All(c=>c.Light.Same(LightOptions.Default)),"independent room controls");
        string single=ui.Project.Digest();
        LightClick(ui.Lights,"CopyLight");
        Require(ui.Project.Areas.Where(q=>q.Include).All(q=>q.Light.Same(ui.Choice.Light)) &&
            ui.Project.Areas.Where(q=>!q.Include).All(q=>q.Light.Same(LightOptions.Default)),"copy only to checked rooms");
        Control(ui,"Undo");
        Require(ui.Project.Digest()==single && ui.Choice.Light.Exposure==16,"one-step undo of batch lighting");
        var path=Path.Combine(dir,"room.mhfield");ui.Project.Save(ui.Source,path);
        var reopened=FieldProject.Read(path);
        Require(reopened.Digest()==ui.Project.Digest() && FieldLayout.Open(ui.Source,reopened.Areas.Single(a=>a.Area==row.Area)).
            Lighting.Colors.SequenceEqual(ui.Layout.Lighting.Colors),"repeat room shading after opening");
        var wrong=reopened.Copy();wrong.Areas[1].Lighting[2]--;
        var bad=Path.Combine(dir,"changed.mhfield");
        File.WriteAllText(bad,FieldJson.Document(wrong));Fails(()=>FieldProject.Read(bad),"lighting checksum");
        wrong=reopened.Copy();wrong.Areas[1].Lighting=null;
        Fails(()=>wrong.Validate(),"field without required controls");
        wrong=reopened.Copy();wrong.Format="MH4T/field/1";
        Fails(()=>wrong.Validate(),"lighting in legacy field");
        Control(ui,"Undo");Control(ui,"Undo");
        Require(ui.Project.Digest()==digest && ui.Layout.Lighting.Colors.SequenceEqual(result),"undo both light sliders");
        Control(ui,"Redo");Require(ui.Choice.Light.Shade==25,"redo shadow blend");
        LightClick(ui.Lights,"ResetLight");
        Require(ui.Project.Digest()==digest && ui.Layout.Lighting.Colors.SequenceEqual(result),"reset one room");
        LightClick(ui.Lights,"AutoLight");
        Require(ui.Layout.Lighting.Changed==0 && ui.Layout.Lighting.Colors.SequenceEqual(l.Level.Models[l.World.Surface.Member.Id].Bytes),
            "turning off restores published floor");
        LightClick(ui.Lights,"AutoLight");
        FieldSize(ui,1420,920);
        var image=new RenderTargetBitmap(1420,920,96,96,PixelFormats.Pbgra32);
        image.Render((Grid)ui.Window.Content);var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(image));
        using(var file=File.Create(Path.Combine(dir,"field-lighting.png")))png.Save(file);
        var old=FieldProject.Terraces(4,6,7,8,9);old.Revision="0.7.8";old.Validate();string key=old.Digest();
        var previous=new FieldPanel(e,old);
        previous.ShowLayout(FieldLayout.Open(ui.Source,previous.Choice),true);
        Require(previous.Layout.Lighting==null && previous.Lights.Get<CheckBox>("AutoLight").IsChecked==false,"old field opens unmodified");
        LightClick(previous.Lights,"AutoLight");
        Require(previous.Project.Format=="MH4T/field/2" && previous.Project.Areas.Count(a=>a.Light.Enabled)==1 &&
            previous.Layout.Lighting.Changed>0,"opt in without changing other rooms");
        Control(previous,"Undo");Require(previous.Project.Digest()==key && previous.Layout.Lighting==null,"undo opt in");
        Console.WriteLine("Lighting   Field layout controls, undo and preview verified");
    }

    static void FieldLightingData(string dir){
        var source=Source.Default(Profile.All[0]);
        var plan=FieldProject.Adaptive(4,6,7,8,9);
        var rows=new List<object>();
        foreach(var row in plan.Areas.Where(r=>r.LevelRoom)){
            var layout=FieldLayout.Open(source,row);
            var l=layout.Lighting;var model=layout.Level.Models[layout.World.Surface.Member.Id];
            var colors=l.Colors;var digest=l.Digest();
            VerifyLightBytes(model,l,model.Bytes,colors,false);
            var serial=new TerrainLighting(layout.World,row.Light,layout){Serial=true};
            Require(colors.SequenceEqual(serial.Colors) && digest==serial.Digest(),"same parallel colour order "+row.Area);
            rows.Add(new{area=row.Area,mode="preset",lighting=l.Report()});
            var data=new LightOptions(true,95,28,74);
            var collision=layout.Level.Physical["g00"].Bytes.ToArray();
            l.Options=data;Require(!l.Colors.SequenceEqual(colors),"manual room light");
            l.Options=row.Light;
            Require(l.Colors.SequenceEqual(colors) && collision.SequenceEqual(layout.Level.Physical["g00"].Bytes),"reversible room light");
        }
        foreach(var row in plan.Areas){
            if(row.LevelRoom)plan.ChooseLevel(row,false);
            row.Include=true;
        }
        plan.Validate();
        var cache=new Dictionary<string,FieldLayout>();
        foreach(var row in plan.Areas){
            var layout=FieldLayout.Open(source,row);cache.Add(row.Area,layout);
            var l=layout.Lighting;var m=layout.World.Surface;var bytes=FieldStreams.EncodeModel(m);
            var output=(byte[])bytes.Clone();l.Write(output);
            VerifyLightBytes(m,l,bytes,output,true);
            var digest=l.Digest();
            var other=row.Copy();other.Strength=0;layout.Set(other);
            Require(l.Changed==0,"no adjustment at zero grading "+row.Area);
            other.Strength=55;layout.Set(other);Require(l.Changed>0 && l.Digest()!=digest,"graded light strength "+row.Area);
            layout.Set(row);Require(digest==l.Digest(),"no incremental drift "+row.Area);
            l.Serial=true;l.Invalidate();
            Require(l.Digest()==digest,"serial and parallel grade "+row.Area);
            l.Serial=false;
            rows.Add(new{area=row.Area,mode="grade",lighting=l.Report()});
            Console.WriteLine("Lighting   "+row.Area+"   "+l.Changed+" graded vertices");
        }
        File.WriteAllText(Path.Combine(dir,"field.json"),Bin.Json(rows));
        var lib=new SourceLibrary();lib.Remember(source);
        string pack=Output.Fields(source,lib,plan,dir,true,false,null,cache);
        var saved=FieldProject.Read(Path.Combine(pack,"Steppe.mhfield"));
        Require(saved.Digest()==plan.Digest() && Directory.GetFiles(pack,"*.zip").Length==3,"all grade export");
        var copy=plan.Copy();
        foreach(var row in copy.Areas)copy.SetLight(row,LightOptions.Off);
        string control=Output.Fields(source,lib,copy,dir,true,false,null,cache);
        Require(Directory.GetFiles(control,"*.zip").Length==3,"all region grade control");
    }

    static void TestLighting(string root){
        var sync=SynchronizationContext.Current;
        try{
            SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
            var dir=Directory.CreateDirectory(Path.Combine(root,"lighting")).FullName;
            SkyTests();LightBrushUI(dir);BrushLightingData(dir);FieldLightingUI(dir);FieldLightingData(dir);
            Console.WriteLine("PASS   Brush, field and named design lighting");
        }finally{SynchronizationContext.SetSynchronizationContext(sync);}
    }
}
}
