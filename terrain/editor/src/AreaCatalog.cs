using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// Each title is rebuilt from its own complete ARC files. Hash the entire
// archive before selecting any part, attribute, controller or material.
static class AreaCatalog {
    internal static readonly int[] Stages={15,2,4,17,18,5};
    internal static int[] Rooms(int stage){
        switch(stage){
        case 15:return new[]{1,2,3,4,5,6,7,8,9};
        case 2:return new[]{1,3,4,5,6,7,8,9};
        case 4:return new[]{3,9};
        case 5:return new[]{3,5};
        case 17:return new[]{2,3,4,5,10};
        case 18:return new[]{2,3,4,5,7,10};
        default:throw new System.IO.InvalidDataException("Unsupported terrain set");
        }
    }
    internal static readonly int[] Codes=Stages.SelectMany(s=>Rooms(s).Select(n=>s*100+n)).ToArray();
    internal static string Stage(int s){return s==15?"Volcanic Hollow":s==2?"Sunken Hollow":s==4?"Frozen Seaway":s==5?"Heaven's Mount":s==17?"Dunes (Day)":"Dunes (Night)";}
    internal static string Name(int s,int n){return "m"+s.ToString("00")+(n==0?"":"a"+n.ToString("00"));}
    static readonly Dictionary<string,string[]> Files=new Dictionary<string,string[]>{
        {"m05",new[]{"c2f1ef397c1da303b2aec28cd9313a0997e4e377216af522613105a0736f2167","ec170ccd9f87c0e5db7c2cc69c5db6150e6adb88eefce20ea143ed771fa8e979"}},
        {"m05a03",new[]{"05fdbef8d6e706caede98a4cad7b85bdcf48d0124d95d1cd28a0f4b28aa7d884","c4e34c8c9ba1d8e59f9f2a0239b2d41f23381c225db0df4ed4a83226f97bbb61"}},
        {"m05a05",new[]{"61ebb09718dfb1f8306ec08e0c9247844add84953c854f68094648fd0483d29d","97749e6b2958fdbd195f6d1b3206f1fca3a2c4a2416376378dca6b28f02b9f99"}},
        {"m15",new[]{"ab2bd9c1d0aed8d173a0ace79843aa76b8f466dbba8882c1006defdeefad33f4","6c36e85528f1fb1859328741ccf9917e6fc844c7f64ffb490fc5f999cc5644a6"}},
        {"m15a01",new[]{"99039662137d81ffb9ea8d375bffd5b49fc2fad74b5a4855463cfcc285a78e7f","89f30aeb5888b6f7d4c42eb4fae0edd0aa6a31a4f5d152266212622bc9f9bc58"}},
        {"m15a02",new[]{"b6bf38b7063c308a1bfad4aa5a9deb6bf52f637d06775e06e4db2ec33895e299","949307f928ad364963484834eb5f1932a3707aeeb85f0f2d9818cc0448e4182c"}},
        {"m15a03",new[]{"18e076e48dd5b201a4c00598cd1a3401a459746dcfc6777b35d076465dd1e97b","3fc17e02343a7c745c7dc3521bfd3b27ac3a791cc470ce3e6cfd6085fbc007fc"}},
        {"m15a04",new[]{"9a15749a2400f61e2a912b0b319fb76be5e4257da02904cb876fdb98baa4e3cb","41486bd3b6453c8d6f4a620e49928a2ce882e2abb02b678b9a4ff8ea7a5dfb98"}},
        {"m15a05",new[]{"60fcd1a2b08e59d633c2f3ef33115e224b9cf5d1e63c6ab557f0a92f51c9df8e","c00afceb2532c8cc44ce0f8e6b01deda9c1e909d477b641dd6f4e9f49bbfab59"}},
        {"m15a06",new[]{"fee1fa9995a42f9897d3845295f1f17960fa7ad4e9d992e18ee708fd55865736","1364a732a6c10756bb87736084d70a4fc7c009c262a0cddde49fee50062c788c"}},
        {"m15a07",new[]{"eb8d4bc17d8910bebd96ee70e2c0dc1f1e2050b0f26e832a30d62be1b9f7ad99","af0c562fd8ade86389e4af7c731c48259b7d37744b2f78010645b3f3a0118c98"}},
        {"m15a08",new[]{"73513dfb95678b77df3aa44f6277fac8cdd33e3a65130cd1f34809c4662856f3","d28259ea4b7865477d46395f7d4a929e3b77473ecec9a77d6f11f4cbd1f23e7c"}},
        {"m15a09",new[]{"0a65eb8ea66ba152d4970bf5e6d04f974201863e2c9a2729014c206ec7bc4e98","82f4a4a44b001e7ffbac28564def7275084ed950a37bfeec8241767b166e154a"}},
        {"m02",new[]{"0badb44b3c4c0c5bb17062c84a1bfa3ed2ec757996ee502ad051cec8f3db0a58","06992f9f366746e5bbad1b51bf15685aa295dd866449bfdfe6e137367ce531b3"}},
        {"m02a01",new[]{"4bd9a3569570152220459e23d5d8f919f78ec3c435d29334da787d17458903b7","1df27dee7f290bd510b9d56b0ee4a5a36a769decaaf1bf4ddb1f4141f1f39874"}},
        {"m02a03",new[]{"965f92b544e82d50bbcbe149c8b00b15380c300f57094072a8f3f983942bdc0a","3af2852a3246db22117006137685af5345e4a1ce30226c64b23284fb158f61d0"}},
        {"m02a04",new[]{"1b36798d9f5215f37696b8645dd49943828e080967c734e3a24f15b23cecfc14","43a36b259694a3e4bc3dece7c415a82c663ff1642fbcc3d048de8126aa40ec87"}},
        {"m02a05",new[]{"2126f2885ba98ee410ceb9e2067951ee362a3e849931db62e0656fd00024fda8","f7dbeeb70e695b2fa3e476ca426538bad0fa74e494816a3ad270366125959d34"}},
        {"m02a06",new[]{"3f727a84f7c6bad439f55a5b63a3ea5903454d3abebb9ca3e5f4d6bb243dd9c3","846245d37f4e3a99fc202e6e2c861292a7210acdb2a3becd2a45e9975d5c19bb"}},
        {"m02a07",new[]{"1d2b7ea292b03dabe33422bf9927265627726fd001c849690fa2e8673340db57","330313b17b5845b97fc862de33d94f30f30bf208dbf07e25c3a69faa5bd8af5c"}},
        {"m02a08",new[]{"9c050ccaa2ad4b48fee3f31897fe9bc17ca48446e11c2a97d1d29fdc5c0a51ef","a8fcbfe6c276204634d1183df2de39cc0bbef209cd8bd091f88455e4e02a6b05"}},
        {"m02a09",new[]{"a6b86cd7392b7f9b12eebfb905f20869be048e86b8069e5706c379b3206f726a","b99cd0d0192e082ed0957a316fb46419823db7dad66f2da3bf0504543a6257a2"}},
        {"m04",new[]{"506bc24a774835d5ea4faaa79e9b6e1cc396a04b76901acd20023ffdd877c924","51e8cd27b51bbfaf11477a0536120ff22dd6d6e2861dbfca28a7c6ae8fc676f9"}},
        {"m04a03",new[]{"7539ea32fb5bdfbfc042efbe77cc15b679c62c6fc44fc2d62969c381276a9267","d62b6bf6f3d5924e06cbe18ea6dde73c7dba7e4a8cde5b22ddc3fc46fca74367"}},
        {"m04a09",new[]{"d6f2e3a2f64c43d852bdd42fa85986ac5fd54a0da7b16d5d5fe4850a32b1211f","eaf9915935f49ddcc8d090253d35c824a8dada2b519f41b7099a13d0554eba12"}},
        {"m17",new[]{"c1dfe83fedf1b885ff388ee32db0708f461e5cbdcf23cf0aacdb106f269faca2","ce0a517b2a6759a1711fbc7614dda0088aff900eb80e278316b8e00aa900ad4c"}},
        {"m18",new[]{"b54a218255c6b2c39b9d534170099528b4c326bae150dafd82095f5d33c6899f","635990a58ac3df2def0aa0fb71a48bbed2184f6416acd2e21442ced60c125b43"}},
        {"m17a02",new[]{"3fd2806a25fa050c1e336b46ee9c7843417ec7e20ce8296bb4cc032aafd34065","a0caca81113f4876010b5b00aa6832c443e1bcbfa73fc2d9a18e696bf4974790"}},
        {"m17a03",new[]{"08c1070819d557707c35021d53192911f863bb34e7a615311f944c6f5c6fb760","41f7baa00a2d3bd14548ced7d74dcc12d62800f1dc6d129c195f2c478eb8108a"}},
        {"m17a04",new[]{"a1aba91bd02e1ca7d19c28453c4fe131fb827e25dd18b794b69610a4659cc452","2b9a5cfe32134ed053907852dc23609c1ca6d74f8c637c72c7c601d494580093"}},
        {"m17a05",new[]{"b32cf4fcc010de689ab692ef0168b1b4f1fe12ab30c4cf456e60862442f8c912","cb413026ae6632b51cabd50bdd2e3352c28e140378188a32561c5f95a4556859"}},
        {"m17a10",new[]{"a24f4712194b681b936c85d63fcceacbf0759fa1ab1b5ea59030e08373540d1b","2597196de612f31cdee1739db23739733eabb62aa36ecdde87e9710efc040611"}},
        {"m18a02",new[]{"8c8683d4452aa4ec05dd85a6f88ef844c67c714310cfcf1eefdcbf341aebb485","408f2c767d3996c10dfbc9cc5a88bd983e867f87d935ff36d164ff60461ed31c"}},
        {"m18a03",new[]{"ff5f2139d2aa87bd234f63c3207383a698b2c84c1114fb08e700faa6967dc9b5","5688b77a3f86c03305308bcc1499c75148674990c926d4e20910d80752d84344"}},
        {"m18a04",new[]{"021cee044e0275ab71c2551b306e3557b51e6d6a0f4000dbd43e806ca435d863","8e182b09394803cd817336536123e1bcdf77ccdd3c457d04af7482ff4d98451c"}},
        {"m18a05",new[]{"d6d93bbf7cc058cba7c16180a1e798aa835f76b026db879f9026d2302bd38a22","82d05a51d22474f37b47d91ad6a4dc75cb406f41a737147b589bc8432f754825"}},
        {"m18a07",new[]{"8e5c1e57c9cc9949179806b129d1bd182e9af45b6e0a47939456ec67490e9cdb","ad0f26134f9c74d780102a692491561bd904af853cdb14eaeef6634dab612dd5"}},
        {"m18a10",new[]{"cd6e912f0dff288d70f0c2560499676f4403337fcf2abb155cf35c1be92e9faa","14b7d9d8b9138943837172ba8be70f9845086eb81bc3b6f0eba027244946d807"}},
    };
    public static void Check(Scene world,int s,int n){
        var source=world.Source;
        string tag=Name(s,0),room=Name(s,n);
        int k=source.Game.Region=="JPN"?0:1;
        Bin.Check(source.Verified && Rooms(s).Contains(n) && world.Area.Id==room &&
            world.Area.Shared.Key==source.StagePrefix+tag+".arc" && world.Area.Visual.Key==source.StagePrefix+room+".arc" &&
            world.Shared.Sha==Files[tag][k] && world.Visual.Sha==Files[room][k] && world.Surface!=null &&
            world.Surface.Member.Leaf==room+"d" && world.Layers.Count==5,"Unrecognized "+room+" source for "+source.Game.Label);
        foreach(string t in SeawayRoom.LayerNames)
            Bin.Check(world.Layers[t].Member.Leaf==room+"d-a-"+t,"Unexpected layer on "+room);
    }
    internal static Model DayBasin(Source s){
        var visual=new Arc(s.Areas.Single(a=>a.Id=="m17a02").Visual.Read());
        Bin.Check(visual.Sha==Files["m17a02"][s.Game.Region=="JPN"?0:1],"Unqualified daylight basin");
        var entry=visual.Find(Entry.MOD,"m17a02d");
        var m=new Model(visual.Raw(entry),entry);
        m.Materials(visual);
        return m;
    }
    internal static Model OppositeShelf(Source s,int stage){
        Bin.Check(stage==17 || stage==18,"Invalid shelf pair");
        string room=stage==17?"m18a10":"m17a10";
        var visual=new Arc(s.Areas.Single(a=>a.Id==room).Visual.Read());
        Bin.Check(visual.Sha==Files[room][s.Game.Region=="JPN"?0:1],"Unknown opposite shelf model");
        var entry=visual.Find(Entry.MOD,room+"d");
        return new Model(visual.Raw(entry),entry);
    }
    internal static Arc DayReference(Source s){
        var day=new Arc(s.Areas.Single(a=>a.Id=="m17a07").Shared.Read());
        Bin.Check(day.Sha==Files["m17"][s.Game.Region=="JPN"?0:1],"Unqualified daytime reference");
        return day;
    }
    internal static bool Layer(string leaf){
        return leaf.Length>=13 && leaf.Substring(6,4)=="d-a-" && Files.ContainsKey(leaf.Substring(0,6)) &&
            SeawayRoom.LayerNames.Contains(leaf.Substring(10));
    }
}
}
