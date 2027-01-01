"""Build PVG Atlas passenger geometry, collision contours, light sheets and sign atlases."""
import sys,time
from inside.core import *
from inside import kit as furniture,counters,halls,retail,navigation

def main():
    t=time.perf_counter()
    furniture.create_kit();counters.make();retail.furniture()
    a,b=halls.new_departures()
    if '--halls' in sys.argv:
        for d in [a,b]:
            lo=Deck(d.city+'2',d.city+' 2F',5.91,box(-229 if d==a else 354,1216,-103 if d==a else 489,1612),d.city)
            halls.assemble(d,lo);halls.ceiling(d)
    else:
        from inside import airport
        airport.fit(a,b)
    if 'T1B' in FLOORS:
        from inside import metro
        metro.decorate()
    from inside.people import refine_routes
    refine_routes()
    print('Placement %.1fs'%(time.perf_counter()-t),flush=True)
    for d in FLOORS.values():d.finish()
    navigation.navigation('--halls' not in sys.argv and '--inspect' not in sys.argv)
    if '--qa' in sys.argv:return
    navigation.generate()
    from inside import airside
    airside.save()
    if 'T1B' in FLOORS:
        from inside.ensemble import refresh
        refresh()
    if 'T1B' in FLOORS:
        import metro_clearance
        metro_clearance.make()
        metro_clearance.make(True)
    from inside import routing
    routing.make()
    print('Passenger build %.1fs'%(time.perf_counter()-t),flush=True)

if __name__=='__main__':main()

