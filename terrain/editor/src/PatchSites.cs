using System;
using System.Collections.Generic;

namespace Terrain {
// Ground indices on the exact pinned m01a01 geometry. The independent footprint
// survey and the regional replay tests qualify the list. Every actual edit must
// still pass full mesh validation and the original title and archive checks.
static class PatchSites {
    public static readonly int[] Vertices={
        170,171,172,175,177,178,179,181,189,190,191,198,200,204,
        231,232,240,246,249,250,251,255,263,264,265,272,273,289,
        290,294,295,297,299,300,301,307,308,309,310,311,312,313,
        314,318,319,345,356,357,367,377,379,381,392,394,395,396,
        409,410,411,414,424,425,437,439,445,446,451,452,453,472,
        474,475,477,478,484,488,489,493,494,516,518,524,526,527,
        528,529,531,543,563,564,568,577,585,588,596,604,605,607,
        686
    };
    static readonly HashSet<int> ids=new HashSet<int>(Vertices);
    public static bool Contains(int index) {return ids.Contains(index);}
}
}
