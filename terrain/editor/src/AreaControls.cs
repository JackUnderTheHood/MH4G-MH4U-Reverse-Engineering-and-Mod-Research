using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace Terrain {
sealed partial class AreaPanel {
    static string Notes(int code){
        if(code==503)return "Two level arenas share a continuous vine wall. Follow the original stone path to 08.";
        if(code==505)return "Halve the bank footprint. Keep the local drops and the broken stone texture above the new flat floor.";
        if(code==403)return "Clear the two middle rises. Keep the outer banks and drop routes.";
        if(code==409)return "Raise the hollow to the entry plateau. The low ledge can be toggled separately.";
        if(code>=1700)switch(code%100){
            case 2:return "Level the interior and align the outer sand, ruins and plants. Keep the rim dunes.";
            case 3:return "Flatten the coast. Keep each version’s original jumping edges.";
            case 4:return "Level the mine and cave landing. Keep the upper shelf and the native climb heights.";
            case 5:return "Reduce the main slope by 71%. Keep the lips, rock groups and animated sand.";
            case 7:return "Use unbroken day 07 as the reference. Compare with the day cover or the original night pit.";
            case 10:return "Widen the low ground by moving both rims outward. Keep the original heights.";
        }
        switch(code%100){
            case 1:return "Level the foot of the climb. Keep the original climbing heights.";
            case 2:return "Match the dry inlet to both stone banks. Keep the outer lava.";
            case 3:return "Keep the short lips by both exits. Flatten the main floor.";
            case 4:return "Level the lower floor only. Keep the upper paths and web.";
            case 5:return "Flatten the web surface. Retain the web material and openings.";
            case 6:return code==1506?"Lighting only. Keep the original terrain, routes and placements.":"Level the combat floor. Retain the higher approach.";
            case 7:return "Lower the near step. Keep the far step and the drop rims.";
            case 8:return code==1508?"Keep both lower steps and the high climb. Lift dark rock without brightening lava.":"Keep both steps below the climb. Use the natural cave brightness.";
            default:return code==1509?"Keep the large rock and the hot patch. Level the dry bed.":"Merge the first shore step with the channel. Keep the rear stone ledges.";
        }
    }
    static readonly string[] sliders={"Trim","Power","Shade","Detail","Exposure","Lift"};
    void BindAdjustments(){
        Click("Reset",()=>Edit("Reset"));
        foreach(var k in new[]{"Auto","Step","Still"})Click(k,()=>Edit(k));
        foreach(var k in sliders){
            var slider=Find<Slider>(k);
            slider.ValueChanged+=delegate{
                Label(k+"Value",ShowValue(k));
                if(syncing || busy || Current==null || slider.IsMouseCaptureWithin || Mouse.LeftButton==MouseButtonState.Pressed)return;
                Edit(k);
            };
            slider.LostMouseCapture+=delegate{if(!syncing && !busy && Current!=null)Edit(k);};
            slider.PreviewMouseLeftButtonUp+=delegate{
                Window.Dispatcher.BeginInvoke(new Action(()=>{if(!syncing && !busy && Current!=null)Edit(k);}));
            };
        }
    }
    string ShowValue(string k){
        int value=Read(k);
        if(k=="Power" || k=="Shade" || k=="Detail")return value+"%";
        return (value>0?"+":"")+value;
    }
    static int PairCode(int code){
        return code<1700 || code==1807?0:code<1800?code+100:code-100;
    }
    void AdjustmentState(){
        Label("Notes",Notes(Code));
        Visible("MountStats",Code==503 || Code==505);
        Visible("Pass",Code==503);
        Visible("Link",PairCode(Code)>0);Visible("Pair",Code>=1700);
        Find<Button>("Pair").Content=Code==1807?(DayReference?"Night pit":"Day 07"):Code<1800?"Go to night":"Go to day";
        Visible("Adjust",AreaChoice.CanTrim(Code));Visible("Step",AreaChoice.CanStep(Code));
        Visible("Still",AreaFit.HasFlow(Code));Visible("LiftRow",Code==1508);
        var trim=Find<Slider>("Trim");
        trim.Minimum=AreaChoice.MinTrim(Code);trim.Maximum=AreaChoice.MaxTrim(Code);
        Check("Step",Choice.Step);Check("Still",Choice.Still);
        var light=LightOptions.Read(Choice.Light);
        Check("Auto",light.Enabled);
        foreach(var k in sliders){
            var slider=Find<Slider>(k);
            slider.Value=k=="Trim"?Choice.Trim:k=="Lift"?Choice.Lift:k=="Detail"?Choice.Detail:k=="Power"?light.Strength:k=="Shade"?light.Shade:light.Exposure;
            Label(k+"Value",ShowValue(k));
            slider.IsEnabled=k=="Trim" || k=="Lift" || light.Enabled;
        }
        if(Current==null)return;
        var a=Current.Fit;
        Label("FlightY",Choice.Include?FlightText:"Excluded from this export");
        Find<TextBlock>("FlightY").ToolTip="Shared high-transfer plane for this area. Some departure actions add their own offset. The optional IPS is calculated again at export.";
        var rocks=Find<TextBlock>("QuestRocks");
        rocks.Visibility=Choice.Include && questRocks.Length>0?Visibility.Visible:Visibility.Collapsed;
        if(rocks.Visibility==Visibility.Visible){
            rocks.Text="Quest rocks   /   "+questRocks.Length+" records";
            rocks.ToolTip="Original and edited height above ground. Negative values preserve burial.\n"+
                String.Join("\n",questRocks.Select(p=>String.Format("{0}   Y {1:0.00} → {2:0.00}    offset {3:+0.00;-0.00;0} → {4:+0.00;-0.00;0}",
                    p.Record.File.Leaf,p.Record.Point.Y,p.Result.Y,p.Record.Point.Y-p.OldY,p.Result.Y-p.NewY)))+
                "\nVisibility depends on the quest phase.";
        }
        if(a.Footprint!=null){
            var m=a.Footprint;
            Label("Footprint",m.Text(a.Number));
            var share=Find<ProgressBar>("Share");
            share.Value=100*(Code==503?m.Lower/(m.Upper+m.Lower):m.Upper/m.OldUpper);
            share.ToolTip=Code==503?"Projected combat floor inside the three ground entrances. Excludes the isolated mine and the west crawl path.":
                "Projected main step bank, excluding the east approach and rear passage.";
            var wall=Find<Button>("Wall");
            wall.Content=Code==503?"Vines":"Steps";
            wall.ToolTip=Code==503?"Inspect the full ridge, west end, bend, east end and crest   3 / Shift+3":"Cycle the west and east step edges   3";
        }
        Label("Stats",String.Format("Floor   {0:F1}      •      {1} vertices moved\n{2} routes    {3} sites    {4} shifted\n{5} RGB    {6} blend    {7} scenery",
            a.Datum,a.Ground.Changes,a.Routes.Count,a.Items.Length,a.Items.Count(g=>g.Changed),
            a.Painted,a.PairedPaint,a.Ambient.Static));
        if(a.Footprint!=null)Label("Stats",String.Format("Floor   {0:F1}    •    {1} {2}\n{3} routes    {4} sites    {5} shifted\n{6} RGB    {7} on rock edges",
            a.Datum,a.Kept+a.Climbs,Code==503?"climb columns":"edge columns",a.Routes.Count,a.Items.Length,
            a.Items.Count(g=>g.Changed),a.Painted,a.Ambient.Edge+a.Ambient.Static));
        Find<Button>("Ledge").IsEnabled=Current.Ledges.Length>0;
        Find<Button>("Item").IsEnabled=a.Items.Length>0;
    }
    internal void Edit(string key,int? overrideTrim=null){
        if(busy || syncing || Current==null)return;
        var next=Plan.Copy();
        foreach(var c in next.Rooms.Where(r=>r.Code==Code || (On("Link") && r.Code==PairCode(Code)))){
            if(key=="Reset"){
                var pristine=AreaChoice.Default(c.Code);
                pristine.Include=c.Include;
                next.Rooms[Array.IndexOf(next.Rooms,c)]=pristine;
            }else if(key=="Step")c.Step=On("Step");
            else if(key=="Still")c.Still=On("Still");
            else if(key=="Detail")c.Detail=Read(key);
            else if(key=="Lift")c.Lift=Read(key);
            else if(key=="Trim")c.Trim=overrideTrim??Read(key);
            else{
                int index=key=="Auto"?1:key=="Power"?2:key=="Exposure"?3:4;
                c.Light[index]=key=="Auto"?(On(key)?1:0):Read(key);
            }
        }
        if(next.Digest()!=Plan.Digest())Change(next,Code);
    }
}
}
