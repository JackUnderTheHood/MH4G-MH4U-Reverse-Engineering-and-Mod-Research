using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Reflection;
using System.Threading;
using System.Windows;
using System.Windows.Threading;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;

// The host is compiled without any reference to the editor. Only the executable
// extracted from the distribution is loaded, in a fresh Framework 4.x process.
static class PortableCheck {
    static void Flip(Window window,string name) {
        var toggle=(ToggleButton)window.FindName(name);
        toggle.IsChecked=toggle.IsChecked!=true;
        toggle.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
    }
    static void CheckSet(Assembly asm,dynamic editor,string recipe){
        SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
        const BindingFlags hidden=BindingFlags.NonPublic;
        dynamic set=asm.GetType("Terrain.AreaPlan",true)
            .GetMethod("Read",hidden|BindingFlags.Static).Invoke(null,new object[]{recipe});
        dynamic area=Activator.CreateInstance(asm.GetType("Terrain.AreaPanel",true),
            hidden|BindingFlags.Instance,null,new object[]{editor,set},null);
        Window w=area.Window;
        var frame=(Grid)w.Content;
        int[] ids=set.Selected();
        if(ids.Contains(1707) || ids.Contains(1702) && !ids.Contains(1807))throw new Exception("Day 07 protection");
        int[] focus=ids.Contains(503)?(ids.Length==2?new[]{503,505}:new[]{503,505,1702,1807,403,409,1506,1508,209,1804}):ids.Length==30?new[]{1702,1807,403,409,1506,1508,209,1804}:new[]{1702,1807};
        foreach(int code in focus){
            area.Select(code);
            var start=DateTime.UtcNow;
            while(area.Working){
                if((DateTime.UtcNow-start).TotalSeconds>60)throw new TimeoutException("Portable area");
                var pump=new DispatcherFrame();
                Dispatcher.CurrentDispatcher.BeginInvoke(DispatcherPriority.ContextIdle,new Action(()=>pump.Continue=false));
                Dispatcher.PushFrame(pump);Thread.Sleep(10);
            }
            if(code==1807)area.Pair();
            else{
                ((CheckBox)w.FindName("LightCompare")).IsChecked=true;
                area.Display("LightCompare");
            }
            frame.Measure(new Size(1280,856));frame.Arrange(new Rect(0,0,1280,856));frame.UpdateLayout();
            area.Render(720,540);
            var note=((TextBlock)w.FindName("FlightY")).Text;
            if(!note.StartsWith("Flight Y") || (code==503 && ids.Length==32 && set.Choice(503).Trim==0 && !note.Contains("13819")))
                throw new Exception("Missing flight preview for "+code);
            if(area.Current==null || area.Current.Fit.Code!=code || area.View.Bitmap.PixelWidth!=720 ||
               area.Plan.Digest()!=set.Digest() || area.Current.Fit.Physical.Count!=5)
                throw new Exception("Portable terrain set");
            if(code==1807 && (((Image)w.FindName("Stock")).Source==null ||
                ((Button)w.FindName("Pair")).Content.ToString()!="Night pit"))
                throw new Exception("Missing daytime reference");
            if(code!=1807 && (((Image)w.FindName("Stock")).Source==null ||
               area.Current.Fit.Painted<50 || ((CheckBox)w.FindName("LightCompare")).IsChecked!=true))
                throw new Exception("Missing lighting comparison "+code);
            Console.WriteLine("Room   {0}   720 x 540   5 collision layers",code);
        }
        w.Close();

    }
    [STAThread] static int Main(string[] args) {
        try {
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            var app=new Application();
            Directory.SetCurrentDirectory(args[0]);
            var asm=Assembly.LoadFrom(Path.GetFullPath("TerrainEditor.exe"));
            if(!string.Equals(Path.GetFullPath("TerrainEditor.exe"),asm.Location,StringComparison.OrdinalIgnoreCase))
                throw new Exception("The wrong binary was loaded");
            if(asm.GetName().Version.ToString()!="0.12.2.0")throw new Exception("Unexpected editor revision");
            if(args.Length==2){
                dynamic standalone=Activator.CreateInstance(asm.GetType("Terrain.Editor",true));
                var japanese=((Array)asm.GetType("Terrain.Profile",true).GetField("All").GetValue(null)).GetValue(0);
                dynamic input=asm.GetType("Terrain.Source",true).GetMethod("Default").Invoke(null,new[]{japanese});
                standalone.Load(input);
                CheckSet(asm,(object)standalone,args[1]);
                standalone.Window.Close();
                if(Directory.GetFileSystemEntries(".").Length!=2)throw new Exception("Unexpected portable files");
                Console.WriteLine("PASS   "+asm.GetName().Version+"   "+asm.Location);
                return 0;
            }
            // Reproduce a non-declaration reflection cache in a clean CLR.
            // Earlier builds could reject a valid file after touching Strength.
            var type=asm.GetType("Terrain.FieldChoice",true);
            var first=type.GetField("Strength");
            var next=type.GetField("Marks");
            var kind=asm.GetType("Terrain.FieldMark",true).GetField("Kind");
            if(first==null || next==null || kind==null)throw new Exception("Plan schema");
            var project=asm.GetType("Terrain.FieldProject",true).GetMethod("Read").Invoke(null,new object[]{args[3]});
            GC.KeepAlive(first);GC.KeepAlive(next);GC.KeepAlive(kind);
            Console.WriteLine("Plan   Reopened after named member lookup");
            dynamic editor=Activator.CreateInstance(asm.GetType("Terrain.Editor",true));
            editor.Start(args[1]);
            Window window=editor.Window;
            if(editor.World==null || !editor.World.Writable || !editor.World.Source.Verified || editor.World.Ground.Changes!=4)
                throw new Exception("Cannot load the portable project. "+((TextBlock)window.FindName("Status")).Text);
            var grid=(Grid)window.Content;
            grid.Measure(new Size(1366,740));
            grid.Arrange(new Rect(0,0,1366,740));
            grid.UpdateLayout();
            foreach(var region in new[]{"JPN","USA","EUR","JPN"}) {
                var button=(ToggleButton)window.FindName(region);
                button.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                editor.Render();
                var w=editor.World;
                float y=w.Ground.Points[410].Y;
                if(w.Source.Game.Region!=region || !w.Source.Verified || w.Surface.Changes!=23 ||
                    w.Shell.Changes!=2 || Math.Abs(y+175.770065)>0.001 || editor.View.Bitmap.PixelWidth<500)
                    throw new Exception("Portable preview failed for "+region);
                Console.WriteLine("{0}  {1}  Y {2}  {3} x {4}",region,w.Source.Game.Title,y,
                    editor.View.Bitmap.PixelWidth,editor.View.Bitmap.PixelHeight);
            }
            var panelRoot=(FrameworkElement)((ContentControl)window.FindName("LightingPanel")).Content;
            var automatic=(CheckBox)panelRoot.FindName("AutoLight");
            bool original=automatic.IsChecked==true;
            for(int cycle=0;cycle<2;cycle++){
                automatic.IsChecked=automatic.IsChecked!=true;
                automatic.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                bool applied=editor.World.Surface.Lighting.Changed>0;
                if(applied!=(automatic.IsChecked==true))throw new Exception("Portable automatic light toggle");
            }
            ((Button)window.FindName("Undo")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            ((Button)window.FindName("Undo")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            if(editor.World.Dirty || (automatic.IsChecked==true)!=original)throw new Exception("Light history failed");
            Console.WriteLine("Lighting   Portable controls, adjustment and undo verified");
            editor.OpenProject(args[2]);
            ((Button)window.FindName("Top")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            Flip(window,"GradeMap");Flip(window,"Compare");
            ((Button)window.FindName("Locate")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            Grid layer=(Grid)window.FindName("CompareLayer");
            foreach(var region in new[]{"JPN","USA","EUR","JPN"}) {
                Flip(window,region);editor.Render();
                var w=editor.World;
                var view=editor.View;
                if(!w.Writable || w.Area.Id!="m01a07" || w.Source.Game.Region!=region || !w.Source.Verified ||
                    w.Ground.Changes!=104 || w.Surface.Changes!=155 || w.Shell.Changes!=0 ||
                    !view.Grades || !view.FrontFloors || view.Selected!=669 ||
                    Math.Abs((double)view.LowArea/view.GradeArea-.334343)>.0001 ||
                    layer.Visibility!=Visibility.Visible || ((Image)window.FindName("StockFrame")).Source==null)
                    throw new Exception("Portable combat floor comparison failed for "+region);
                Console.WriteLine("{0}   Area 07   {1:P2}   face {2}",region,view.LowArea/view.GradeArea,view.Selected);
            }
            foreach(int face in new[]{1036,656,1107}) {
                ((Button)window.FindName("Locate")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                if(editor.View.Selected!=face)throw new Exception("Area 07 review sequence changed");
            }
            Console.WriteLine("Area 07   Verified faces 1036 and 1107 on the connected floor");
            Flip(window,"Compare");
            ((Button)window.FindName("Steppe")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            if(((StackPanel)window.FindName("FloorList")).Children.Count!=7 ||
                !((TextBlock)window.FindName("FloorNote")).Text.Contains("includes the current"))
                throw new Exception("The pack did not capture the current edit");
            ((Button)window.FindName("CloseSteppe")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            var layout=asm.GetType("Terrain.FieldLayout",true);
            dynamic panel=Activator.CreateInstance(asm.GetType("Terrain.FieldPanel",true),new object[]{editor,project});
            Window fields=panel.Window;
            var host=(Grid)fields.Content;
            foreach(dynamic row in panel.Project.Areas){
                if(!row.Include)continue;
                panel.Choice=row;
                dynamic opened=layout.GetMethod("Open").Invoke(null,new object[]{editor.SourceData,row,null});
                if(panel.Project.Format=="MH4T/field/2" && row.Light.Enabled && (opened.Lighting==null || opened.Lighting.Changed==0))
                    throw new Exception("Portable per-room lighting "+row.Area);
                panel.ShowLayout(opened,true);
                host.Measure(new Size(1152,706));
                host.Arrange(new Rect(0,0,1152,706));host.UpdateLayout();panel.Paint();
                if(panel.Edited.Bitmap.PixelWidth<560 || panel.Stats.After<=panel.Stats.Before)
                    throw new Exception("No graded field in the packaged desktop application.");
                if(row.Area=="m01a04" && !panel.Project.IsTerrace && panel.Stats.South.ConnectedAfter<=panel.Stats.South.ConnectedBefore*3)
                    throw new Exception("South floor failed.");
                if(panel.Project.IsTerrace){
                    if(opened.Gathering==null || opened.Gathering.Changed==0)
                        throw new Exception("Missing terrace items.");
                    bool raised=panel.Project.Revision=="0.8.1";
                    bool jump=raised || panel.Project.Revision=="0.7.8";
                    bool aligned=jump || panel.Project.Revision=="0.7.7";
                    bool latest=aligned || panel.Project.Revision=="0.7.6";
                    if(opened.Level!=null && (!opened.Level.Terraced || opened.Level.Physical.Count!=5 ||
                        row.Area=="m01a07" && (opened.Route || opened.Level.Floor.Faces.Length!=(latest?976:944))))
                        throw new Exception("Missing coordinated terrace data in "+row.Area);
                    if(latest && opened.Level!=null && (row.Area=="m01a04" || row.Area=="m01a07" || row.Area=="m01a08")){
                        int count=row.Area=="m01a04"?(raised?2553:jump?2576:2443):row.Area=="m01a07"?1324:983;
                        int shell=row.Area=="m01a04"?(raised?1230:jump?1195:1112):row.Area=="m01a07"?(aligned?506:474):367;
                        if(opened.Level.RaisedBridge!=(raised && row.Area=="m01a04") || opened.Level.BridgeAndShade!=jump || !opened.Level.Trail || opened.Level.AlignBanks!=(aligned && row.Area=="m01a07") || opened.Level.Physical["g00"].Faces.Length!=count ||
                           opened.Level.Physical["g00-shell"].Faces.Length!=shell)
                            throw new Exception("Missing Area 02 ledge support in "+row.Area);
                        if(raised && row.Area=="m01a04"){
                            if(opened.Level.Span==null || opened.Level.Span.Scripts.Count!=2 ||
                                opened.Level.Physical["w00"].Faces.Length!=1199 ||
                                opened.Level.Physical["w00-shell"].Faces.Length!=866 ||
                                ((StackPanel)fields.FindName("Spans")).Visibility!=Visibility.Visible)
                                throw new Exception("Portable bridge switches and wall groups");
                            Console.WriteLine("Area 04   Two bridge controllers and paired walls");
                        }
                        Console.WriteLine("Curved ledges   {0}   primary {1}   alternate {2}",row.Area,count,shell);
                    }
                    if(row.Area=="m01a09" && opened.Level!=null &&
                        (opened.Gathering.Sites.Count!=15 || opened.Gathering.Changed!=1 ||
                         opened.Level.Physical["g00-shell"].Faces.Length!=774))
                        throw new Exception("Missing protected nest and clearing.");
                }else if(panel.Project.Revision=="0.6.0"){
                    if(opened.Gathering==null || opened.Gathering.Changed==0)
                        throw new Exception("Incomplete item synchronization.");
                    if(row.Area=="m01a07" && opened.Level!=null && (opened.Route || opened.Level.Floor.Faces.Length!=860))
                        throw new Exception("No single Area 07 floor.");
                }else if(opened.Level!=null || opened.Gathering!=null || (row.Area=="m01a07" && row.Route && opened.Bank.Faces.Length!=280))
                    throw new Exception("Legacy plan changed.");
                Console.WriteLine("Field   {0}   low slope {1:F2}%   {2} arrivals",row.Area,panel.Stats.After,panel.Stats.Landings);
            }
            Flip(fields,"Split");
            if(((Image)fields.FindName("Before")).Clip==null || editor.World.Ground.Changes!=104)
                throw new Exception("Field comparison interfered with the old project.");
            fields.Close();
            if(args.Length>=5){
                dynamic frozen=asm.GetType("Terrain.SeawayPlan",true).GetMethod("Read").Invoke(null,new object[]{args[4]});
                dynamic ice=Activator.CreateInstance(asm.GetType("Terrain.SeawayPanel",true),new object[]{editor,frozen});
                Window w=ice.Window;
                var frame=(Grid)w.Content;
                foreach(int n in new[]{3,9}){
                    dynamic room=Activator.CreateInstance(asm.GetType("Terrain.SeawayRoom",true),new object[]{editor.SourceData,n});
                    ice.Show(room);
                    frame.Measure(new Size(1280,856));frame.Arrange(new Rect(0,0,1280,856));frame.UpdateLayout();
                    ice.Approach(n==3?9:3,true);
                    if(n==3)Flip(w,"Split");
                    ice.Render(720,540);
                    if(ice.View.Bitmap.PixelWidth!=720 || ice.Comparison==null || !ice.Comparison.Before ||
                        !room.Model.Lighting.Options.Enabled || room.Model.Lighting.Changed<1000 || ice.Plan.Digest()!=frozen.Digest())
                        throw new Exception("Seaway field comparison");
                    Console.WriteLine("Seaway   0{0}   floor {1:F3}   ledge pairs {2}",n,room.Datum,room.Pairs.Count);
                }
                ((Button)w.FindName("Follow")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
                if(ice.Room.Number!=3 || ((Button)w.FindName("Follow")).Visibility!=Visibility.Visible)
                    throw new Exception("Cross-room selection");
                w.Close();
            }
            if(args.Length>=6)CheckSet(asm,(object)editor,args[5]);
            window.Close();
            if(Directory.GetFileSystemEntries(".").Length!=2)
                throw new Exception("Unexpected files in portable directory");
            Console.WriteLine("PASS   "+asm.GetName().Version+"   "+asm.Location);
            return 0;
        } catch(Exception ex) {Console.Error.WriteLine(ex);return 1;}
    }
}
