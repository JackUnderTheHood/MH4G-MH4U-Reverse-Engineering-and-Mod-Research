namespace Terrain {
// A pair of viewing targets with the same lens. Move with the selected
// feature when switching to the source or adjusting the floor offset.
sealed class MountLens {
    internal readonly string Label;
    internal readonly V Stock,Edited;
    internal readonly float Yaw,Pitch,Range;
    MountLens(string label,V target,V stock,float yaw,float pitch,float range){
        Label=label;Edited=target;Stock=stock;Yaw=yaw;Pitch=pitch;Range=range;
    }
    internal static readonly MountLens[] Vines={
        new MountLens("Full ridge",new V(1940,3250,-2050),new V(1940,4530,-2771.5f),19,3,3690),
        new MountLens("West end",new V(460,3170,-2760),new V(460,4590,-3481.5f),49,8,2220),
        new MountLens("Bend",new V(2400,3180,-2250),new V(2400,4460,-2971.5f),42,8,2100),
        new MountLens("East end",new V(3520,3210,-1280),new V(3520,4180,-2001.5f),-27,13,2350),
        new MountLens("Crest",new V(2140,3950,-2300),new V(2140,5140,-3021.5f),18,62,3100)
    };
    internal static readonly MountLens Pass=new MountLens("Pass to 08",
        new V(-660,4100,-7100),new V(-660,5875,-7100),-18,13,2320);
}
}
