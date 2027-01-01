using System;
namespace Terrain {
// The first three bytes after UV vary on the reviewed rock and soil batches.
// Preserve the last byte of that quartet (layer weight) and the second quartet.
// This is a vertex tint. Its final appearance depends on the native material.
static class EarthColors {
    static double Clamp(double x){return Math.Max(0,Math.Min(1,x));}
    static double Band(double x,double width) {return Math.Exp(-x*x/(width*width));}
    static int Byte(double x){return (int)Math.Round(Math.Max(4,Math.Min(126,x)));}
    static double Vein(double x,double z) {
        return Math.Sin(.78*x+1.64*z+1.21*Math.Sin(1.38*x-.5*z))*.52+
            Math.Cos(2.1*x-1.62*z+.43*Math.Sin(x+z))*.28+.20*Math.Cos(x*3.6+z*3.3);
    }
    public static void Soil(byte[] v,int at,V p,V normal,float along,bool lowStep=false){
        double x=p.X*.001,z=p.Z*.001;
        double side=Clamp(1-normal.Y);
        double grain=Vein(x,z);
        double chalk=Band(z+1.28*x-.62*Math.Sin(2*x)-.6,1.04)+
            .75*Band(z-.56*x+3.05+.32*Math.Sin(x*1.95),.69);
        double moss=Band(x+1.93+.44*Math.Sin(1.36*z),.86)+.81*Band(x-1.62-.26*Math.Cos(z),.75)*Band(z-3.7,2.9);
        double path=Band(x+.63*Math.Sin(z*.83)+.15*z,1.18)+.63*Band(z+.2,.61)*Clamp(x);
        double edge=Clamp((Math.Abs(x+.24*Math.Sin(z))-.92)*.69);
        double top=Band(p.Y-(lowStep?LevelFloor.Y+100:8157),39)+.79*Band(p.Y-LevelDesign.Crest,53);
        double light=56+13*grain-11*edge+10*chalk+7*path+6*top;
        light-=Band(z+4.64,.30)*12*(1-top);
        if(side>.2){
            light-=side*(12+6*Math.Sin(along*.009+x));
            chalk*=.35; moss+=side*.51;
        }
        v[at]=(byte)Byte(light+9*path-10*moss+4*grain);
        v[at+1]=(byte)Byte(light+6*moss-2*path+2*chalk);
        v[at+2]=(byte)Byte(light-5*moss-11*path+6*chalk-3*grain);
    }
    // Retain the native texture and paint a broken ridge and two soft
    // drainage lines in the existing RGB channels. Alpha is material data.
    public static void Vines(Model m,byte[] d){
        foreach(int j in new[]{7,12,13,18,30,31}){
            var g=m.Groups[j];
            Bin.Check(g.Stride==28,"Unexpected vine bed stream");
            for(int i=g.Start;i<g.Start+g.Count;i++){
                V p=m.Original[i];
                if(p.Z>3450 || p.X>4300 || p.Y==m.Points[i].Y)continue;
                double x=p.X*.001,z=p.Z*.001;
                double streak=z+.29*x+.38*Math.Sin(2.36*x-.65*z)+.5;
                double ridge=Band(streak,.44)-.87*Band(streak-.52,.32);
                double vein=Vein(1.23*x+.26,1.14*z);
                double path=Band(x-.76*Math.Cos(1.45*z)+.44*z,.83);
                double edge=Band(x+.86+.27*Math.Sin(z*1.6),.86)*Band(z+2.94,1.31);
                double light=1+.27*ridge+.26*vein+.11*path-.12*edge;
                int at=m.Offset[i]+24;
                d[at]=(byte)Byte(d[at]*light+3.2*path-3.4*edge);
                d[at+1]=(byte)Byte(d[at+1]*light+2.4*vein+1.8*edge);
                d[at+2]=(byte)Byte(d[at+2]*light-2.4*path+3*edge);
            }
        }
    }
    public static void Stone(Model m,byte[] d){ Stone(m,d,new V()); }
    public static void Stone(Model m,byte[] d,V offset,Func<V,float> exposure=null){
        bool bridge=m.Member.Leaf.StartsWith("k0");
        for(int part=0;part<m.Groups.Length;part++){
            var group=m.Groups[part];
            if(!bridge && !(part<6 || (part>=20 && part<=21) || (part>=27 && part<=68)))continue;
            Bin.Check(group.Stride==28 || group.Stride==32,"Unreviewed stone attribute");
            for(int i=group.Start;i<group.Start+group.Count;i++){
                V p=m.Points[i]+offset;
                if(p.Y< -580 || p.Y>190 || p.X< -3550 || p.X>6850 || p.Z< -6500 || p.Z>3490)continue;
                double x=p.X*.001,z=p.Z*.001;
                double grit=Vein(x,z);
                double strand=Band(z-.47*x+1.39-.24*Math.Sin(x*2),.48)+
                    .76*Band(z+.88*x+.22+.31*Math.Sin(x*1.5),.38);
                double trail=Band(z+3.1+.08*x+.38*Math.Cos(1.28*x),.78)*Clamp(1+x)+
                    .75*Band(x+1.12-.34*Math.Sin(2.35*z),1);
                double bed=Band(z+.81*x-.18,1.05)*Band(x-1,2.4);
                int at=m.Offset[i]+24;
                double native=(d[at]+d[at+1]+d[at+2])/3.0;
                double tone=.67*native+18+10*grit+10*trail+12*strand-10*bed+(bridge?17:0);
                double warm=Clamp(.55-.41*grit+.2*trail-.45*strand);
                double w=bridge?.87:.72;
                if(exposure!=null)w*=exposure(p);
                if(w==0)continue;
                d[at]=(byte)Byte(d[at]*(1-w)+w*(tone+15*warm+5*strand));
                d[at+1]=(byte)Byte(d[at+1]*(1-w)+w*(tone-4*warm+3*strand));
                d[at+2]=(byte)Byte(d[at+2]*(1-w)+w*(tone-8*warm+8*strand+7*bed));
            }
        }
    }
}
}
