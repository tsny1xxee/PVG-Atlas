"""Assemble static fleet instances and service sets. Positions are an illustrative apron arrangement."""
from standplan import *
def bay_data(b):
    def rnd(p):return np.round(p,5).tolist()
    row=dict(ref=b.ref,source=b.source,site=b.site,marker=b.marker,nose=rnd(b.p),heading=round(b.heading,6),out=rnd(b.out),fixed=b.fixed,
             contact=b.contact,display_ref=b.marked,occupied=b.occupied,wide=b.big,parking_template=b.key)
    if b.contact:row.update(anchor=rnd(b.anchor),pivot=rnd(b.pivot),door=rnd(b.door) if b.occupied else None)
    if b.occupied:row.update(aircraft=b.key,at=rnd([*b.origin,render_height(b.key)]))
    return row
def airframes(s,bs):
    import_fleet(s)
    for b in bs:
        if b.occupied:s.place('Fleet/'+b.key,*b.origin,render_height(b.key),b.heading)
    s.info['bays']=[bay_data(b) for b in bs]
def main():
    s=Scene('Flightline')
    bs=layout()
    airframes(s,bs)
    from services import service_cars
    service_cars(s,bs)
    s.save()
if __name__=='__main__':main()
