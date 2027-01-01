static void styles(Byte* c) {
    if(!linked(c) || !active || !nameMatches(&cache.h,c))return;
    if(!restored && data.linked) {
        __builtin_memcpy(cache.equipment,data.gear,sizeof(cache.equipment));
        __builtin_memcpy(cache.presetTone,data.dyes,sizeof(cache.presetTone));
    }
    restored=true;
    unsigned sex=c[base+24]&1;
    if(sex!=data.sex) {
        for(unsigned i=0;i<120;++i){
            auto& l=i<40?cache.equipment[i]:data.gear[i];
            if(l.used==1)for(unsigned p=0;p<5;++p)
                l.donor[p]=Wardrobe::Mapped(p,l.donor[p],sex);
        }
        data.sex=sex;
    }
}
