using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Markup;
using System.Windows.Threading;
using System.Globalization;
using System.Threading;
using Microsoft.Win32;
using Forms=System.Windows.Forms;

namespace Terrain {
static class Program {
    [STAThread] public static void Main(string[] args) {
        Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
        var app=new Application();
        try {
            var e=new Editor();
            e.Window.Loaded+=delegate {e.Start(args.Length==1?args[0]:null);};
            app.DispatcherUnhandledException+=(sender,ex)=>{e.Error(ex.Exception);ex.Handled=true;};
            app.Run(e.Window);
        }catch(Exception ex){MessageBox.Show(ex.Message,"Terrain Editor");}
    }
}
sealed partial class Editor {
    public Window Window;
    public Source SourceData;
    public Scene World;
    public Renderer View=new Renderer();
    public BrushSettings Brush=new BrushSettings{Radius=365,Rate=180};
    readonly string[] layers={"Ground","Shell","Wall","WallShell","Cam"};
    readonly string[] keys={"g00","g00-shell","w00","w00-shell","cam"};
    HashSet<string> expanded=new HashSet<string>{"m01"};
    bool listing,busy,ready;
    readonly SourceLibrary library=new SourceLibrary();
    readonly Landscape landscape=new Landscape();
    bool painting {get{return landscape.Active;}}
    string project;
    Profile preferred=Profile.All[0];
    ListBox maps;
    Grid viewport;
    Canvas hud;
    TextBox search;
    DispatcherTimer fly=new DispatcherTimer();
    static SolidColorBrush ColorOf(string s){return new SolidColorBrush((Color)ColorConverter.ConvertFromString(s));}
    public T UI<T>(string name) where T:class {return (T)Window.FindName(name);}
    Button Button(string name){return UI<Button>(name);}
    ToggleButton Toggle(string name){return UI<ToggleButton>(name);}
    bool On(string name){return Toggle(name).IsChecked==true;}
    void Text(string name,string value){var t=UI<TextBlock>(name);t.Text=value;t.ToolTip=value;}
    void Click(string name,Action action){UI<ButtonBase>(name).Click+=delegate {Run(action);};}
    void Run(Action action){try{action();}catch(Exception ex){Error(ex);}}
    public void Error(Exception ex) {Text("Status",ex.Message);MessageBox.Show(Window,ex.Message,"Terrain Editor",MessageBoxButton.OK,MessageBoxImage.Warning);}
    public Editor() {
        using(var s=typeof(Editor).Assembly.GetManifestResourceStream("Editor.xaml"))Window=(Window)XamlReader.Load(s);
        Window.Width=Math.Min(Window.Width,SystemParameters.WorkArea.Width-20);
        Window.Height=Math.Min(Window.Height,SystemParameters.WorkArea.Height-36);
        maps=UI<ListBox>("Maps");viewport=UI<Grid>("Viewport");hud=UI<Canvas>("Hud");
        search=UI<TextBox>("Search");search.TextChanged+=delegate{ListMaps();};
        maps.SelectionChanged+=delegate {
            if(listing || maps.SelectedItem==null || busy)return;
            var tag=((ListBoxItem)maps.SelectedItem).Tag;
            if(tag is string) {
                string stage=(string)tag;
                if(!expanded.Remove(stage))expanded.Add(stage);ListMaps();return;
            }
            if(World!=null && World.Area==tag)return;
            if(Confirm())Run(()=>SetScene(new Scene(SourceData,(Area)tag)));
            ListMaps();
        };
        maps.MouseDoubleClick+=(o,e)=>{
            if(busy || World==null || AreaPanel.Id(World.Area.Id)==0)return;
            var row=ItemsControl.ContainerFromElement(maps,e.OriginalSource as DependencyObject) as ListBoxItem;
            if(row!=null && row.Tag==World.Area){e.Handled=true;Run(()=>OpenAreas(null));}
        };
        Click("Open",()=>OpenProject(null));Click("Save",()=>Save(true));
        Click("Undo",()=>History(false));Click("Redo",()=>History(true));
        Click("Browse",Browse);Click("Code",Verify);
        Click("Sources",ShowSources);Click("CloseSources",HideSources);
        Click("CloseExport",HideExport);
        Click("CopyPath",()=>Clipboard.SetText(UI<TextBox>("ExportPath").Text));
        Click("Reveal",()=>{
            string path=UI<TextBox>("ExportPath").Text;
            Bin.Check(Directory.Exists(path),"The export directory is no longer available.");
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo{FileName=path,UseShellExecute=true,Verb="open"});
        });
        Click("Reset",()=>{ClearFeedback();ShowEdited();landscape.ClearSamples(Brush);UpdateTools();World.Reset();Refresh("Reset to original. Undo restores the previous state.");});
        foreach(var profile in Profile.All) {
            Profile p=profile;
            Click(p.Region,()=>{try {SwitchRegion(p);}finally{UpdateGame();}});
        }
        foreach(string key in new[]{"Visual","Textured","Wire","Normals","Ground","Shell","Wall","WallShell","Cam","Ring","Before","Contours","Changes","GradeMap"})
            Click(key,()=>{
                if(key=="Visual" || key=="Textured" || key=="Ground" || key=="Changes")Toggle("GradeMap").IsChecked=false;
                LayerState();Render();
            });
        Click("Azahar",()=>Target(false));Click("Luma",()=>Target(true));
        Click("Focus",()=>{Focus();viewport.Focus();});
        Click("FrameEdits",()=>{FrameEdits();viewport.Focus();});
        Click("Overview",()=>{Overview();viewport.Focus();});
        Click("Top",()=>{Top();viewport.Focus();});
        Click("Navigate",()=>Navigate(On("Navigate")));
        Click("Compare",()=>SetComparison(On("Compare")));
        Click("Cutaway",()=>{Toggle("GradeMap").IsChecked=true;LayerState();Render();viewport.Focus();});
        Click("Fit",ReviewFit);
        Click("Example",ApplyFloor);
        BindSteppe();Click("Fields",OpenFields);Click("Seaway",()=>OpenSeaway(null));Click("Areas",()=>OpenAreas(null));
        Click("Locate",()=>{FindChange();viewport.Focus();});Click("Check",()=>Validate(true));
        Click("Build",()=>Build(false));Click("BuildAll",()=>Build(true));Click("Assets",Assets);Click("Batch",Batch);
        Click("Conflicts",()=>{string dir=Folder("Select the existing overlay's romfs folder for a read-only check.");
            if(dir!=null)MessageBox.Show(Window,Output.Conflict(World,dir),"Overlay check");});
        Click("Backup",()=>{
            string dir=Folder("Select the existing overlay's romfs directory to read.");
            if(dir==null)return;
            string parent=Folder("Choose a backup parent outside the active profile.");
            if(parent!=null){library.Protect(parent);MessageBox.Show(Window,Output.Backup(World,dir,parent),"Backup and restoration guide");}
        });
        Click("Help",ShowHelp);
        MakeTools();BindLighting();BindInput();
        viewport.SizeChanged+=delegate {if(ready)Render();};
        Window.Closing+=(o,e)=>{if(painting)EndDrag(false);if(busy || !Confirm())e.Cancel=true;};
        Window.Closed+=delegate{fly.Stop();paintTimer.Stop();};
        ((Grid)Window.Content).SizeChanged+=(o,e)=>{
            bool small=e.NewSize.Width<1190;
            UI<TextBlock>("BrandCaption").Visibility=small?Visibility.Collapsed:Visibility.Visible;
            Button("Open").Content=small?"Open":"Open project";
            Button("Undo").Content=small?"↶":"↶  Undo";Button("Redo").Content=small?"↷":"↷  Redo";
            Button("Assets").Content=small?"Assets":"Export assets";
            UI<TextBlock>("AreaName").FontSize=small?13:16;
        };
    }
    public void Start(string path) {
        ready=true;
        try {
            if(path!=null && File.Exists(path))OpenProject(path);
            else Load(library.FirstAvailable(preferred));
        }catch(Exception ex) {
            Text("Status",ex.Message);Text("Empty","Select a region and open its RomFS folder to begin.");UpdateGame();Refresh(ex.Message);
        }
    }
    void UpdateGame() {
        var p=SourceData==null?preferred:SourceData.Game;
        foreach(var q in Profile.All)Toggle(q.Region).IsChecked=p==q;
        Text("Game",SourceData==null?p.Label:SourceData.Label);
        Text("TitleId",p.Title);
        Button("Build").Content="Export "+p.Region;
        if(SourceData!=null)UI<TextBlock>("Game").ToolTip=SourceData.Root+"\n"+SourceData.Evidence+"\n"+SourceData.UpdateHash;
    }
    public void Load(Source source) {
        var a=source.Areas.FirstOrDefault(x=>x.Id=="m01a01")??source.Areas.First();
        var next=new Scene(source,a);
        SetScene(next);search.Clear();ListMaps();
    }
    void ListMaps() {
        if(SourceData==null)return;
        listing=true;maps.Items.Clear();string query=search.Text.Trim().ToLowerInvariant();
        Text("Count",SourceData.Areas.Count+" areas");
        foreach(var group in SourceData.Areas.Where(a=>a.Id.Contains(query)).GroupBy(a=>a.Map)) {
            bool show=query!="" || expanded.Contains(group.Key);
            var head=new ListBoxItem{Tag=group.Key,FontWeight=FontWeights.SemiBold,Cursor=Cursors.Hand,
                Content=(show?"⌄   ":"›    ")+group.Key+"      "+(group.Key[0]=='v'?"Village":group.Key=="m13"?"QR / base":group.Count()+" areas")};
            maps.Items.Add(head);
            if(show)foreach(var area in group) {
                var rules=AreaRules.Get(area.Id);
                bool layout=AreaPanel.Id(area.Id)!=0;
                var b=new ListBoxItem{Tag=area,Content="      "+area.Id+(area.QR?"    QR":layout?"    •  Set":rules==null?"":rules.Reference?"    •  Edit":"    •  Floor"),
                    FontSize=12,Cursor=Cursors.Hand,ToolTip=layout?"Double-click for Terrain sets. Align the floor, inspect the collision and export.":rules==null?"View and extract only. Choose an Edit or Floor area to sculpt.":
                        rules.Reference?"Sculpt, save and check patch sites":"Sculpt or flatten the combat floor. Join several areas in Steppe pack."};
                maps.Items.Add(b);
                if(World!=null && World.Area==area)maps.SelectedItem=b;
            }
        }
        listing=false;
    }
    void SetScene(Scene w) {
        HideComparison();
        World=w;SourceData=w.Source;preferred=SourceData.Game;project=null;library.Remember(SourceData);UpdateGame();expanded.Add(w.Area.Map);
        lastChanges=null;locatedChange=null;
        View.Selected=View.Vertex=-1;hover=-1;Toggle("Before").IsChecked=false;framedDistance=-1;
        Toggle("GradeMap").IsChecked=false;
        Toggle("Cutaway").IsChecked=w.Writable && !w.Rules.Reference;
        landscape.ClearSamples(Brush);ClearFeedback();UpdateTools();
        Navigate(!w.Writable);
        Toggle("Visual").IsChecked=w.Surface!=null;
        for(int i=0;i<layers.Length;i++) {
            var b=Toggle(layers[i]);b.IsEnabled=w.Layers.ContainsKey(keys[i]);b.IsChecked=false;
        }
        Text("AreaName",w.Area.Map+"    /    Area "+w.Area.Id.Substring(4)+(w.Area.QR?"    QR":""));
        Text("ArcInfo",string.Join("\n",new[]{w.Area.Shared,w.Area.Visual}.Where(f=>f!=null).Distinct().Select(f=>f.Key)));
        Text("Empty",w.Ground==null && w.Surface==null?"No supported mesh. Raw resources remain available.":"");
        LayerState();
        if(w.Writable) {
            View.Selected=w.AnchorFace;View.Vertex=w.Site;View.Cam.Pivot=w.Center;View.Cam.Distance=2030;View.Cam.Pitch=0.86f;View.Cam.Yaw=3.63f;
            if(!w.Rules.Reference){View.Cam.Distance=1230;View.Cam.Pitch=.72f;}
        } else if(w.Ground!=null || w.Surface!=null)Overview();
        if(w.Notes.Count>0)UI<TextBlock>("ArcInfo").ToolTip=string.Join("\n",w.Notes);
        Refresh(AreaPanel.Id(w.Area.Id)!=0?"Double-click the room or choose Terrain sets to shape the floor and check entrances.":
            w.Writable && !w.Rules.Reference?"Field layout opens a separate grading plan. Flatten floor applies a small brush pass. B compares heights.":
            w.Notes.Count>0?string.Join(" | ",w.Notes):w.Writable?
            (Brush.Clip?"Patch assist limits new edits to the mint points. Choose Free sculpt to work elsewhere.":
            "Hold left to raise, right to lower. Space switches to camera controls. H toggles the height colors."):
            "View only. Open an Edit or Floor area to sculpt. Drag left to orbit, right to look around.");
    }
    void Target(bool luma){
        Toggle("Luma").IsChecked=luma;Toggle("Azahar").IsChecked=!luma;
        Text("Status","Export target   "+(luma?"Luma3DS":"Azahar")+"   ·   Staged files only. Nothing is installed.");
    }
    void Refresh(string status) {
        bool has=World!=null,edit=has && World.Writable;
        Button("Undo").IsEnabled=edit && World.Undo.Count>0;
        Button("Redo").IsEnabled=edit && World.Redo.Count>0;
        Button("Fit").IsEnabled=edit && World.Ground.Changes>0;
        Button("FrameEdits").IsEnabled=Button("Fit").IsEnabled;
        Toggle("Compare").IsEnabled=Button("Fit").IsEnabled;
        if(Comparing && !Button("Fit").IsEnabled)SetComparison(false);
        foreach(string name in new[]{"Save","Example","Locate","Reset","Check","Build","BuildAll","Backup"})Button(name).IsEnabled=edit;
        bool combat=edit && !World.Rules.Reference;
        Button("Example").Content=combat?"Flatten floor":"Apply  +30";
        Button("Example").ToolTip=combat?"Grade connected ground while limiting new folds between faces. Undo or reset existing strokes first.":
            "Replace current height edits with the reversible reference sample.";
        Button("Example").IsEnabled=edit && (!combat || World.Ground.Changes==0);
        bool review=combat && World.Ground.Changes>0;
        Button("Locate").Content=review?"Next change":combat?"Find floor":"Find test site";
        Button("Locate").ToolTip=review?"Cycle through the changed ground, starting with broad slope improvements. Press N.":
            edit?"Frame the local ground vertex "+World.Site:null;
        Button("Areas").IsEnabled=has;Button("Seaway").IsEnabled=has;Button("Steppe").IsEnabled=has;Button("Fields").IsEnabled=has;
        foreach(string name in new[]{"Focus","Overview","Top","Assets","Conflicts","Batch","Code"})Button(name).IsEnabled=has;
        UI<UniformGrid>("Tools").IsEnabled=edit;
        UI<UniformGrid>("StrokeMode").IsEnabled=edit;
        UI<DockPanel>("SampleControls").IsEnabled=edit;
        Toggle("Assist").IsEnabled=edit;
        Toggle("Free").IsEnabled=edit;
        Toggle("Ring").IsEnabled=edit;
        Toggle("Snap").IsEnabled=edit;
        Toggle("Navigate").IsEnabled=has;
        Toggle("GradeMap").IsEnabled=has && World.Ground!=null;
        Toggle("Cutaway").IsEnabled=combat;
        UpdateModeHint();
        UI<StackPanel>("Settings").IsEnabled=edit;
        View.BaseLight=false;
        Lights.Show(edit?World.Surface.Lighting:null,edit?World.Light:LightOptions.Off,edit,"Select an editable area.");
        Text("Status",status);
        Text("Stats",!has?"No data":string.Format("{0:N0} MOD  /  {1:N0} SBC faces",World.Surface==null?0:World.Surface.Faces.Length,World.Ground==null?0:World.Ground.Faces.Length));
        Text("Validation",!has?"Select a game source":!edit?World.Restriction:
            string.Format("Offline   ·   {0} model vertices   /   {1} ground   /   {2} shell changed",World.Surface.Changes,World.Ground.Changes,World.Shell.Changes));
        Window.Title="Terrain Editor "+FlightExport.Revision+"   •   "+(has?World.Area.Id+"   "+SourceData.Label:"MH4G / MH4U")+(has && World.Dirty?"   *":"");
        Render();
    }
    bool Validate(bool details) {
        var r=CheckResult.Run(World);Text("Validation",r.Message);
        Text("Status",r.Ok?"Candidate only. Ground and shell indices and cam overlap corners checked. Test movement in game.":"Export blocked. You can save the project, adjust the brush or undo.");
        if(details || !r.Ok)MessageBox.Show(Window,r.Message+(r.Ok?string.Format(
            "\n\nGround   {0} vertices, {1} faces\nShell   {2} vertices, {3} faces\nModel   {4} vertices\nMax model change error   {5:0.000}\nMax shell change error   {6:0.000}\nCam corner samples   {7} ground, {8} shell, {9} model{10}\n\nThe cam mesh and props are unchanged. Existing intersections can shift. Test movement and clearance in game.",
            r.ModifiedGround,r.GroundFaces,r.ModifiedShell,r.ShellFaces,r.ModifiedModel,r.Model.MaxDeltaError,r.Shell.MaxDeltaError,
            r.GroundCam.Samples,r.ShellCam.Samples,r.ModelCam.Samples,World.Rules.Reference?"":
            "\nStacked surface corners   "+r.GroundOrderCorners+" ground, "+r.ShellOrderCorners+" shell"):""),"Offline validation");
        return r.Ok;
    }
    void History(bool redo){
        if(World==null || !World.Writable)return;
        if((redo?World.Redo:World.Undo).Count==0){Text("Status",redo?"Nothing to redo.":"Nothing to undo.");return;}
        ClearFeedback();World.History(redo);ShowEdited();
        Refresh(redo?"Redid one edit.":"Undid one edit.");
    }
    bool Confirm() {
        if(World==null || !World.Dirty)return true;
        var result=MessageBox.Show(Window,"Save changes to this terrain project first?","Unsaved edits",MessageBoxButton.YesNoCancel);
        return result==MessageBoxResult.No || (result==MessageBoxResult.Yes && Save(false));
    }
    string Folder(string prompt) {
        using(var dialog=new Forms.FolderBrowserDialog{Description=prompt,ShowNewFolderButton=true})return dialog.ShowDialog()==Forms.DialogResult.OK?dialog.SelectedPath:null;
    }
    void Browse() {
        string dir=Folder("Select the RomFS, data, dump root or unencrypted title folder.");
        if(dir!=null)ActivateSource(Source.Open(dir,Source.Identify(dir,preferred),null));
    }
    void Verify() {
        var dialog=new OpenFileDialog{Title="Match the decompressed update code by SHA-256"};
        if(dialog.ShowDialog(Window)!=true)return;
        SourceData.SelectCode(dialog.FileName);UpdateGame();Refresh("Verified update code SHA-256.");
    }
    bool Save(bool choose) {
        if(World==null||!World.Writable)return false;
        if(project==null||choose) {
            var d=new SaveFileDialog{FileName=World.Area.Id,DefaultExt=".terrain",Filter="Terrain project|*.terrain",OverwritePrompt=true};
            if(d.ShowDialog(Window)!=true)return false;project=d.FileName;
        }
        library.Protect(project);Project.Save(World,project);Refresh("Saved   "+project);return true;
    }
    internal void OpenProject(string path) {
        if(path==null) {
            var d=new OpenFileDialog{Filter="Terrain projects|*.terrain;*.mhfield;*.mhice;*.mhset|Terrain set|*.mhset|Frozen Seaway|*.mhice|Terrain project|*.terrain|Field layout|*.mhfield"};
            if(d.ShowDialog(Window)!=true)return;path=d.FileName;
        }
        if(String.Equals(Path.GetExtension(path),".mhset",StringComparison.OrdinalIgnoreCase)){
            OpenAreas(AreaPlan.Read(path));return;
        }
        if(String.Equals(Path.GetExtension(path),".mhice",StringComparison.OrdinalIgnoreCase)){
            OpenSeaway(SeawayPlan.Read(path));return;
        }
        if(String.Equals(Path.GetExtension(path),".mhfield",StringComparison.OrdinalIgnoreCase)){
            OpenFields(FieldProject.Read(path));return;
        }
        if(!Confirm())return;
        var data=Project.Read(path);var p=data.Validate();
        Source src=SourceData!=null && World.Writable?SourceData:library.FirstAvailable(p);
        string directory=Path.GetDirectoryName(Path.GetFullPath(path));
        bool staged=File.Exists(Path.Combine(directory,"regions.json")) || File.Exists(Path.Combine(directory,"manifest.json")) ||
            File.Exists(Path.Combine(directory,"..","steppe.json"));
        SetScene(data.Open(src));project=data.Schema==3 && !staged?path:null;search.Clear();ListMaps();FrameEdits();
        Refresh((project==null?"Opened a reference project. Save a new portable copy.   ":"Opened   ")+path);
    }
    void Assets() {
        string folder=Folder("Choose an export parent for original resources, meshes and metadata.");
        if(folder!=null){library.Protect(folder);Text("Status","Exported   "+Interchange.Export(World,folder));}
    }
    async void Batch() {
        string parent=Folder("Extract all original stage resources to a new folder. Allow 1 GB of free space.");
        if(parent==null)return;
        busy=true;Window.IsEnabled=false;Text("Status","Extracting stage resources…");
        try {
            library.Protect(parent);
            var src=SourceData;
            var result=await System.Threading.Tasks.Task.Run(()=>Interchange.Batch(src,parent));
            Text("Status","Extracted   "+result);
        } catch(Exception ex){Error(ex);}finally{busy=false;Window.IsEnabled=true;}
    }
}
}
