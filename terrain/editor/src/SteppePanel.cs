using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;

namespace Terrain {
sealed partial class Editor {
    readonly Dictionary<string,Project> picks=new Dictionary<string,Project>();
    readonly HashSet<string> omitted=new HashSet<string>();
    readonly HashSet<string> manualPicks=new HashSet<string>();
    readonly Dictionary<string,string> problems=new Dictionary<string,string>();
    Project currentPick;
    bool SteppePanelOpen {get{return UI<Grid>("SteppeDialog").Visibility==Visibility.Visible;}}
    bool ActiveFloor {get{return World!=null && World.Writable && !World.Rules.Reference && World.Ground.Changes>0;}}
    void BindSteppe() {
        Click("Steppe",ShowSteppe);Click("CloseSteppe",HideSteppe);
        Click("ResetPicks",()=>{
            omitted.Clear();picks.Clear();problems.Clear();manualPicks.Clear();
            if(currentPick!=null)manualPicks.Add(currentPick.Id);
            ListFloors();
        });
        Click("ActiveFloor",()=>{CaptureFloor();omitted.Remove(currentPick.Id);ListFloors();});
        Click("LoadFloors",()=>{
            var picker=new OpenFileDialog{Filter="Terrain projects|*.terrain",Title="Choose one project per combat area",Multiselect=true};
            if(picker.ShowDialog(Window)==true)UseProjects(picker.FileNames.Select(Project.Read).ToArray());
        });
        Click("FloorOne",()=>BuildSteppe(false));
        Click("FloorAll",()=>BuildSteppe(true));
        Click("FloorBackup",()=>{
            var ids=FloorSelection().Keys.OrderBy(x=>x).ToArray();
            string dir=Folder("Choose the "+World.Source.Game.Region+" overlay romfs to read. The backup includes m01.arc and all selected area paths.");
            if(dir==null)return;
            string parent=Folder("Choose a backup parent outside the active profile.");
            if(parent==null)return;
            library.Protect(parent);
            MessageBox.Show(Window,Output.Backup(World,dir,parent,ids),"Steppe backup and restoration guide");
        });
    }
    void ApplyFloor() {
        if(World==null || !World.Writable || painting || busy)return;
        if(World.Rules.Reference) {
            ClearFeedback();ShowEdited();Navigate(false);World.Example();Locate();
            Refresh("Applied the reference stroke. Use Original to compare, then Check patch.");
        } else {
            var metrics=World.GradeFloor();
            DisplayFloor(metrics);
        }
        viewport.Focus();
    }
    void DisplayFloor(FloorMetrics metrics) {
        ClearFeedback();ShowEdited();Navigate(false);
        Toggle("Changes").IsChecked=true;LayerState();
        FrameEdits();
        Refresh(string.Format("Checked ground ≤10°   {0:P1} → {1:P1}   ·   Mean edge angle   {2:0.0}° → {3:0.0}°   ·   N finds changes   ·   X compares",
            metrics.Before.Under10/metrics.SurveyArea,metrics.After.Under10/metrics.SurveyArea,metrics.Folds.MeanBefore,metrics.Folds.MeanAfter));
    }
    void ShowSteppe() {
        if(busy || World==null)return;
        if(painting)EndDrag(true);
        currentPick=ActiveFloor?Project.From(World):null;
        if(currentPick!=null && !manualPicks.Contains(currentPick.Id))CaptureFloor();
        Panel("SteppeDialog",true);ListFloors();Button("CloseSteppe").Focus();
    }
    // Opening this panel should carry the visible edit into the pack.
    // Preserve explicit file and preset choices, and never silently replace
    // an invalid free edit by the default floor.
    void CaptureFloor() {
        if(currentPick==null)return;
        var check=CheckResult.Run(World,false);
        string id=currentPick.Id;
        manualPicks.Remove(id);
        picks[id]=currentPick;
        if(check.Ok)problems.Remove(id);else problems[id]=check.Message;
    }
    void HideSteppe(){Panel("SteppeDialog",false);}
    internal Dictionary<string,Project> FloorSelection() {
        return AreaRules.Combat.Where(r=>!omitted.Contains(r.Id)).ToDictionary(r=>r.Id,r=>picks.ContainsKey(r.Id)?picks[r.Id]:null);
    }
    internal void UseProjects(Project[] edits) {
        Bin.Check(edits.Select(p=>p.Id).Distinct().Count()==edits.Length,"Choose just one project per area.");
        foreach(var p in edits) {
            p.Validate();
            Bin.Check(AreaRules.Combat.Any(a=>a.Id==p.Id) && p.Edits.Length>0,"Select a combat area with height edits. Check "+p.Id+".");
            var check=CheckResult.Run(p.Open(SourceData),false);
            Bin.Check(check.Ok,p.Id+"   "+check.Message);
        }
        foreach(var p in edits){picks[p.Id]=p;manualPicks.Add(p.Id);omitted.Remove(p.Id);problems.Remove(p.Id);}
        ListFloors();
    }
    void FloorCount() {
        int count=FloorSelection().Count;
        Text("FloorState",(On("Luma")?"Luma3DS":"Azahar")+"   /   "+count+" areas   ·   "+(count>0?count+1:0)+" ARCs");
        string bad=problems.Keys.OrderBy(x=>x).FirstOrDefault(id=>!omitted.Contains(id));
        Button("FloorBackup").IsEnabled=count>0;
        Button("FloorOne").IsEnabled=Button("FloorAll").IsEnabled=count>0 && bad==null;
        string note="Presets grade the original ground. The checked areas share one m01.arc. Do not stack ZIPs.";
        if(currentPick!=null) {
            string id=currentPick.Id;
            note=omitted.Contains(id)?id+" is unchecked. Its current edit will be excluded.":
                picks.ContainsKey(id) && picks[id].EditSha==currentPick.EditSha?
                "The pack includes the current "+id+" edit. Use preset restores the default row. The checked areas share one m01.arc.":
                "The "+id+" row overrides the viewport. Choose Use current edit to include the visible changes.";
        }
        if(bad!=null)note=bad+" needs review. Use Fit to patch in the editor, choose Use preset or uncheck this row.";
        Text("FloorNote",note);
        UI<TextBlock>("FloorNote").Foreground=ColorOf(bad==null?"#B5C9D7":"#FFC077");
    }
    void ListFloors() {
        var list=UI<StackPanel>("FloorList");
        list.Children.Clear();
        foreach(var rule in AreaRules.Combat) {
            string id=rule.Id;
            Project p;
            picks.TryGetValue(id,out p);
            var bar=new DockPanel{Margin=new Thickness(1,4,1,4)};
            var enabled=new CheckBox{Content="Area "+id.Substring(4),IsChecked=!omitted.Contains(id),Width=109,
                VerticalAlignment=VerticalAlignment.Center,FontWeight=FontWeights.SemiBold,ToolTip="Include "+id+" in the combined ZIP"};
            enabled.Click+=delegate{if(enabled.IsChecked==true)omitted.Remove(id);else omitted.Add(id);FloorCount();};
            DockPanel.SetDock(enabled,Dock.Left);bar.Children.Add(enabled);
            var open=new Button{Content="Preview",Padding=new Thickness(12,3,12,3),MinHeight=25,Tag=id};
            open.Click+=delegate{Run(()=>PreviewFloor(id));};
            DockPanel.SetDock(open,Dock.Right);bar.Children.Add(open);
            if(p!=null) {
                var reset=new Button{Content="Use preset",Margin=new Thickness(0,0,6,0),MinHeight=25,Padding=new Thickness(9,3,9,3)};
                reset.Click+=delegate{picks.Remove(id);problems.Remove(id);manualPicks.Add(id);ListFloors();};
                DockPanel.SetDock(reset,Dock.Right);bar.Children.Add(reset);
            }
            bool current=p!=null && currentPick!=null && p.EditSha==currentPick.EditSha;
            bool invalid=problems.ContainsKey(id);
            var label=new TextBlock{VerticalAlignment=VerticalAlignment.Center,
                Text=p==null?"Flatten floor    ·    "+rule.Sites.Length+" checked sites":
                    (invalid?"Needs review":current?"Current edit":"Snapshot")+"    ·    "+p.Edits.Length+(p.Edits.Length==1?" edit":" edits")+"    ·    "+p.EditSha.Substring(0,8),
                Foreground=ColorOf(invalid?"#FFC077":p==null?"#C1D0DE":"#7DE7C4"),TextTrimming=TextTrimming.CharacterEllipsis};
            label.ToolTip=invalid?problems[id]:p==null?"Smooth adjacent ground triangles and keep protected edges fixed.":p.EditSha;
            bar.Children.Add(label);list.Children.Add(bar);
        }
        Button("ActiveFloor").IsEnabled=ActiveFloor;
        Button("FloorOne").Content="Export "+SourceData.Game.Region;
        FloorCount();
    }
    internal void PreviewFloor(string id) {
        if(!Confirm())return;
        Project pick;
        Scene scene;
        if(picks.TryGetValue(id,out pick))scene=pick.Open(SourceData);
        else {
            var a=SourceData.Areas.SingleOrDefault(x=>x.Id==id);
            Bin.Check(a!=null,"Missing area "+id);
            scene=new Scene(SourceData,a);
            Bin.Check(scene.Writable,scene.Restriction);
            scene.GradeFloor();
        }
        HideSteppe();
        SetScene(scene);search.Clear();ListMaps();
        if(pick==null)DisplayFloor(FloorMetrics.Measure(scene));
        else {FrameEdits();Refresh("Opened the selected snapshot. Use current edit again to include later changes in the pack.");}
    }
    internal void ShowSteppeResult(string path,bool all,bool luma,int count) {
        string platform=luma?"Luma3DS":"Azahar";
        var games=all?Profile.All:new[]{SourceData.Game};
        Text("ExportTitle","Ancestral Steppe   /   "+platform);
        Text("ExportSummary",count+" areas   ·   "+(count+1)+" archives per ZIP   ·   "+count+" editable projects");
        Text("ExportFiles",string.Join("\n",games.Select(p=>p.Region+"   v"+p.Version+"   "+p.Title+"    "+p.Region+"-Steppe-"+platform+".zip")));
        UI<TextBox>("ExportPath").Text=path;
        Panel("ExportDialog",true);Button("CloseExport").Focus();
    }
    async void BuildSteppe(bool all) {
        if(busy || painting)return;
        try {
            var selected=FloorSelection();
            var active=SourceData;
            var libraryCopy=library.Copy();
            bool luma=On("Luma");
            string folder=Folder("Choose a staging parent. A new folder will contain the selected Steppe projects and regional ZIPs.");
            if(folder==null)return;
            libraryCopy.Protect(folder);
            var progress=new Progress<string>(message=>{if(busy)Text("FloorNote",message);});
            busy=true;Window.IsEnabled=false;
            string path=await Task.Run(()=>Output.Steppe(active,libraryCopy,selected,folder,all,luma,progress));
            busy=false;Window.IsEnabled=true;
            HideSteppe();ShowSteppeResult(path,all,luma,selected.Count);
            Text("Status","Staged   "+path);
        } catch(Exception ex) {
            Window.IsEnabled=true;busy=false;ListFloors();Error(ex);
        } finally {busy=false;Window.IsEnabled=true;}
    }
}
}
