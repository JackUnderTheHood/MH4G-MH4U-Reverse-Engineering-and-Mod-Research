using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace Terrain {
// MH4T/field/1 hashes the JSON for Areas in this exact order. On Framework
// 4.x, prior GetField calls can change reflection order even for the same
// type in the same process. Keep field order explicit for the document,
// checksum and preview cache. Only the JSON string encoder handles text.
static class FieldJson {
    static string Number(int value){return value.ToString(CultureInfo.InvariantCulture);}
    static string Flag(bool value){return value?"true":"false";}
    static string Mark(FieldMark m){
        return "{\"Face\":"+Number(m.Face)+",\"Radius\":"+Number(m.Radius)+
            ",\"Height\":"+Number(m.Height)+",\"Kind\":"+Bin.Json(m.Kind)+"}";
    }
    public static string Marks(List<FieldMark> marks){
        return "["+string.Join(",",marks.Select(Mark))+"]";
    }
    static string Choice(FieldChoice a){
        return "{\"Area\":"+Bin.Json(a.Area)+",\"Geometry\":"+Bin.Json(a.Geometry)+
            ",\"Include\":"+Flag(a.Include)+",\"Route\":"+Flag(a.Route)+
            ",\"Strength\":"+Number(a.Strength)+",\"Marks\":"+Marks(a.Marks)+
            (a.Lighting==null?"":",\"Lighting\":["+string.Join(",",a.Lighting.Select(Number))+"]")+"}";
    }
    public static string Areas(List<FieldChoice> areas){
        return "["+string.Join(",",areas.Select(Choice))+"]";
    }
    public static string Document(FieldProject p){
        return "{\"Format\":"+Bin.Json(p.Format)+",\"Revision\":"+Bin.Json(p.Revision)+
            ",\"Checksum\":"+Bin.Json(p.Checksum)+",\"LevelMask\":"+Number(p.LevelMask)+
            ",\"Areas\":"+Areas(p.Areas)+"}";
    }
}
}
