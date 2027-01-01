"""Record road node membership to distinguish junctions from grade-separated crossings."""
from site_pvg import *
import osmium
def build():
    ways={}
    keep={int(f.uid[1:]) for f in F if f.uid.startswith('w') and f.h}
    proc=osmium.FileProcessor(str(DATA/'shanghai-20261225.osm.pbf'),osmium.osm.WAY).with_filter(osmium.filter.KeyFilter('highway'))
    for f in proc:
        if f.id in keep:ways['w'+str(f.id)]=[n.ref for n in f.nodes]
    assert len(ways)==len(keep)
    (QA/'roadnodes.json').write_text(json.dumps(ways,separators=(',',':')),'utf8')
    print('OSM ways with node IDs',len(ways),len({n for row in ways.values() for n in row}))
if __name__=='__main__':build()
