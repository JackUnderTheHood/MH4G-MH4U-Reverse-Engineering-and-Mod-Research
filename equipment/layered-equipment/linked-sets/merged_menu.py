"""One equipped-item grid for both donor catalogs on the R2 item box."""
from pathlib import Path
def once(s,x,y):
    assert s.count(x)==1,(x,s.count(x))
    return s.replace(x,y)
def apply(src,r):
    j=r=='jpn'
    def patch(name,fn):
        p=src/name
        p.write_text(fn(p.read_text(encoding='utf8')),encoding='utf8')
    def rows(t):
        for old,new in [('LookGeometry(upper?7:5,upper);','LookGeometry(upper?6:5,upper);'),('comeBack(m,op+2)','comeBack(m,op+1)'),('comeBack(m,2+page.op)','comeBack(m,1+page.op)'),('comeBack(m,5)','comeBack(m,4)')]:
            t=once(t,old,new)
        a=t.index('static bool OutfitRow(unsigned row)')
        b=t.index('    QueueArtCursor(m);PaintExtra();return true;',a)
        s=t[a:b]
        for old,new in [
            ('row<2 || row==6','row==0 || row==5'),('row==5?bool(paintReady)','row==4?bool(paintReady)'),
            ('m[7]>=7','m[7]>=6'),('47,48,2,3,4,49,50','0,2,3,4,49,50'),('51,52,20,21,22,53,54','51,20,21,22,53,54'),
            ('LookGeometry(7,true)','LookGeometry(6,true)'),('i<7;++i','i<6;++i'),('i==6 && pending','i==5 && pending'),
            ('BoxArtLine(7,u"");','BoxArtLine(6,u"");BoxArtLine(7,u"");'),('m[7]==6 && pending','m[7]==5 && pending'),
            ('row<7?row:0','row<6?row:0'),('m[11]=7','m[11]=6'),('back.row>=7','back.row>=6'),
            ('reenter?3:back.row','reenter?2:back.row'),('if(row>=7)','if(row>=6)'),
            ('else if(row<2){','else if(row==0){'),('launchCatalog(lobby,m,row==1)','launchCatalog(lobby,m,false)'),
            ('else if(row<=4)','else if(row<=3)'),('loadPage(lobby,m,row-2,false)','loadPage(lobby,m,row-1,false)'),
            ('else if(row==5){','else if(row==4){')]:
            s=once(s,old,new)
        if not j:s=once(s,'b.feedback==9 && m[7]<2','b.feedback==9 && m[7]==0')
        t=t[:a]+s+t[b:]
        intro='        {u"装備中の武器・防具を選択",u"选择已穿戴的武器或防具"},' if j else '        {u"Choose worn gear",u"Choisir une pièce portée",u"Elige equipo en uso",u"Ausrüstung wählen",u"Scegli un pezzo in uso"},'
        strings=t.index('const char16_t* ExtraText(unsigned key) {')
        begin=t.index('        {u"防具の外見を選択"' if j else '        {u"Choose layered armor"',strings)
        return t[:begin]+intro+t[t.index('\n',begin):]
    def equipment(t):
        # This executes only after the fitting editor has taken its private
        # part route. A previous weapon search must never constrain armor.
        a='    if (slot >= capacity) return true;\n    if (weaponPage) {'
        s='''    if (slot >= capacity) return true;
    const unsigned chosen=character[Cabinet::inventory+slot*28];
    if (!chosen || chosen==6 || chosen>20) {
        SetText(equipmentTitle, ExtraText(0));
        return true;
    }
    weaponPage = chosen>=7;
    if (weaponPage) {'''
        return once(t,a,s)
    if j:
        patch('menu.cpp',rows)
        patch('menu.cpp',equipment)
        patch('menu.cpp',lambda t:once(once(t,'SetText(label, weaponPage ? weaponTitle[language] : pageTitle[language]);','SetText(label, Fitting::edit.selecting ? (weaponPage ? weaponTitle[language] : pageTitle[language]) : ExtraText(0));'),'SetText(equipmentTitle, weaponPage ? weaponTitle[language] : pageTitle[language]);','SetText(equipmentTitle, ExtraText(0));'))
    else:
        patch('valor_box.inc',rows)
        patch('equipment.inc',equipment)
        patch('box.hpp',lambda t:once(t,'DrawText(label, PageTitle());','DrawText(label, Fitting::edit.selecting ? PageTitle() : ExtraText(0));'))
        patch('grid_layout.inc',lambda t:once(t,'SetText(equipmentTitle, PageTitle());','SetText(equipmentTitle, ExtraText(0));'))
