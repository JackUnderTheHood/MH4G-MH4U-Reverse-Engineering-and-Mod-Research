using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;

namespace Terrain {
sealed partial class FieldPanel {
    V? probe;
    bool probeBefore;
    void RangeText(GatherSite row) {
        string limits=String.Format("Radius {0:0.#}    ·    Y ±{1:0.#}",row.Radius,row.HalfHeight);
        Text("RangeDetail",limits+"\nShift + click the floor to test range.");
        if(!probe.HasValue)return;
        var p=probeBefore?row.Original:row.Position;
        V q=probe.Value;
        Text("RangeDetail",limits+"\n"+(probeBefore?"Original":"Edited")+"   ·   "+
            (row.InRange(q,probeBefore)?"Inside range":"Outside range")+
            String.Format("\nXZ {0:0.0}   /   ΔY {1:+0.0;-0.0;0.0}",q.DistanceXZ(p),q.Y-p.Y)+
            "\nWalls and activation unchecked.");
    }
    internal bool ProbeSite(float x,float y,bool before){
        if(Busy || Layout==null || Layout.Gathering==null || site<0 || !On("ItemPins"))return false;
        int native,added;bool local;
        V q=FloorHit(x,y,before,out native,out added,out local);
        probeBefore=before;
        probe=native<0 && added<0?(V?)null:q;
        RangeText(Layout.Gathering.Sites[site]);
        if(!probe.HasValue)Text("RangeDetail","No ground at this position.\nShift + click another point.");
        Overlay();
        var panel=Get<TextBlock>("RangeDetail");panel.UpdateLayout();panel.BringIntoView();
        return true;
    }
    void DrawRange(Canvas pane,bool before) {
        var row=Layout.Gathering.Sites[site];
        var p=before?row.Original:row.Position;
        var tint=ColorOf(before?0xFFC485:0x7BF9DC);
        var paths=new StreamGeometry[]{new StreamGeometry(),new StreamGeometry()};
        // Draw only the cylinder, independently of scene depth. Never
        // connect vertices across the near plane.
        for(int i=0;i<2;i++) {
            using(var ctx=paths[i].Open()){
                bool pen=false;
                for(int j=0;j<=64;j++){
                    double a=j*Math.PI/32;
                    var rim=p+new V(row.Radius*(float)Math.Cos(a),i==0?-row.HalfHeight:row.HalfHeight,
                        row.Radius*(float)Math.Sin(a));
                    var xy=ToScreen(rim,before);
                    if(!xy.HasValue){pen=false;continue;}
                    if(pen)ctx.LineTo(xy.Value,true,false);else ctx.BeginFigure(xy.Value,false,false);
                    pen=true;
                    if(i==0 && j%8==0 && j<64) {
                        var upper=ToScreen(rim+new V(0,2*row.HalfHeight,0),before);
                        if(upper.HasValue)pane.Children.Add(new Line{X1=xy.Value.X,Y1=xy.Value.Y,X2=upper.Value.X,Y2=upper.Value.Y,
                            Stroke=tint,Opacity=.67,StrokeThickness=1.2});
                    }
                }
            }
            paths[i].Freeze();
            var line=new Path{Data=paths[i],Stroke=tint,StrokeThickness=1.8,Tag="ItemRange"};
            if(i==1)line.StrokeDashArray=new DoubleCollection(new double[]{4,3});
            pane.Children.Add(line);
        }
        if(!probe.HasValue || before!=probeBefore)return;
        var q=ToScreen(probe.Value,before);
        if(!q.HasValue)return;
        var pt=q.Value;
        var marker=new Ellipse{Width=13,Height=13,Fill=ColorOf(row.InRange(probe.Value,before)?0x98FFBE:0xFF887A),
            Stroke=ColorOf(0x17212A),StrokeThickness=2,Tag="RangeSample"};
        Canvas.SetLeft(marker,pt.X-6.5);Canvas.SetTop(marker,pt.Y-6.5);pane.Children.Add(marker);
    }
}
}
