"""One fictional timetable across FIDS, podium and belt panels. No live flight data."""
from functools import lru_cache
from inside.core import BUILD,file_json
LEADS=[
  '9 10 H105 12 H102 H147 1 H119 7 5 14 H123 8 H136 11 15',
  '17 G135 19 22 G120 G119 21 23 24 18 20 G140 27 G101 16 32',
  'C77 H183 C59 C60 C69 C73 H150 H170 C79 H189 C94 C64 C82 C98 H148 C71',
  'G171 D73 D75 D80 D88 G150 G167 D82 D59 D65 D69 D60 G190 D90 D61 G151']
QUEUE=[s.split() for s in LEADS]
BELTS=[list(range(1,9)),list(range(9,20)),list(range(34,45)),list(range(20,34))]
def zone(g):
    p='' if g.isdigit() else g[0]
    n=int(g[len(p):])
    if p in ('C','D'):return 2+int(p=='D')
    if p in ('H','G'):
        return 2*int(148<=n<=190 or n>=600)+int(p=='G')
    return int(16<=n<=32 or 208<=n<=216)
def area(num):return next(i for i,group in enumerate(BELTS) if num in group)
def stamp(minutes):return f'{minutes//60:02d}:{minutes%60:02d}'
def prefix(idx,j):return (('MU','MU','FM','MU','FM'),('CA','CZ','HO','9C','CA'))[idx//2][j%5]
def depart(g):
    idx=zone(g)
    n=int(g) if g.isdigit() else int(g[1:])
    seq=QUEUE[idx].index(g) if g in QUEUE[idx] else 16+n%31
    # Distinct numbers across the four terminal/region columns, including bus gates.
    flight=prefix(idx,seq)+str((1000,3000,5000,7000)[idx]+n+(769 if g[0] in 'HG' else 0))
    tm=530+seq*5
    from inside.airside import occupied
    b=occupied().get(n)
    if b:flight=b['aircraft'].split('_')[-1]+flight[2:]
    state='正在登机' if b else '候机' if seq<8 else '办理值机'
    city=(n*5+idx*3+seq)%12
    if b and idx%2:
        _,model,operator=b['aircraft'].split('_')
        if operator=='AF':city=1
        elif model in ('C919','B738','A20N','A21N'):
            city=(0,4,5,6,8,10)[(n*11+seq*2+idx)%6]
        elif model in ('A333','A359','B789'):
            city=(1,2,3,7,9,11,0,6)[(n+seq*2+idx)%8]
    if g=='10':city=3
    if g=='12':city=0
    return flight,idx,city,stamp(tm),state

def arrive(belt):
    idx=area(belt);seq=BELTS[idx].index(belt)
    flight=prefix(idx,seq+3)+str(9000+37+13*belt)
    state='行李到达' if seq<3 else '已到达' if seq<5 else '即将到达' if seq<9 else '途中'
    return flight,idx,(belt*5+idx)%12,stamp(478+6*seq),state
def listing(idx,arrival=False):
    items=BELTS[idx] if arrival else QUEUE[idx]
    rows=[]
    for key in items:
        flight,bank,city,tm,state=arrive(key) if arrival else depart(key)
        assert bank==idx
        rows.append([tm,flight,city,('T2' if idx>1 else 'T1'),str(key),state])
    return rows
def verify(places):
    gates=sorted({s['id'].split('_')[-1] for s in places if s['type']=='gate'})
    belts=sorted(int(s['id'][4:]) for s in places if s['id'].startswith('belt') and s['id'][4:].isdigit())
    assert all(set(keys)<=set(gates) for keys in QUEUE)
    assert sorted(b for group in BELTS for b in group)==belts
    departures={g:depart(g) for g in gates}
    arrivals={n:arrive(n) for n in belts}
    assert len({r[0] for r in [*departures.values(),*arrivals.values()]})==len(departures)+len(arrivals)
    file_json(BUILD/'Timetable.json',dict(simulated=True,gates=departures,belts=arrivals),True)
