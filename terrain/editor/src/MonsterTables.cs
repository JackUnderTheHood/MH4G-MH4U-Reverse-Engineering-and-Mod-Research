using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Coordinates are offsets inside decompressed members, never file offsets
// in the ARC. The owning files are qualified before following any pointers.
sealed class MonsterRecord {
    public Entry File;
    public string Role;
    public int Area,Species,Index,Offset,Archive,Stage,StageRecord,AreaRecord;
    public V Point;
    public bool Target { get{return Role=="EMD";} }
    // A rock is a quest actor. Some phase lists refer to the same record,
    // and a zero quantity can still describe a live blockade. The em104
    // and em123 Dunes assets also carry the stone break resources.
    public bool QuestRock {get{return Role=="Small" && (
        Species==81 && Stage==1 || Species==84 && (Stage==2 || Stage==12 || Stage==15) ||
        Species==85 && (Stage==3 || Stage==13) || Species==86 && Stage==4 ||
        Species==87 && Stage==5 || Species==104 && Stage==17 || Species==123 && Stage==18);}}
    internal bool ArrivalDefault;
    // This command target sits just beyond the original walkable edge.
    // It has a separate entry in Volcanic 08 at the same retail coordinates.
    public bool CaveWallTarget {get{return Target && Stage==2 && Area==8 && Index==11 &&
        (Species==19 || Species==45 || Species==112);}}
    public bool Wall {get{return Target && Stage==1 && Area==7 && Species==25 && (Index==8 || Index==9);}}
}
static class MonsterTables {
    const uint Quest=0x1bbfd18e,Enemy=0x0a0e48d4;
    static readonly string[,] Hashes={
        {"44729f2a6929f70dd6de0f25220bad1c4c28f9da80f8fd08a9d9526aa6895fa6",
         "d2fb49c0ba0efcd812de387984dab3ad895ef51d0c3e723d160fb08248ea4d74"},
        {"583fe51496b9c0d5af2542adafb2635b22b219bbf9db91a9b1af56a7981a81cd",
         "d959a75d3597dd505c354cb12390247ca4a8f8bfa94e35e4865178e9de86bb52"}};
    public static Arc Open(Source s,int index,out Resource r){
        r=index==2?s.EnemyData:s.QuestData[index];
        string name=index==2?"data/em_data.arc":s.StagePrefix+"quest0"+index+".arc";
        string help=" Use the original "+s.Game.Label+" v"+s.Game.Version+
            " resources, including its update, or turn off Sync monster heights.";
        Bin.Check(r!=null && r.Key==name && r.Size>0 && r.Size<=1048576,"Missing or invalid "+name+"."+help);
        var bytes=r.Read();
        string hash=index==2?Output.NativeEnemy:Hashes[s.Game.Region=="JPN"?0:1,index];
        Bin.Check(Bin.Hash(bytes)==hash,"Unrecognized "+name+"."+help);
        return new Arc(bytes);
    }
    // Volcanic 06 has no terrain or placement edits.
    static int[] ActorRooms(int map){return AreaCatalog.Rooms(map).Where(n=>100*map+n!=1506).ToArray();}
    static bool Focus(int n,int map){return map==1 ? (n==4 || n==6 || n==7 || n==8 || n==9) : ActorRooms(map).Contains(n);}
    static void Bounds(byte[] d,int p,int length){
        Bin.Check(p>=0xa0 && (p&3)==0 && length>0 && p<=d.Length-length,"Invalid monster table extent");
    }
    static IEnumerable<int> Offsets(byte[] d,int p){
        for(int i=0;i<64;i++,p+=4){
            Bounds(d,p,4);int at=Bin.I(d,p);
            if(at==0)yield break;
            yield return at;
        }
        throw new System.IO.InvalidDataException("Unterminated quest pointer table");
    }
    static IEnumerable<MonsterRecord> Group(Entry member,byte[] d,int p,string role,HashSet<int> used,int map){
        // Each invader entry has a four-byte weight in front of the actor.
        int stride=role=="Invader"?44:40;
        for(int j=0;j<64;j++,p+=stride){
            Bounds(d,p,4);
            int species=Bin.I(d,p);
            if(species==-1)yield break;
            Bounds(d,p,40);
            int n=d[p+9];
            if(!Focus(n,map) || !used.Add(p))continue;
            Bin.Check(species>=1 && (species<=122 || (species==123 && role=="Small" &&
                map==18 && member.Leaf=="m00817")) && d[p+10]!=7,"Unexpected quest placement mode");
            yield return new MonsterRecord{File=member,Area=n,Species=species,Role=role,Index=j,
                Offset=p+16,Point=V.Read(d,p+16)};
        }
        throw new System.IO.InvalidDataException("Unterminated quest actor table");
    }
    static IEnumerable<MonsterRecord> Quests(Arc a,int index,int map){
        Bin.Check(a.Entries.Count==(index==0?207:301),"Unexpected number of built-in quests");
        int found=0;
        foreach(var m in a.Entries){
            var d=a.Raw(m);
            Bin.Check(m.Type==Quest && d.Length>=200 && Bin.I(d,0)==0xa0 && Bin.Name(d,4,4)=="v005",
                "Unknown quest revision");
            if(d[0xa0+36]!=map)continue;
            found++;
            var seen=new HashSet<int>();
            foreach(int p in Offsets(d,Bin.I(d,0x28)))
                foreach(var r in Group(m,d,p,"Boss",seen,map))yield return r;
            // Several waves share the same address. Write each row once.
            foreach(int phase in Offsets(d,Bin.I(d,0x2c)))
                foreach(int p in Offsets(d,phase))
                    foreach(var r in Group(m,d,p,"Small",seen,map))yield return r;
            foreach(var r in Group(m,d,Bin.I(d,0x30)+4,"Invader",seen,map))yield return r;
        }
        Bin.Check(found==(map==5?(index==0?17:29):map==17?(index==0?13:15):map==18?10:map==2?(index==0?22:39):map==15?(index==0?19:27):map==4?(index==0?20:29):(index==0?26:32)),"Unexpected quest set");
    }
    static IEnumerable<int> Keys(byte[] d,int p,int step){
        if(p==0)yield break;
        for(int i=0;i<70;i++,p+=step){
            Bounds(d,p,4);
            if(d[p]==255)yield break;
            Bounds(d,p,step);
            yield return p;
        }
        throw new System.IO.InvalidDataException("Unterminated EMD table");
    }
    // The high-transfer lookup uses the default directory, independent of
    // the position array. Point zero is not necessarily a room's default.
    static Dictionary<int,int> DefaultSlots(byte[] d,int map){
        var result=new Dictionary<int,int>();
        int head=Bin.I(d,0x4c);
        if(head==0)return result;
        Bounds(d,head,12);
        foreach(int stage in Keys(d,Bin.I(d,head+8),8)){
            if(d[stage]!=map)continue;
            int p=Bin.I(d,stage+4);
            Bin.Check(p>0,"Empty EMD default directory");
            for(int j=0;j<=21;j++,p+=2){
                Bin.Check(p>=0xa0 && (p&1)==0 && p<=d.Length-2,"Invalid EMD default pair");
                int room=d[p+1];
                if(room==255)return result;
                Bin.Check(room<21 && !result.ContainsKey(room),"Unexpected EMD default room");
                result.Add(room,d[p]);
            }
            throw new System.IO.InvalidDataException("Unterminated EMD default directory");
        }
        return result;
    }
    static IEnumerable<MonsterRecord> Targets(Arc a,int map){
        int count=0;
        foreach(var m in a.Entries.Where(e=>e.Type==Enemy)){
            count++;
            var d=a.Raw(m);
            Bin.Check(m.Leaf.Length==5 && m.Name==@"enemy\"+m.Leaf+@"\data\"+m.Leaf &&
                d.Length>=0x50 && Bin.I(d,0)==0x646d65 && Bin.I(d,4)==1,"Unknown EMD revision");
            int species=int.Parse(m.Leaf.Substring(2));
            var defaults=DefaultSlots(d,map);
            var spans=new HashSet<int>();var editable=new HashSet<int>();
            var paired=new Dictionary<int,int>();
            foreach(int stage in Keys(d,Bin.I(d,0x48),8)){
                foreach(int area in Keys(d,Bin.I(d,stage+4),16)){
                    int n=d[area];
                    for(int j=0;j<d[area+1];j++){
                        int off=Bin.I(d,area+4)+12*j;
                        Bounds(d,off,12);
                        // Guard against inadvertently changing another map.
                        // A few unrelated stages intentionally share a table.
                        bool focus=d[stage]==map && Focus(n,map);
                        for(int k=0;k<12;k+=4){
                            bool fresh=spans.Add(off+k);
                            int owner;
                            if(paired.TryGetValue(off+k,out owner)){
                                Bin.Check(owner/100==(d[stage]>=17?35:17)-d[stage] && owner%100==n,"Unknown shared EMD vector");
                                paired.Remove(off+k);
                            }else if(d[stage]==2 || d[stage]==15 || d[stage]==17 || d[stage]==18)paired.Add(off+k,100*d[stage]+n);
                            Bin.Check(fresh || (!focus && !editable.Contains(off+k)) ||
                                ((map==2 || map==15 || map==17 || map==18) && owner!=0),"Aliased stage position");
                            if(focus)editable.Add(off+k);
                        }
                        if(!focus)continue;
                        int arrival;
                        yield return new MonsterRecord{File=m,Area=n,Species=species,Index=j,Role="EMD",
                            ArrivalDefault=defaults.TryGetValue(n,out arrival) && arrival==j,
                            Offset=off,Point=V.Read(d,off),StageRecord=stage,AreaRecord=area};
                    }
                }
            }
        }
        Bin.Check(count==110,"Unexpected species table count");
    }
    public static MonsterRecord[] Read(Arc a,int index,int map=1){
        Bin.Check(map==1 || map==2 || map==4 || map==5 || map==15 || map==17 || map==18,"Unsupported actor stage");
        var records=(index==2?Targets(a,map):Quests(a,index,map)).ToArray();
        int[][] totals={new[]{127,88,100,89,90},new[]{105,84,95,70,62},new[]{237,138,118,308,286}};
        if(map==5)totals=new[]{new[]{51,61},new[]{71,96},new[]{219,276}};
        if(map==4)totals=new[]{new[]{60,61},new[]{84,58},new[]{263,207}};
        if(map==2)totals=new[]{new[]{62,83,67,56,62,81,74,76},new[]{90,123,119,84,90,104,112,101},new[]{220,193,372,54,221,188,308,187}};
        if(map==15)totals=new[]{new[]{48,61,65,68,55,61,65,67},new[]{60,90,81,88,59,74,102,57},new[]{184,317,123,185,12,130,365,285}};
        if(map==17)totals=new[]{new[]{45,43,49,44,45},new[]{35,33,40,35,32},new[]{168,248,334,180,253}};
        if(map==18)totals=new[]{new[]{33,25,27,22,47,28},new[]{24,22,22,21,39,19},new[]{168,231,298,178,343,224}};
        int i=0;
        foreach(int room in map==1?new[]{4,6,7,8,9}:ActorRooms(map))
            Bin.Check(records.Count(r=>r.Area==room)==totals[index][i++],"Actor count for Area "+room);
        foreach(var r in records){r.Archive=index;r.Stage=map;}
        return records;
    }
}
}
