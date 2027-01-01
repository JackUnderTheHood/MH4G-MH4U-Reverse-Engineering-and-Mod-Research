static Byte* gearRow(Byte* c,unsigned i) {
    if(i<40)return preset(c,i);
    return i<120 && Storage::linked(c)?Storage::data.rows[i-40]:nullptr;
}
static Look& gearLook(unsigned i) {return i<40?cache.equipment[i]:Storage::data.gear[i];}
static Word* gearTone(unsigned i) {return i<40?cache.presetTone[i]:Storage::data.dyes[i];}