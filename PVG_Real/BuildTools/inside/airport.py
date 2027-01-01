"""Assemble the passenger precinct against the original airport footprint."""
from inside.core import *
from inside import halls,arrivals as arr,interchange,east,exhibits,gates
from inside.structure import civic,outside,partitions
def fit(a,b):
    import sys
    arr.baggage_kit();exhibits.pod_kit()
    a1,m,b1=arr.prepare()
    soffit=east.mf_envelope()
    sh.prepare(soffit)
    m.soffits=[(soffit,2.976)]
    arr.connection(a1,m,True);arr.connection(b1,m,False)
    for d in a,b:halls.assemble(d,m)
    arr.reclaim(a1,True);arr.reclaim(m,False)
    arr.curb(a1,True);arr.curb(b1,False);arr.west_transfer(m,a1)
    interchange.make(m,b1)
    east.domestic(m,b)
    mf=east.mezzanine(m)
    gates.departure_piers(a,b)
    east.c_pier(m,b,mf)
    if '--main' not in sys.argv:
        from inside import satellites
        satellites.assemble(a,b,m,a1,b1,mf)
        from inside import remote
        remote.prepare(a,b,m,a1,b1)
    for d in a,b:halls.ceiling(d)
    east.ceiling(m,b,mf)
    # False ceilings follow actual stair openings. Perimeter walls close service volumes.
    civic(a1,a1.slabs,4.948,(7.253,7.853),m.holes,warm=True,lampstyle='disk')
    civic(b1,b1.slabs,4.867,(7.253,7.853),m.holes,lampstyle='rail')
    civic(m,m.slabs.intersection(box(-324.,725.,-102.998,2101.)),5.272,(7.746,7.759),a.holes,lampstyle='rail')
    for d,x,y0,y1,x2 in [(a1,-229.07,1215.66,1612.71,-103.387),(b1,403.179,1209.49,1618.96,353.604)]:
        if d==a1:d.barrier((x,y0),(x,y1),5.516)
        for yy in (y0,y1):d.barrier((x,yy),(x2,yy),5.451)
    for y in (1215.18,1603.76):m.barrier((-293.509,y),(-193.93,y),5.79)
    for y in (1214.65,1612.68):m.barrier((-154.47,y),(-103.07,y),5.79)
    for y in (1208.07,1620.08):m.barrier((353.55,y),(491.45,y),6.716)
    for y0,y1 in [(1208.,1256.294),(1561.47,1620.2)]:m.barrier((490.792,y0),(490.792,y1),6.748)
    arr.finish_galleries(a1,m)
    if '--main' not in sys.argv:
        from inside import amenities
        amenities.build()
    file_json(BUILD/'BoardingAlignment.json',MEASURE,True)

