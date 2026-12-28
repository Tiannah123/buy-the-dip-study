"""Second, separate calculation in plain Python (no pandas). Must match study.py."""
import json, sys, datetime as dt
r=json.load(open(sys.argv[1]))["chart"]["result"][0]; q=r["indicators"]["quote"][0]; a=r["indicators"]["adjclose"][0]["adjclose"]
rows=[(dt.datetime.fromtimestamp(t,dt.timezone.utc).date(),o,c,x) for t,o,c,x in zip(r["timestamp"],q["open"],q["close"],a) if o and c and x and dt.datetime.fromtimestamp(t,dt.timezone.utc).date()<dt.date(2026,12,25)]
def trade(i): b=rows[i+1]; return rows[i+5][3]/(b[1]*b[3]/b[2])-1
allr=[trade(i) for i in range(len(rows)-5)]; got=[]; i=1
while i+5<len(rows):
    if rows[i][3]/rows[i-1][3]-1<=-0.02: got.append(trade(i)); i+=5
    else: i+=1
m=lambda v:sum(v)/len(v); b=m(allr)
print(len(got),"trades; average %.4f; wins %.4f; any week %.4f, wins %.4f; edge %.4f; without best 5: edge %.4f"%(m(got),m([g>0 for g in got]),b,m([g>0 for g in allr]),m(got)-b,m(sorted(got)[:-5])-b))
