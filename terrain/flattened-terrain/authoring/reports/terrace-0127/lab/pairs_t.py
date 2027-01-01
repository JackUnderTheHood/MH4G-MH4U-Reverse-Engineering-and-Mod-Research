"""Anchor the shared scene viewer to the exact approved ordinary resources."""
from eyes_t import *
def pairs():
    s=Assets()
    data={}
    for key,arc in [('Retail',s.clean),('Previous',s.prior),('Terrace',files(TARGET,s))]:
        views=directions(s,arc)
        fixed=cameras(s,read(arc,1,8))
        fixed.update(climb=views['front'],foothold=views['wall'])
        data[key]={'cameras':fixed,'closeViews':{i:views[i]for i in ['carcass','near','paint','westtoe','east','upper']},
                   'room':sha(arc['m01a08'])}
    return data
def once(p,value):
    data=(json.dumps(value,indent=2,allow_nan=False,default=encode)+'\n').encode()
    if not p.exists():p.write_bytes(data)
    check(p.read_bytes()==data,'Pair camera drift')
    print(sha(data))
if __name__=='__main__':
    once(REPORT/'checks/visibility.json',pairs())
