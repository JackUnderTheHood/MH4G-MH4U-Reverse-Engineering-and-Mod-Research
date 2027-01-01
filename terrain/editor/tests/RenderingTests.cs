using System;
using System.IO;
using System.Diagnostics;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
static partial class Tests {
    static void TestRendering(string root) {
        var world=Trial(Source.Default(Profile.All[0]));
        world.Example();
        var renderer=new Renderer{ShowGround=false};
        var c=renderer.Cam;
        c.Pivot=world.Center;
        c.Yaw=3.63f;
        c.Pitch=0.86f;
        const int width=948,height=679;
        foreach(int distance in new[]{3500,2030,1230,560,250,115,7500}) {
            c.Distance=distance;
            foreach(bool overlay in new[]{false,true}) {
                renderer.Wire=renderer.Contours=renderer.ShowGround=overlay;
                renderer.SerialRaster=true;
                renderer.Render(world,width,height);
                var colors=renderer.Pixels.ToArray();
                var depth=renderer.Depth.ToArray();
                renderer.SerialRaster=false;
                renderer.Render(world,width,height);
                Require(colors.SequenceEqual(renderer.Pixels) && depth.SequenceEqual(renderer.Depth),"serial and parallel raster output at "+distance);
            }
        }
        renderer.Wire=renderer.Contours=renderer.ShowGround=false;
        c.Distance=2030;
        var times=new List<double>();
        var reference=new List<double>();
        var sw=Stopwatch.StartNew();
        foreach(bool serial in new[]{true,false}) {
            renderer.SerialRaster=serial;
            for(int i=0;i<32;i++) {
                c.Yaw=3.63f+i*0.05f;
                double t=sw.Elapsed.TotalMilliseconds;
                renderer.Render(world,width,height);
                if(i>1)(serial?reference:times).Add(sw.Elapsed.TotalMilliseconds-t);
            }
        }
        var timing=new {scope="Local offscreen WPF bitmap render only. No end-to-end frame rate measurement.",
            width=width,height=height,logicalCores=Environment.ProcessorCount,
            serialMs=Durations(reference),parallelMs=Durations(times)};
        File.WriteAllText(Path.Combine(root,"raster-timing.json"),Bin.Json(timing));
        Console.WriteLine("Raster   "+Bin.Json(timing));
        // Use a single synthetic front-facing triangle cut by the near plane.
        renderer.Visual=false;
        c.Yaw=0;c.Pitch=0;c.Pivot=new V(0,0,-4);c.Distance=4;
        var g=world.Ground;
        g.Faces=new[]{new Tri(0,1,2,0)};
        foreach(int clipped in new[]{0,1,2,3}) {
            g.Original=new[]{new V(-1,-1,clipped>=2?0.1f:-4),new V(1,-1,clipped>=2?0.1f:-4),
                new V(0,1,clipped==1 || clipped==3?0.1f:-4)};
            g.Reset();
            renderer.Render(world,300,300);
            V hit;int vertex;
            int face=renderer.Pick(g,150,150,out hit,out vertex);
            Require((renderer.Depth[150*300+150]>0)==(clipped<3),"near clip center "+clipped);
            Require((face>=0)==(clipped<3),"near clip pick "+clipped);
            Require(renderer.Depth.All(d=>d>=0 && d<=1.00001f),"bounded depth "+clipped);
        }
    }
}
}
