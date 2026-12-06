"""Deterministic synthetic source generator. Standard library only; no customer PII."""
from pathlib import Path
import csv, random, datetime as dt
ROOT=Path(__file__).resolve().parents[1]
SEED=4096

def write_csv(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def generate():
    r=random.Random(SEED)
    stores=[{'StoreKey':i+1,'Store':n,'Region':reg} for i,(n,reg) in enumerate([('Dallas','South'),('Austin','South'),('Denver','West'),('Phoenix','West'),('Chicago','Central'),('Minneapolis','Central'),('Atlanta','East'),('Charlotte','East')])]
    products=[]
    for c,(cat,base,names) in enumerate([('Trail',95,['Trail shoes','Trekking poles','Daypack','Rain shell','Hydration pack','Hiking socks']),('Camp',145,['Dome tent','Sleeping bag','Camp stove','Lantern','Sleeping mat','Camp chair']),('Everyday',55,['Fleece jacket','Travel bag','Water bottle','Merino tee','Cap','Utility shorts']),('Winter',180,['Insulated jacket','Snow boots','Thermal layer','Ski gloves','Snow pants','Wool beanie'])]):
        for j,n in enumerate(names): products.append({'ProductKey':len(products)+1,'Product':n,'Category':cat,'ListPrice':round(base*(.45+j*.18),2),'UnitCost':round(base*(.45+j*.18)*(.49+r.random()*.12),2)})
    customers=[{'CustomerKey':i,'Customer':'Customer '+str(i).zfill(4),'Segment':r.choices(['Explorer','Family','Pro'],[5,3,2])[0]} for i in range(1,501)]
    channels=[{'ChannelKey':1,'Channel':'Store'},{'ChannelKey':2,'Channel':'Web'},{'ChannelKey':3,'Channel':'Marketplace'}]
    sources={'products':products,'stores':stores,'customers':customers,'channels':channels}
    lines=[];oid=0
    start=dt.date(2025,1,1);end=dt.date(2026,11,30)
    for daynum in range((end-start).days+1):
        day=start+dt.timedelta(days=daynum)
        n=r.randint(11,19)+(6 if day.year==2026 else 0)+(7 if day.month in (6,7,11) else 0)
        for _ in range(n):
            oid+=1;store=r.choice(stores);cust=r.choice(customers);channel=r.choices(channels,[3,5,2])[0];count=r.randint(1,3)
            isweb=channel['ChannelKey']!=1
            late=isweb and r.random() < (.28 if store['Region']=='West' and day.year==2026 and day.month>=7 else .09)
            promised=day+dt.timedelta(days=4 if isweb else 0)
            delivered=promised+dt.timedelta(days=r.randint(1,4) if late else (-r.randint(0,2) if isweb else 0))
            delivered=min(delivered,dt.date(2026,12,6))  # Completed demo snapshot cutoff.
            shipping=round(r.uniform(6,14)*(1.3 if day.year==2026 else 1),2) if isweb else 0
            for li in range(count):
                p=r.choice(products);qty=r.randint(1,3)
                discount=r.choice([0,0,5,10,15])+(10 if day.year==2026 and channel['Channel']=='Marketplace' else 0)
                returned=r.randint(1,qty) if r.random() < (.12 if p['Category']=='Winter' and channel['Channel']=='Web' else .045) else 0
                lines.append({'LineID':f'L{oid:06d}-{li+1}','OrderID':f'O{oid:06d}','OrderDate':day.isoformat(),'ProductKey':p['ProductKey'],'StoreKey':store['StoreKey'],'CustomerKey':cust['CustomerKey'],'ChannelKey':channel['ChannelKey'],'Quantity':qty,'ReturnedQty':returned,'UnitPrice':p['ListPrice'],'UnitCost':p['UnitCost'],'DiscountPct':discount,'Freight':round(shipping/count,2),'PromisedDate':promised.isoformat(),'DeliveredDate':delivered.isoformat()})
    # Duplicate exports and malformed records are deliberate teaching fixtures.
    lines.extend(dict(x) for x in lines[:12])
    for i in range(9):
        bad=dict(lines[100+i]);bad['LineID']=f'BAD{i+1:03d}'
        if i<3: bad['Quantity']=-1
        elif i<6: bad['ProductKey']=999
        else: bad['OrderDate']='not-a-date'
        lines.append(bad)
    for name,rows in sources.items(): write_csv(ROOT/'data/raw'/f'{name}.csv',rows)
    write_csv(ROOT/'data/raw/order_lines.csv',lines)
    print(f'Generated {oid:,} orders, {len(lines):,} raw lines; seed={SEED}')
if __name__=='__main__':generate()
