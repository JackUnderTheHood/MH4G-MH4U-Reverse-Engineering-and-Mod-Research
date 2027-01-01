using System;
using System.Collections.Generic;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Shapes;

namespace Terrain {
sealed partial class Editor {
    readonly Dictionary<Tool,ToggleButton> toolButtons=new Dictionary<Tool,ToggleButton>();
    readonly Dictionary<Tool,string> descriptions=new Dictionary<Tool,string>();
    readonly TextBox[] inputs=new TextBox[5];
    readonly Grid[] rows=new Grid[5];
    readonly TextBlock[] captions=new TextBlock[5];
    readonly Slider[] sliders=new Slider[5];
    bool changingInput;

    void AddTool(Tool mode,string name,string path,string hint) {
        int number=toolButtons.Count+1;
        var glyph=new Path{Data=Geometry.Parse(path),StrokeThickness=1.7,StrokeLineJoin=PenLineJoin.Round,
            Width=21,Height=18,Stretch=Stretch.Uniform,Margin=new Thickness(0,0,7,0)};
        var label=new TextBlock{Text=name,FontSize=12};
        var body=new StackPanel{Orientation=Orientation.Horizontal};
        body.Children.Add(glyph);body.Children.Add(label);
        var button=new ToggleButton{Content=body,ToolTip=number+"   "+name+"\n"+hint,
            MinHeight=number<=4?40:31,Margin=new Thickness(3),Padding=new Thickness(4,2,4,2)};
        glyph.SetBinding(Shape.StrokeProperty,new System.Windows.Data.Binding("Foreground"){Source=button});
        button.Click+=delegate{SetTool((int)mode);viewport.Focus();};
        toolButtons[mode]=button;
        descriptions[mode]=hint;
        UI<UniformGrid>("Tools").Children.Add(button);
    }
    void MakeTools() {
        AddTool(Tool.Raise,"Raise / lower","M5,17 V2 M1,6 L5,2 L9,6 M15,2 V17 M11,13 L15,17 L19,13",
            "Hold left to raise or right to lower. Drag to shape a wider area.");
        AddTool(Tool.Target,"Level","M1,13 L5,8 H15 L19,13 M3,4 H17 M1,17 H19",
            "Right-click to sample a height. Paint with the left button to match it.");
        AddTool(Tool.Smooth,"Smooth","M0,7 C6,-4 13,17 20,6 M0,14 C6,3 13,24 20,13",
            "Hold left for gentle smoothing or right for a stronger effect.");
        AddTool(Tool.Ramp,"Slope","M1,15 H5 L15,4 H19 M1,19 H19 V9",
            "Drag between elevations. Right-click to pin an end, then drag the start.");
        AddTool(Tool.Step,"Step","M1,16 H8 V5 H19 M2,11 H5 M12,10 H18",
            "Left adds a flat-topped offset. Right reverses the step.");
        AddTool(Tool.Soften,"Ease step","M1,15 H5 C12,15 8,4 15,4 H19 M5,5 H8 V8",
            "Blend a ledge toward the first height and nearby ground. Right is stronger.");
        AddTool(Tool.Protect,"Mask","M3,9 H17 V19 H3 Z M6,9 V6 C6,0 14,0 14,6 V9 M10,12 V16",
            "Paint protection with left. Erase with right. Pink points stay fixed.");
        AddTool(Tool.Select,"Select","M4,1 L18,10 L11,11 L8,18 Z",
            "Left selects a face and its nearest vertex. Press F to focus.");
        Setting(0,"Radius",35,1500,Brush.Radius);
        Setting(1,"Strength",1,100,Brush.Strength*100);
        Setting(2,"Falloff",0.2,4,Brush.Falloff);
        Setting(3,"Rate / s",0.1,600,Brush.Rate);
        Setting(4,"Target Y",-10000,10000,Brush.Height);
        Click("Flow",()=>{Brush.Flow=true;UpdateTools();});
        Click("Stamp",()=>{Brush.Flow=false;UpdateTools();});
        Click("ClearSample",ClearSample);
        Click("Snap",SnapChanged);
        Click("Free",()=>ChooseMode(false));
        Click("Assist",()=>ChooseMode(true));
        Brush.Clip=On("Assist");
        SetTool((int)Tool.Raise);
    }
    void ChooseMode(bool assist) {
        ClearFeedback();
        Brush.Clip=assist;
        Toggle("Assist").IsChecked=assist;
        Toggle("Free").IsChecked=!assist;
        Toggle("Ring").IsChecked=assist;
        Navigate(false);ShowEdited();
        UpdateModeHint();
        Text("Status",assist?"Paint the mint points. Earlier edits remain unchanged. Fit to patch checks the entire project.":
            "Free sculpt. Paint the connected ground, save a project or use Fit to patch for a checked subset.");
        Render();viewport.Focus();
    }
    void UpdateModeHint() {
        if(World==null || !World.Writable) {
            Text("ModeHint","View only. Choose an Edit or Floor area.");
        } else Text("ModeHint",Brush.Clip?"Mint dots mark "+World.Rules.Sites.Length+" patch sites. Other points stay fixed.":
            "Sculpt the area. Fit to patch checks game limits.");
    }
    public void SetTool(int index) {
        if(painting || !toolButtons.ContainsKey((Tool)index))return;
        if(Navigating)Navigate(false);
        if(View.Before && (Tool)index!=Tool.Select){ShowEdited();Render();}
        ClearFeedback();
        Brush.Tool=(Tool)index;
        UpdateTools();
        Hud();
    }
    void ClearSample() {
        if(Brush.Tool==Tool.Ramp)landscape.SlopeEnd=null;
        if(Brush.Tool==Tool.Target)Brush.LevelLocked=false;
        UpdateTools();Hud();
    }
    void UpdateTools() {
        var t=Brush.Tool;
        foreach(var item in toolButtons)item.Value.IsChecked=item.Key==t;
        string hint=descriptions[t];
        if(!Brush.Flow && t==Tool.Raise)hint="Left raises once per stroke. Right lowers by the same amount.";
        if(!Brush.Flow && t==Tool.Smooth)hint="Left smooths gently. Right applies the full strength once.";
        Text("ToolHint",hint);
        bool mode=t==Tool.Raise || t==Tool.Target || t==Tool.Smooth || t==Tool.Soften;
        UI<UniformGrid>("StrokeMode").Visibility=mode?Visibility.Visible:Visibility.Collapsed;
        Toggle("Flow").IsChecked=Brush.Flow;
        Toggle("Stamp").IsChecked=!Brush.Flow;
        bool weights=t!=Tool.Select && t!=Tool.Protect;
        rows[0].Visibility=t!=Tool.Select?Visibility.Visible:Visibility.Collapsed;
        rows[1].Visibility=weights?Visibility.Visible:Visibility.Collapsed;
        rows[2].Visibility=weights && t!=Tool.Step?Visibility.Visible:Visibility.Collapsed;
        bool rate=Brush.Flow && (t==Tool.Raise || t==Tool.Target);
        rows[3].Visibility=t==Tool.Raise || t==Tool.Step || rate?Visibility.Visible:Visibility.Collapsed;
        rows[4].Visibility=t==Tool.Target?Visibility.Visible:Visibility.Collapsed;
        captions[3].Text=rate?"Rate / s":"Delta";
        DisplaySetting(3,rate?Brush.Rate:Brush.Delta);
        UI<DockPanel>("SampleControls").Visibility=t==Tool.Target || t==Tool.Ramp?Visibility.Visible:Visibility.Collapsed;
        if(t==Tool.Target) {
            DisplaySetting(4,Brush.Height);
            Text("SampleState",Brush.LevelLocked?"Level locked at "+Brush.Height.ToString("0.00"):"First click sets height");
            Button("ClearSample").IsEnabled=Brush.LevelLocked;
        } else if(t==Tool.Ramp) {
            Text("SampleState",landscape.SlopeEnd.HasValue?"End at Y "+landscape.SlopeEnd.Value.Point.Y.ToString("0.00"):"Drag to set both ends");
            Button("ClearSample").IsEnabled=landscape.SlopeEnd.HasValue;
        }
    }
    void DisplaySetting(int index,double value) {
        if(changingInput)return;
        changingInput=true;
        sliders[index].Value=value;
        inputs[index].Text=index==4 && !Brush.LevelLocked?"":value.ToString("0.##");
        inputs[index].BorderBrush=ColorOf("#374453");
        changingInput=false;
    }
    void ChangeSetting(int index,float value) {
        var slider=sliders[index];
        value=(float)Math.Max(slider.Minimum,Math.Min(slider.Maximum,value));
        switch(index) {
            case 0:Brush.Radius=value;break;
            case 1:Brush.Strength=value/100;break;
            case 2:Brush.Falloff=value;break;
            case 3:if(Brush.Flow && (Brush.Tool==Tool.Raise || Brush.Tool==Tool.Target))Brush.Rate=value;
                else Brush.Delta=value;break;
            case 4:Brush.Height=value;Brush.LevelLocked=true;
                Text("SampleState","Level locked at "+value.ToString("0.00"));Button("ClearSample").IsEnabled=true;break;
        }
        DisplaySetting(index,value);
        Hud();
    }
    void Setting(int index,string label,double min,double max,double value) {
        var row=new Grid{Margin=new Thickness(0,2,0,2)};
        rows[index]=row;
        foreach(double width in new[]{68d,0d,65d})row.ColumnDefinitions.Add(new ColumnDefinition{
            Width=width==0?new GridLength(1,GridUnitType.Star):new GridLength(width)});
        var title=new TextBlock{Text=index==1?"Strength %":label,FontSize=12};
        captions[index]=title;
        var slider=new Slider{Minimum=min,Maximum=max,Value=value,VerticalAlignment=VerticalAlignment.Center,
            Margin=new Thickness(0,0,9,0),IsMoveToPointEnabled=true};
        sliders[index]=slider;
        var input=new TextBox{Text=value.ToString("0.##"),HorizontalContentAlignment=HorizontalAlignment.Right,FontSize=12,Padding=new Thickness(4,3,4,3)};
        inputs[index]=input;
        Grid.SetColumn(input,2);Grid.SetColumn(slider,1);
        row.Children.Add(title);row.Children.Add(input);row.Children.Add(slider);
        slider.ValueChanged+=delegate{
            if(!changingInput)ChangeSetting(index,(float)Math.Round(slider.Value,index<2?0:2));
        };
        input.TextChanged+=delegate {
            if(changingInput)return;
            float v;
            if(!float.TryParse(input.Text,NumberStyles.Float,CultureInfo.InvariantCulture,out v) || !(v>=min && v<=max)) {
                input.BorderBrush=Brushes.OrangeRed;return;
            }
            input.BorderBrush=ColorOf("#374453");
            changingInput=true;
            slider.Value=v;ChangeSetting(index,v);
            changingInput=false;
        };
        input.LostFocus+=delegate{DisplaySetting(index,slider.Value);};
        input.KeyDown+=(o,e)=>{if(e.Key==System.Windows.Input.Key.Enter){viewport.Focus();e.Handled=true;}};
        UI<StackPanel>("Settings").Children.Add(row);
    }
    void ShowHelp() {
        MessageBox.Show(Window,
            "1  Raise / lower      Hold left to raise or right to lower\n2  Level      Right samples the surface, left paints to that height\n"+
            "3  Smooth      Left gentle, right strong\n4  Slope      Drag between heights or right-click to pin the end\n"+
            "5  Step     6  Ease step     7  Mask     8  Select\n"+
            "Esc      Cancel the stroke or clear a sample\nCtrl + wheel / [ ]      Radius\nShift + wheel      Strength\n\n"+
            "Space      Toggle navigation. Drag left to orbit, right to look around.\n"+
            "Alt + drag      Orbit     •     Shift + right drag      Look around\nMiddle drag      Pan     •     Wheel      Zoom\n"+
            "W A S D / Q E      Fly / descend and ascend      •      Shift      Faster\nF / Home / T      Frame selection / area / top view\n"+
            "Shift + F      Frame all edited points\nB / C / V / H      Original / contours / vertex snap / height colors\nCtrl+Z / Ctrl+Y      Undo / redo\nCtrl+S / Ctrl+O      Save / open a shared project\n\n"+
            "G      Ground slopes. Press B for the original or X for a draggable comparison.\n"+
            "N      Inspect the next changed spot on a combat floor, or find the test site.\n"+
            "I       Toggle slope cutaway to reach screened ground below another floor.\n"+
            "Free sculpt edits the area. Patch assist paints checked points only.\nFit to patch previews a reversible adjustment. No game files are installed.\n"+
            "Steppe pack combines combat areas. Use current edit takes a snapshot.","Terrain controls");
    }
}
}
