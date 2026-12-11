"""Check archived summary tables. No model execution and no field data."""
from pathlib import Path
import csv
from math import ceil, sqrt
from scipy.stats import t

path = Path(__file__).resolve().parent
def rows(num):
    with (path / f'Table_{num}.csv').open(encoding='utf-8', newline='') as f:
        return list(csv.reader(f))[1:]

def check(condition):
    if not condition:
        raise ValueError("Inconsistent counts or ordering in the input tables")

for j, scenario in enumerate(['Targeted','Backdoor']):
    matrix = [[int(v) for v in x[2:5]] for x in rows(5) if x[0]==scenario]
    paired = next(row for row in rows(1) if row[:2]==[scenario,'PUV-OT'])
    m=matrix
    cell=[sum(sum(row[1:]) for row in m[1:]),m[1][0]+m[2][0],sum(m[0][1:]),m[0][0]]
    check(cell==list(map(int,paired[2:6])))
    n=sum(cell)
    rd,hd=[sum(m[i])-sum(row[i] for row in m) for i in [1,2]]
    net=cell[1]-cell[2]
    check(net==rd+hd and net>0 and min(rd,hd)>=0)
    runs=[int(row[3+3*j]) for row in rows(6)]
    check(sum(runs)==net)
    print(scenario, 'N',n, 'excess',net,'repair',rd,'hold',hd)
    print('Total, repair, hold (pp)', *(round(100*v/n,4) for v in (net,rd,hd)))
    print('Repair share (%)', round(100*rd/net,4))
    print('Leave one run out (pp)',*[round(100*(net-d)/(n-n//len(runs)),4) for d in runs])
routes=rows(7)
check(all(sum(map(int,r[1:4]))==450 and int(r[2])+int(r[3])==int(r[4]) for r in routes[:-1]))
check([sum(int(r[i]) for r in routes[:-1]) for i in range(1,6)]==list(map(int,routes[-1][1:])))
print('Full, repair, hold, diverted, deployed',*routes[-1][1:])
errors={r[1]:[int(x.replace(',','')) for x in r[2:]] for r in rows(8) if r[0]=='Backdoor'}
print('PUV minus Replay, stream misses, false alarms, probe misses',
      *[x-y for x,y in zip(errors['PUV-OT'],errors['Replay-CL'])])
print('Planning only. SD (pp), complete sessions, anticipated half-width, scheduled sessions')
for sd in (10,15,20,25):
    def width(n):
        return t.ppf(.975,n-1)*sd/sqrt(n)
    n=next(n for n in range(3,1000) if width(n)<=5)
    print(sd,n,round(width(n),5),ceil(n/.90))
