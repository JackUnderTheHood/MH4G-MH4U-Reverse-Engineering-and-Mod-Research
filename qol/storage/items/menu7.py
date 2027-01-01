"""Add read-only storage rows to the existing third QoL page without allocating settings bits."""
def update(t,r):
    jp=r=='jpn'
    ix='lang==2?1:0' if jp else 'lang>=1 && lang<=5?lang-1:0'
    names=([['アイテムBOX 30ページ','道具箱30页'],['装備BOX 30ページ','装备箱30页']] if jp else [
        ['Item Box 30 Pages','Coffre objets 30 p.','Baúl objetos 30 p.','Objektbox 30 S.','Box oggetti 30 p.'],
        ['Equip Box 30 Pages','Équipement 30 p.','Baúl equipo 30 p.','Ausrüstung 30 S.','Box equip. 30 p.']])
    hints=([['アイテムを3000枠まで収納。','道具箱扩展至3000格。'],['装備を3000枠まで収納。','装备箱扩展至3000格。']] if jp else [
        ['Store up to 3000 stacks.','3000 piles d\'objets.','3000 pilas de objetos.','3000 Objektstapel.','3000 pile di oggetti.'],
        ['Store up to 3000 pieces.','3000 équipements.','3000 piezas de equipo.','3000 Ausrüstungsteile.','3000 pezzi di equip.']])
    def table(rows):
        return '{'+','.join('{'+','.join('u"'+s+'"' for s in row)+'}' for row in rows)+'}'
    def once(a,b):
        nonlocal t
        assert t.count(a)==1,(a,t.count(a))
        t=t.replace(a,b)
    once('static_cast<Id>(56)','static_cast<Id>(56), static_cast<Id>(57), static_cast<Id>(58)')
    once('item == fixedId || item==56','item == fixedId || (item>=56 && item<=58)')
    start='static const char16_t* Description(unsigned id, unsigned lang) {'
    once(start,start+"""
    if(id==57 || id==58){
        static const char16_t* const more[2][%d]=%s;
        return more[id-57][%s];
    }"""%(len(names[0]),table(hints),ix))
    target='        if(id==56) {'
    once(target,"""        if(id==57 || id==58) {
            static const char16_t* const names[2][%d]=%s;
            OptionText(painted.names[i],panel.names[i],names[id-57][%s],white);
            OptionText(painted.values[i],panel.values[i],TextOf(On,lang),green);
            continue;
        }
"""%(len(names[0]),table(names),ix)+target)
    return t
