// The information page draws two rows in opposite orders depending on the list.
// Its denominator is right-aligned, but the separator is a separate left-aligned
// label. Restore both native anchors when the lists swap, without accumulating X.
extern "C" unsigned GqCounterWithLayout(Word* d){
    const unsigned value=Cabinet::GqCount(d);
    if(!d || !Cabinet::bound(d))return value;
    auto* ui=reinterpret_cast<Byte*>(0x1090e04);
    const bool first=d==Cabinet::descriptor(0);
    Node n[6]; Byte* t[6];
    for(unsigned i=0;i<6;++i){
        n[i]=At<Node>(ui,0x1c+8*(i<3?2+i:5+i));
        if(!IsText(n[i]))return value;
        t[i]=At<Byte*>(n[i].entry,8);
        if(!(At<float>(t[i],8)>0.f && At<float>(t[i],8)<=20.f))return value;
    }
    const float shift=At<float>(t[2],8)*0.75f;
    float anchors[2];
    for(unsigned i=0;i<2;++i){
        float a=At<float>(t[i],0x18)-At<float>(t[2],0x18);
        float b=At<float>(t[i+3],0x18)-At<float>(t[5],0x18);
        if(!(a-b>=-shift-0.1f && a-b<=shift+0.1f))return value;
        anchors[i]=a<b?a:b;
    }
    for(unsigned i=0;i<6;++i)if(i%3!=2){
        float x=At<float>(t[i<3?2:5],0x18)+anchors[i%3]+((i<3)==first?shift:0.f);
        if(At<float>(t[i],0x18)!=x)AlignText(n[i],x,At<float>(t[i],0x30));
    }
    return value;
}