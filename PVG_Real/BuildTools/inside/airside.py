"""Single source for which self-boarding readers are linked to parked aircraft."""
from functools import lru_cache
import json,re
from pathlib import Path
root=Path(__file__).resolve().parents[2]
@lru_cache(None)
def occupied():
    doc=root/'Model'/'Flightline.json'
    if not doc.is_file():return {}
    links={int(b['ref']):b for b in json.loads(doc.read_bytes())['metadata']['bays']
            if b['occupied'] and b['contact'] and not b['aircraft'].startswith('AC_B77F')}
    # Use the same A350 at these domestic gates, with the project's domestic
    # livery. Stand axis, L1 socket and fuselage dimensions are unchanged.
    for n in (10,12):
        if n in links and links[n]['aircraft']=='AC_A359_AF':
            links[n]=dict(links[n],aircraft='AC_A359_MU')
    return links
def stands(code):
    for key in code.split('/'):
        key=key.strip()
        if not key:continue
        num=int(re.sub(r'\D','',key))
        if num in occupied():yield key,occupied()[num]
PORTALS=[]
def register(d,f,code,small,remote,cap):
    links=[] if remote else list(stands(code))
    if links:
        PORTALS.append(dict(deck=d.id,keys=[g for g,b in links],group=code,city=d.city,
                            center=[round(float(x),6) for x in f.pt()],angle=round(f.a,7),
                            small=bool(small),height=cap))
    return links
def save():
    name=root/'Survey'/'Inside'/'Readers.json'
    name.write_text(json.dumps(PORTALS,ensure_ascii=False,indent=1),'utf8')
