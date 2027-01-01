constexpr Word findText = 0xae5ce0u;
constexpr Word findSprite = 0xae5ad8u;
constexpr Word findTransform = 0xae5a90u;
constexpr Word writeText = 0xae4e9cu;
constexpr Word dirtyLayout = 0xae6b78u;
constexpr Word closeNativePage = 0xa9a338u;
constexpr Word openEquipmentPage = 0xa1f648u;
constexpr Word openAppearanceMenu = 0xa46594u;
constexpr Word pressed = 0x9ac36cu;
constexpr Word directionInput = 0x9b37f8u;
constexpr Word boxCapacity = 0xc1e7b4u;
constexpr Word characterOwner = 0xfcf7ecu;
constexpr Word layoutManager = 0x1057534u;
constexpr Word layoutGroupIndex = 0xb04558u;
constexpr Word layoutGroupAt = 0xb048a0u;
constexpr Word setGroupVisible = 0xae538cu;
constexpr Word rarityColor = 0xc0e120u;
constexpr Word paintEquipmentIcon = 0xc118a4u;
constexpr Word toggleHunterView = 0xa931fcu;
constexpr Word stockModel = 0x2f4238u;
constexpr Word queueAvatarPart = 0xb0ab40u;
constexpr Word queueAvatarWeapon = 0xb0af34u;
constexpr Word requestLobbyRefresh = 0xa65e64u;
constexpr Word relocate = 0xaed1a0u;
constexpr Word relocateEnd = 0xaed308u;
constexpr Word buildGroup = 0xb03cf0u;
constexpr Word setup406 = 0x587db4u;
constexpr Word setup400 = 0x585568u;
constexpr Word initCursor = 0xa745bcu;
constexpr Word selectEnd = 0x9ca2e4u;
constexpr Word helpReturn = 0xa920bcu;
constexpr Word inputEnd = 0xa1fda4u;
constexpr Word inputBrowse = 0xa1f97cu;
constexpr Word inputBack = 0xa1f9f8u;
constexpr Word padOwner = 0x10572e0u;
constexpr Word helpOwner = 0x109cdc8u;
constexpr Word resourceOwner = 0x10572ecu;
constexpr unsigned partTypes[] = {5,1,2,3,4};
constexpr unsigned armorTables[] = {0xf835ac,0xf8cfe4,0xf967c4,0xf9fd24,0xfa9284};
constexpr unsigned armorCounts[] = {987,972,956,956,964};
constexpr unsigned weaponTables[] = {0xf70854,0xf71f64,0xf7368c,0xf74db4,0xf7f894,0xf7e00c,0xf761f4,0xf7773c,0xf789cc,0xf8157c,0xf79e84,0xf7b3fc,0xf7c554,0xf7d454};
constexpr unsigned weaponCounts[] = {246,247,247,216,185,157,227,198,221,206,229,185,160,125};
constexpr unsigned weaponCallers[] = {6679552,6685040,6685208,2977164};
constexpr unsigned iconIDs[] = {80,71,73,72,74,70,75,55,57,59,61,63,65,56,67,62,66,58,60,68,69};
constexpr unsigned rowBackgroundKeys[] = {3216790778,2014098242,3506956864,1406554734,752257219,664424854};
constexpr unsigned captionKeys[] = {3603450418,1247077349,309764033};
constexpr unsigned frameKeys[] = {424176275,1850694149,1551448199,1367111599,645613369,3211925123,3324160231,729679889,1436665716};
constexpr unsigned catalogCursorKeys[] = {2834461895,3435175599};
constexpr unsigned catalogTabKeys[] = {2055775390,227513352,2491860402,3816944932};
constexpr unsigned catalogHeaderKeys[] = {593218364,1415379882,3444943376,3125975686,607522597};
constexpr unsigned catalogNameKeys[] = {3621021508,2698205138,970589800,1323120382,3501826909,2814284747};
constexpr unsigned catalogEquippedKeys[] = {2836524904,3726041086,1193250372,806928082,2927373169};
constexpr unsigned stockGridKeys[] = {662705626,3196666976,3381556470,1351034188,1228983056,3790433345,1044904838,422577514,1520811581,765628075,303611296,659511249,2448787728,2825650824,3589414467,2452152082,910844873,3657266241,660885657,1048535512,1899951903,1747306078,2561717217,909336639,558396540,4277255085,3918180334,647272343,837780436,3998632965,1048993,3434742079,866197701,2093811363,2738687572,2570714245,2322295235,4251736405,2168004264,949151148,3708445543,198063228,3178556093,2579646,3493682062,1564082645,1319664154,1009583369,2728033467,3145813498,4106279741,3990612604,1470262566,872162802,612839857,4215209568,3964004899,593220186,874563097,3952675272,3473071974,61399032,3597750669,70197104,2411490809,2095680973,2800355950,3521985272,695353502,2430188442};
constexpr Word catalogCellKeys[][5] = {{1959482707,63727045,2596615295,3988915433,1940296010},{1963540324,34476018,2600951368,3959451358,1919220605},{2001699133,4764075,2571231249,3997618311,1881294116},{1989012234,25877404,2558757414,4018453168,1910517523},{1942158735,80071961,2647432355,3939216437,1957640598},{1912641464,84387630,2618226324,3943286274,1970099105}};
constexpr Word catalogIconKeys[][5] = {{2039976957,244360043,2543448785,3768500807,2130335716},{2018900426,257083740,2522585318,3780946032,2134392275},{2048083859,219444997,2484938431,3810137641,2105443210},{2077306276,215358770,2514439304,3805838366,2092755389},{2124299041,161024951,2425379341,3885460123,2046033720},{2136756502,140206464,2438082618,3864330412,2016515343}};
constexpr Word catalogRarityKey = 3118362170u;
constexpr Word catalogPanelKey = 1755311393u;
constexpr Word catalogFamilyKey = 2885218599u;
constexpr Word catalogStatusKey = 1964946784u;
constexpr Word catalogGuideKey = 1457345581u;
constexpr Word catalogConfirmKey = 74215182u;
constexpr unsigned firstFill = 6, frameExtension = 200;
constexpr Msg weaponTitles[] = {Msg::LswordLabel,Msg::SwordLabel,Msg::HammerLabel,Msg::LanceLabel,Msg::LightLabel,Msg::HeavyLabel,Msg::Lsword2Label,Msg::AxeLabel,Msg::Lance2Label,Msg::BowLabel,Msg::WswordLabel,Msg::Hammer2Label,Msg::RodLabel,Msg::GaxeLabel};
constexpr Band bands[] = {
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,7,8},{Msg::band3_1,Msg::band3_7,Msg::band3_8}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,6,7},{Msg::relic_Lsword_1,Msg::relic_Lsword_6,Msg::relic_Lsword_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,5,6},{Msg::relic_Sword_1,Msg::relic_Sword_5,Msg::relic_Sword_6}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{4,{1,5,6,7},{Msg::relic_Hammer_1,Msg::relic_Hammer_5,Msg::relic_Hammer_6,Msg::relic_Hammer_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,6,7},{Msg::relic_Lance_1,Msg::relic_Lance_6,Msg::relic_Lance_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{2,{1,6},{Msg::relic_Light_1,Msg::relic_Light_6}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{1,{1},{Msg::relic_Heavy_1}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,5,6},{Msg::relic_Lsword2_1,Msg::relic_Lsword2_5,Msg::relic_Lsword2_6}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,5,7},{Msg::relic_Axe_1,Msg::relic_Axe_5,Msg::relic_Axe_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,4,6},{Msg::relic_Lance2_1,Msg::relic_Lance2_4,Msg::relic_Lance2_6}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{4,{1,5,6,7},{Msg::relic_Bow_1,Msg::relic_Bow_5,Msg::relic_Bow_6,Msg::relic_Bow_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,4,7},{Msg::relic_Wsword_1,Msg::relic_Wsword_4,Msg::relic_Wsword_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{3,{1,6,7},{Msg::relic_Hammer2_1,Msg::relic_Hammer2_6,Msg::relic_Hammer2_7}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{1,{1},{Msg::relic_Rod_1}},
{3,{8,9,10},{Msg::band0_8,Msg::band0_9,Msg::band0_10}},
{4,{4,5,6,7},{Msg::band1_4,Msg::band1_5,Msg::band1_6,Msg::band1_7}},
{3,{1,2,3},{Msg::band2_1,Msg::band2_2,Msg::band2_3}},
{1,{1},{Msg::relic_Gaxe_1}},
};
