using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static partial class Tests {
    static void TestCrossing(Editor editor,string root){
        var previous=FieldProject.Adaptive(4,6,7,8,9);
        previous.Revision="0.7.8";previous.Validate();
        string oldKey=previous.Digest();
        var ui=new FieldPanel(editor,previous.Copy());
        FieldSize(ui,1260,780);ui.LoadArea(true);DrainField(ui);FieldSize(ui,1260,780);
        var deck=ui.Layout;
        var original=deck.Level.Physical["g00"];
        Require(deck.Number==4 && !deck.Level.RaisedBridge && deck.Lighting.Changed>0 &&
            ui.Get<Button>("UpgradeTerraces").Visibility==Visibility.Visible &&
            ui.Get<WrapPanel>("Details").Children.Count==6,"Retain the prior lit deck");
        Require(original.Faces.Length==2576 &&
            Enumerable.Range(0,2576).Count(deck.Level.IsRamp)==108 &&
            ui.Preview.Surface(false).Points.Length==12229 && ui.Preview.Surface(false).Faces.Length==9740,
            "Prior ramp copies, panels and deck sides");
        var oldColors=deck.Lighting.Colors.ToArray();
        var oldBytes=original.Bytes.ToArray();
        Control(ui,"UpgradeTerraces");
        var current=FieldProject.Adaptive(4,6,7,8,9);
        Require(ui.Choice.OpenFord && ui.Project.Digest()==current.Digest(),"0.7.8 upgrades directly to the permanent ford");
        Control(ui,"Undo");
        Require(ui.Project.Digest()==oldKey && !ui.Choice.RaisedBridge &&
            ui.Layout.Level.Physical["g00"].Bytes.SequenceEqual(oldBytes) &&
            ui.Layout.Lighting.Colors.SequenceEqual(oldColors),"Restore the old deck and lighting");
        // Old raised crossings still open with their exact span controls and measurements.
        var next=current.Copy();next.Revision="0.8.2";next.Validate();
        ui=new FieldPanel(editor,next.Copy());
        FieldSize(ui,1260,780);ui.LoadArea(true);DrainField(ui);FieldSize(ui,1260,780);
        var after=ui.Layout;
        Require(ui.Project.Digest()==next.Digest() && ui.Choice.RaisedBridge &&
            after.Level.RaisedBridge && after.Lighting.Changed>0 &&
            ui.Get<Button>("UpgradeTerraces").Visibility==Visibility.Visible &&
            ui.Get<WrapPanel>("Details").Children.Count==13 && ui.Choice.RestoreWestBank,"Legacy 0.8.2 crossing preview");
        Require(previous.Areas.Where(a=>a.ShapeKey()!=next.Areas.Single(b=>b.Area==a.Area).ShapeKey())
            .Single().Area=="m01a04","Only the bridge invalidates the cache");
        var color=after.Lighting.Colors.ToArray();
        Require(color.Length==427482 && !oldColors.SequenceEqual(color),"Recalculate light on the new geometry");
        var gates=after.Gates;
        foreach(var gate in gates){
            var a=after.Level.Position(gate);
            var b=deck.Level.Position(deck.Gates.Single(g=>g.Arrival==gate.Arrival && g.Peer==gate.Peer));
            Require(a.X==b.X && a.Z==b.Z && (gate.Peer!=2?a.Y==b.Y:Math.Abs(a.Y-(gate.Arrival?-200:358.67163))<.01),
                "Gate pair "+gate.Peer);
        }
        Require(after.Level.Physical["g00"].Faces.Length==2553 && after.Level.Physical["g00-shell"].Faces.Length==1230
            && after.Level.Physical["cam"].Faces.Length==576,"Level bed and both alternate surfaces");
        Require(ui.Get<StackPanel>("Spans").Visibility==Visibility.Visible,"Span preview controls");
        Control(ui,"Hotspot");FieldSize(ui,1260,780);
        var layers=after.Level.Physical;
        foreach(string key in new[]{"w00","w00-shell"}){
            var p=new V(2549.009f,-200,-1814.525f);
            Require(layers[key].Points.Min(v=>v.DistanceXZ(p))>150,
                "Keep the east corner out of the low bank landing "+key);
        }
        var pixels=ui.Edited.Pixels.ToArray();
        int state=3;
        foreach(string toggle in new[]{"EastUp","WestUp","EastUp","WestUp"}){
            Control(ui,toggle);FieldSize(ui,1260,780);
            state^=toggle=="EastUp"?1:2;
            Require(ui.Preview.EastUp==((state&1)!=0) && ui.Preview.WestUp==((state&2)!=0) &&
                    ui.Project.Digest()==next.Digest() && !ui.Edited.Pixels.SequenceEqual(pixels),"Preview state "+state);
            pixels=ui.Edited.Pixels.ToArray();
            foreach(var c in layers.Values)for(int i=0;i<c.Parts;i++){
                int role=Bin.I(c.Bytes,140+72*i);
                int f=Array.FindIndex(c.Faces,t=>t.Part==i);
                bool show=role==0 || role==((state&1)!=0?1:2) || role==((state&2)!=0?3:4);
                Require(f>=0 && ui.Preview.HiddenPanel(c,f)!=show,"Preview role "+role+" in "+c.Member.Leaf);
            }
            Require(!ui.Preview.HiddenPanel(after.World.Ground,0) &&
                    ui.Preview.Local.Pieces.All(m=>ui.Preview.VisiblePiece(m,true)),"Original preview keeps both spans");
        }
        FieldSize(ui,1500,1030);
        ui.Get<StackPanel>("Spans").BringIntoView();
        ui.Get<WrapPanel>("Details").BringIntoView();
        ((Grid)ui.Window.Content).UpdateLayout();
        var shot=new RenderTargetBitmap(1500,1030,96,96,PixelFormats.Pbgra32);
        shot.Render((Grid)ui.Window.Content);
        var writer=new PngBitmapEncoder();writer.Frames.Add(BitmapFrame.Create(shot));
        using(var image=File.Create(Path.Combine(root,"crossing-window.png")))writer.Save(image);
        string path=Path.Combine(root,"crossing.mhfield");
        ui.Project.Save(ui.Source,path);
        var reopened=FieldProject.Read(path);
        Require(reopened.Digest()==next.Digest() && reopened.Areas.Single(a=>a.RaisedBridge).Area=="m01a04",
            "New lighting and bridge plan");
        Control(ui,"UpgradeTerraces");
        var ford=ui.Layout;
        Require(ui.Project.Digest()==current.Digest() && ui.Choice.OpenFord && !ui.Choice.RaisedBridge &&
            ford.Level.OpenFord && ford.Level.RestoreWestBank && !ford.Level.RaisedBridge &&
            ui.Get<Button>("UpgradeTerraces").Visibility==Visibility.Collapsed &&
            ui.Get<StackPanel>("Spans").Visibility==Visibility.Collapsed &&
            ui.Get<WrapPanel>("Details").Children.Count==12,"Permanent ford hides the span controls");
        Require(ford.Level.Physical["g00"].Faces.Length==2377 && ford.Level.Physical["g00-shell"].Faces.Length==1086 &&
            ford.Level.Physical["cam"].Faces.Length==466 && ford.Level.Physical["w00"].Faces.Length==901 &&
            ford.Level.Physical["w00-shell"].Faces.Length==668,"Ford collision layers");
        Require(ford.Lighting.Colors.Length==411922 && ford.Lighting.Changed>0 &&
            ui.Preview.Surface(false).Points.Length==12030 && ui.Preview.Surface(false).Faces.Length==9449,
            "Updated surface and regenerated adaptive light");
        Require(next.Areas.Where(a=>a.ShapeKey()!=current.Areas.Single(b=>b.Area==a.Area).ShapeKey())
            .Single().Area=="m01a04","Keep other layouts cached on upgrade");
        var props=ui.Preview.Local.Pieces.Where(m=>m.Member.Leaf=="k00m00" || m.Member.Leaf=="k01m00").ToArray();
        Require(props.Length==2 && props.All(m=>ui.Preview.VisiblePiece(m,true) && !ui.Preview.VisiblePiece(m,false)),
            "Intact bridge on original side only");
        foreach(var layer in ford.Level.Physical.Values){
            for(int i=0;i<layer.Faces.Length;i++)
                Require(ui.Preview.HiddenPanel(layer,i)==(Bin.I(layer.Bytes,140+72*layer.Faces[i].Part)!=0),
                    "Only static partitions visible in the ford");
        }
        Require(Enumerable.Range(0,2377).Where(ford.Level.IsRamp).SequenceEqual(Enumerable.Range(2325,50)),
            "Remap ledge faces after shortening the first bridge partition");
        Control(ui,"Hotspot");FieldSize(ui,1260,780);
        Require((ui.Edited.Cam.Eye-FieldDetail.For(4,false,true)[0].Eye).Length<.01,"Focus the new crossing");
        string currentPath=Path.Combine(root,"ford.mhfield");
        ui.Project.Save(ui.Source,currentPath);
        var savedFord=FieldProject.Read(currentPath);
        Require(savedFord.Digest()==current.Digest() && savedFord.Areas.Single(a=>a.OpenFord).Area=="m01a04",
            "Save and reopen permanent ford");
        Control(ui,"Undo");
        Require(ui.Project.Digest()==next.Digest() && ui.Layout.Lighting.Colors.SequenceEqual(color) &&
            ui.Layout.Level.Physical["g00"].Bytes.SequenceEqual(after.Level.Physical["g00"].Bytes) &&
            ui.Get<StackPanel>("Spans").Visibility==Visibility.Visible,"Undo restores the exact old crossing");
        Control(ui,"Redo");
        Require(ui.Project.Digest()==current.Digest() && ui.Layout.Lighting.Colors.SequenceEqual(ford.Lighting.Colors) &&
            ford.Level.Physical.All(x=>ui.Layout.Level.Physical[x.Key].Bytes.SequenceEqual(x.Value.Bytes)) &&
            ui.Get<StackPanel>("Spans").Visibility==Visibility.Collapsed,"Redo restores all ford layers");
        var controls=Directory.CreateDirectory(Path.Combine(root,"crossing")).FullName;
        foreach(var region in Profile.All){
            var s=Source.Default(region);
            var field=FieldLayout.Open(s,reopened.Areas.Single(a=>a.RaisedBridge));
            foreach(var script in field.Level.Span.Scripts){
                bool east=script.Key.Leaf=="m01a04d-k00";
                var probe=V.Read(script.Value,east?2224:2144);
                Require(Math.Abs(probe.Y-(east?87.99078f:58.94514f))<.005f &&
                    probe.X==(east?1980:910) && probe.Z==(east?-1430:-410),
                    "Camera sample below the bridge "+script.Key.Leaf+" "+region.Region);
            }
            var mesh=field.Level.Models[field.World.Surface.Member.Id];
            VerifyLightBytes(mesh,field.Lighting,mesh.Bytes,field.Lighting.Colors,false);
            File.WriteAllBytes(Path.Combine(controls,region.Region+".mod"),mesh.Bytes);
            Require(field.Lighting.Digest()==after.Lighting.Digest(),"Crossing colour digest "+region.Region);
        }
        Console.WriteLine("Area 04   Crossing, old deck, lighting and entrance upgrade verified");
    }
}
}
