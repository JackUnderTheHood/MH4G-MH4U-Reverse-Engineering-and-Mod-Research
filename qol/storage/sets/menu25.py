"""Extend the regional read-only QoL table after the two box entries."""
def update(s,r):
    jp=r=='jpn'
    labels=['装備マイセット120枠','装备自定义套装120套'] if jp else ['120 Equip. Sets','120 sets équip.','120 sets de equipo','120 Ausr.-Sets','120 set equip.']
    hints=['装備マイセットを120枠に拡張。','最多登录120套装备。'] if jp else ['Save 120 equipment sets.','Sauvez 120 sets.','Guarda 120 conjuntos.','120 Sets speichern.','Salva 120 set.']
    def swap(a,b):
        nonlocal s
        assert s.count(a)==1,(r,a,s.count(a))
        s=s.replace(a,b)
    swap('static_cast<Id>(58)','static_cast<Id>(58), static_cast<Id>(59)')
    swap('item>=56 && item<=58','item>=56 && item<=59')
    for name,row in [('more',hints),('names',labels)]:
        head='static const char16_t* const '+name+'[2]['+str(len(row))+']='
        declaration=s[s.index(head):s.index(';',s.index(head))]
        extra=','.join('u"'+x+'"' for x in row)
        swap(declaration,declaration[:-1].replace('[2]','[3]',1)+',{'+extra+'}}')
    assert s.count('id==57 || id==58')==2
    return s.replace('id==57 || id==58','id>=57 && id<=59')
