using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Markup;

namespace Terrain {
// One panel for a brush project and for an individual room in a field plan.
// The base preview is intentionally separate from the saved on/off switch.
sealed class LightPanel {
    readonly FrameworkElement root;
    readonly CheckBox enabled;
    readonly Slider strength,exposure,shade;
    readonly ToggleButton compare,tune;
    bool updating,dragging,recorded;
    public T Get<T>(string name) where T:class{return (T)root.FindName(name);}
    public LightPanel(ContentControl host,Action<LightOptions,bool> change,Action<bool> preview){
        using(var s=typeof(LightPanel).Assembly.GetManifestResourceStream("Lighting.xaml"))
            root=(FrameworkElement)XamlReader.Load(s);
        host.Content=root;
        enabled=Get<CheckBox>("AutoLight");compare=Get<ToggleButton>("BaseLight");tune=Get<ToggleButton>("TuneLight");
        strength=Get<Slider>("LightStrength");exposure=Get<Slider>("LightExposure");shade=Get<Slider>("LightShade");
        tune.Click+=delegate{Expand();if(tune.IsChecked==true)root.BringIntoView();};
        compare.Click+=delegate{
            bool before=compare.IsChecked==true;
            compare.Content=before?"Show adapted lighting":"Preview base lighting";
            preview(before);
        };
        enabled.Click+=delegate{change(Value(),true);};
        Get<Button>("ResetLight").Click+=delegate{change(LightOptions.Default,true);};
        foreach(var slider in new[]{strength,exposure,shade}){
            slider.PreviewMouseLeftButtonDown+=delegate{dragging=true;recorded=false;};
            slider.PreviewMouseLeftButtonUp+=delegate{dragging=recorded=false;};
            slider.LostMouseCapture+=delegate{dragging=recorded=false;};
            slider.ValueChanged+=delegate{
                if(updating || !slider.IsEnabled)return;
                change(Value(),!dragging || !recorded);
                recorded=dragging;
            };
        }
        Show(null,LightOptions.Off,false,"Select an editable area.");
    }
    LightOptions Value(){
        return new LightOptions(enabled.IsChecked==true,(int)Math.Round(strength.Value),
            (int)Math.Round(exposure.Value),(int)Math.Round(shade.Value));
    }
    void Expand(){
        bool open=tune.IsEnabled && tune.IsChecked==true;
        Get<StackPanel>("LightSliders").Visibility=open?Visibility.Visible:Visibility.Collapsed;
        tune.Content=open?"Close":"Tune";
    }
    public void Show(TerrainLighting result,LightOptions value,bool available,string hint){
        updating=true;
        try {
            enabled.IsEnabled=available;
            enabled.IsChecked=available && value.Enabled;
            strength.Value=value.Strength;exposure.Value=value.Exposure;shade.Value=value.Shade;
            Get<TextBlock>("StrengthLabel").Text=value.Strength+"%";
            Get<TextBlock>("ExposureLabel").Text=value.Exposure.ToString("+0;-0;0");
            Get<TextBlock>("ShadeLabel").Text=value.Shade+"%";
            tune.IsEnabled=available && value.Enabled;
            Expand();
            compare.IsChecked=false;
            compare.Content="Preview base lighting";
            int count=result==null?0:result.Changed;
            compare.Visibility=count>0?Visibility.Visible:Visibility.Collapsed;
            var status=Get<TextBlock>("LightStatus");
            status.Text=!available?hint:!value.Enabled?"Off   ·   Base colours preserved":value.Strength==0?"0% strength   ·   No colour change":
                count==0?"Ready   ·   No RGB changes":String.Format("{0:N0} adjusted     ↑ {1:N0}    ↓ {2:N0}",count,result.Brighter,result.Darker);
            status.ToolTip=count>0?String.Format("{0:N0} lighter and {1:N0} darker ground vertices. The game controls final lighting.",result.Brighter,result.Darker):
                "Offline estimate on supported ground vertices. The game controls final lighting.";
        } finally {updating=false;}
    }
}

sealed partial class Editor {
    internal LightPanel Lights;
    void LightView(){
        Toggle("Before").IsChecked=Toggle("Changes").IsChecked=Toggle("GradeMap").IsChecked=false;
        Toggle("Visual").IsChecked=Toggle("Textured").IsChecked=true;
        LayerState();
    }
    void BindLighting(){
        Lights=new LightPanel(UI<ContentControl>("LightingPanel"),(value,start)=>Run(()=>{
            if(busy || painting || World==null || !World.Writable)return;
            World.SetLight(value,start);
            LightView();
            Refresh(value.Enabled?"Auto lighting applies to edited ground. Preview base lighting to isolate the colour change.":
                "Auto lighting off. The edited heights and shading normals are retained.");
        }),show=>{
            LightView();View.BaseLight=show;
            Text("Status",show?"Base lighting preview only. Export still uses the adjusted colours.":"Showing the exported colour adjustment.");
            Render();
        });
    }
}
sealed partial class FieldPanel {
    internal LightPanel Lights;
    void LightView(){
        Tick("Original",false);Tick("Slope",false);Tick("Tint",false);
    }
    void ShowLight(){
        Edited.BaseLight=false;
        Lights.Show(Layout==null?null:Layout.Lighting,Choice.Light,Layout!=null && Choice.SupportsLight,
            Layout==null?"Select a room.":"Switch to grading or upgrade the design to adjust lighting.");
    }
    void BindLighting(){
        Lights=new LightPanel(Get<ContentControl>("LightingPanel"),(value,start)=>Try(()=>{
            if(Busy || Layout==null || !Choice.SupportsLight)return;
            if(!Choice.Light.Same(value)){
                if(start)Record();
                Project.SetLight(Choice,value);
                Layout.ConfigureLight(Choice);
            }
            LightView();ShowLight();Buttons();Paint();
            Text("Status",Choice.Area+(value.Enabled?"   ·   Auto lighting on for this room":"   ·   Base colours preserved"));
        }),show=>{
            if(Busy || Layout==null)return;
            LightView();Edited.BaseLight=show;Paint();
            Text("Status",show?"Base lighting preview only. Export still uses the adjusted colours.":"Showing the exported colour adjustment.");
        });
        var copy=Lights.Get<Button>("CopyLight");
        copy.Visibility=Visibility.Visible;
        copy.Click+=delegate{if(!Busy && Layout!=null)Try(CopyLighting);};
    }
    void CopyLighting(){
        var value=Choice.Light;
        var rooms=Project.Areas.FindAll(q=>q.Include && q.SupportsLight && !q.Light.Same(value));
        if(rooms.Count>0){
            Record();
            foreach(var room in rooms)Project.SetLight(room,value);
            Buttons();
        }
        Text("Status",rooms.Count==0?"The checked rooms already use these lighting settings.":
            "Copied lighting to "+rooms.Count+" checked room"+(rooms.Count==1?"":"s")+". Each room keeps its own lighting calculation.");
    }
}
}
