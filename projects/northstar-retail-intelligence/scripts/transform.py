"""Small-data reference ETL, also embedded in the Fabric notebook. No external dependencies."""
import csv, datetime as dt, json
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

def money(n): return float(Decimal(str(n)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
def read_csv(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def transform(raw):
    dims={n:read_csv(Path(raw)/(n+'.csv')) for n in ['products','stores','customers','channels']}
    keys={'ProductKey':'products','StoreKey':'stores','CustomerKey':'customers','ChannelKey':'channels'}
    for k,n in keys.items():
        vals=[x[k] for x in dims[n]]
        if len(vals)!=len(set(vals)): raise ValueError('Duplicate dimension key: '+k)
    valid={k:{x[k] for x in dims[n]} for k,n in keys.items()}
    rows=read_csv(Path(raw)/'order_lines.csv');seen={};gold=[];reject=[];dups=0
    for row in rows:
        lid=row['LineID']
        if lid in seen:
            if row!=seen[lid]:raise ValueError('Conflicting duplicate: '+lid)
            dups+=1;continue
        seen[lid]=row
        try:
            date=dt.date.fromisoformat(row['OrderDate']);prom=dt.date.fromisoformat(row['PromisedDate']);delivery=dt.date.fromisoformat(row['DeliveredDate'])
            if not dt.date(2025,1,1)<=date<=dt.date(2026,12,31):raise ValueError('outside supported calendar')
            if not row['LineID'] or not row['OrderID']:raise ValueError('missing business key')
            q=int(row['Quantity']);ret=int(row['ReturnedQty']);discount=Decimal(row['DiscountPct'])
            if q<=0 or ret<0 or ret>q: raise ValueError('invalid quantity')
            if not 0<=discount<=100:raise ValueError('invalid discount')
            if delivery<date or prom<date:raise ValueError('invalid delivery date')
            for k in keys:
                if row[k] not in valid[k]:raise ValueError('unknown '+k)
            price=Decimal(row['UnitPrice']);cost=Decimal(row['UnitCost']);freight=Decimal(row['Freight'])
            if min(price,cost,freight)<0:raise ValueError('negative financial input')
        except (ValueError,ArithmeticError) as e:
            reject.append({**row,'Reason':str(e)});continue
        unit=price*(1-discount/100);gross=money(price*q);sales=money(unit*q);refund=money(unit*ret)
        net=money(Decimal(str(sales))-Decimal(str(refund)));cogs=money(cost*(q-ret));contribution=money(Decimal(str(net))-Decimal(str(cogs))-freight)
        gold.append({'LineID':lid,'OrderID':row['OrderID'],'DateKey':int(date.strftime('%Y%m%d')),**{k:int(row[k]) for k in keys},'Quantity':q,'ReturnedQty':ret,'GrossSales':gross,'DiscountAmount':money(Decimal(str(gross))-Decimal(str(sales))),'RefundAmount':refund,'NetRevenue':net,'NetCOGS':cogs,'Freight':float(freight),'Contribution':contribution,'ShippedOrder':int(row['ChannelKey']!='1'),'LateOrder':int(delivery>prom),'DeliveryDays':(delivery-date).days})
    if not gold:raise ValueError('No valid sales rows')
    dates=[];day=dt.date(2025,1,1)
    while day<=dt.date(2026,12,31):
        dates.append({'DateKey':int(day.strftime('%Y%m%d')),'Date':day.isoformat(),'Year':day.year,'Month':day.month,'MonthName':day.strftime('%b'),'YearMonth':day.strftime('%Y-%m'),'Quarter':'Q'+str((day.month-1)//3+1)});day+=dt.timedelta(days=1)
    tables={'FactSales':gold,'DimDate':dates}
    for k,n in keys.items():
        tables['Dim'+k.replace('Key','')]=[{a:(int(v) if a==k else float(v) if a in ['ListPrice','UnitCost'] else v) for a,v in x.items()} for x in dims[n]]
    quality=[{'Rule':'Source rows','Rows':len(rows)},{'Rule':'Accepted lines','Rows':len(gold)},{'Rule':'Exact duplicates removed','Rows':dups},{'Rule':'Quarantined lines','Rows':len(reject)}]
    tables['DataQuality']=quality
    return tables,reject

def write_csv(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)

def run():
    root=Path(__file__).resolve().parents[1];tables,reject=transform(root/'data/raw')
    for name,rows in tables.items():write_csv(root/'data/gold'/f'{name}.csv',rows)
    write_csv(root/'data/gold/quarantine.csv',reject)
    maps={n:{r[next(k for k in r if k.endswith('Key'))]:r for r in tables[n]} for n in ['DimProduct','DimStore','DimCustomer','DimChannel']}
    demo=[]
    for f in tables['FactSales']:
        demo.append({**f,'Date':str(f['DateKey'])[:4]+'-'+str(f['DateKey'])[4:6]+'-'+str(f['DateKey'])[6:],**{field:maps[d][f[key]][field] for d,key,fields in [('DimProduct','ProductKey',['Product','Category']),('DimStore','StoreKey',['Store','Region']),('DimCustomer','CustomerKey',['Customer','Segment']),('DimChannel','ChannelKey',['Channel'])] for field in fields}})
    payload={'meta':{'business':'Northstar Outfitters','synthetic':True,'seed':4096,'asOf':'2026-12-06','coverage':'2025-01-01 to 2026-11-30','grain':'One order line; delivery metrics use distinct orders'},'quality':tables['DataQuality'],'quarantine':reject,'rows':demo}
    (root/'dashboard/dist/data.json').write_text(json.dumps(payload,separators=(',',':')))
    totals={k:money(sum(Decimal(str(r[k])) for r in tables['FactSales'])) for k in ['NetRevenue','NetCOGS','Freight','Contribution','RefundAmount']}
    totals.update({'Orders':len({r['OrderID'] for r in demo}),'Lines':len(demo),'Rejected':len(reject),'Duplicates':next(r['Rows'] for r in tables['DataQuality'] if r['Rule']=='Exact duplicates removed')})
    (root/'data/expected_totals.json').write_text(json.dumps(totals,indent=2)+'\n');print(json.dumps(totals,indent=2))
if __name__=='__main__':run()
