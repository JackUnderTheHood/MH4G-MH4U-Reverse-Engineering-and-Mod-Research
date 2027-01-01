"""Resolve shared storage services and the 120-set routes from their owners."""
from pathlib import Path
here=Path(__file__).resolve().parent
def read(p):return p.read_text(encoding='utf8')
def compose(template,appearance):
    for name,p in [('sets',here/'set_routes.inc'),('slot access',here/'slot_access.inc'),('styles',appearance/'style_binding.inc')]:
        assert template.count("@"+name+"@")==1,name
        template=template.replace('@'+name+'@',read(p))
    return template
