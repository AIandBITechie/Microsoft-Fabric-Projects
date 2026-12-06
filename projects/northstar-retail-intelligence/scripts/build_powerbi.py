"""Generate an editable PBIP + PBIR report and import semantic model from the gold contract."""
import csv,json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'powerbi';BASE='https://developer.microsoft.com/json-schemas/'
def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2)+'\n')
def schema(p):return BASE+p+'/schema.json'
def expr(v):return {'expr':{'Literal':{'Value':v}}}
def col(t,c):return {'Column':{'Expression':{'SourceRef':{'Entity':t}},'Property':c}}
def meas(m):return {'Measure':{'Expression':{'SourceRef':{'Entity':'FactSales'}},'Property':m}}
measures={
'Net Revenue':('SUM(FactSales[NetRevenue])','$#,0;($#,0);$0'),
'Contribution':('SUM(FactSales[ContributionAmount])','$#,0;($#,0);$0'),
'Contribution Margin':('DIVIDE([Contribution], [Net Revenue])','0.0%'),
'Orders':('DISTINCTCOUNT(FactSales[OrderID])','#,0'),
'Units':('SUM(FactSales[Quantity])','#,0'),
'Net COGS':('SUM(FactSales[NetCOGS])','$#,0'),
'Freight':('SUM(FactSales[FreightAmount])','$#,0'),
'Discounts':('SUM(FactSales[DiscountAmount])','$#,0'),
'Refunds':('SUM(FactSales[RefundAmount])','$#,0'),
'AOV':('DIVIDE([Net Revenue], [Orders])','$#,0.00'),
'Returned Orders':('CALCULATE([Orders], KEEPFILTERS(FactSales[ReturnedQty] > 0))','#,0'),
'Return Rate':('DIVIDE([Returned Orders], [Orders])','0.0%'),
'Shipped Orders':('CALCULATE([Orders], KEEPFILTERS(FactSales[ShippedOrder] = 1))','#,0'),
'Late Orders':('CALCULATE([Orders], KEEPFILTERS(FactSales[ShippedOrder] = 1), KEEPFILTERS(FactSales[LateOrder] = 1))','#,0'),
'On Time Rate':('IF([Shipped Orders] > 0, 1 - DIVIDE([Late Orders], [Shipped Orders]))','0.0%'),
'Active Customers':('DISTINCTCOUNT(FactSales[CustomerKey])','#,0'),
'Repeat Buyers':('COUNTROWS(FILTER(VALUES(FactSales[CustomerKey]), CALCULATE([Orders]) > 1))','#,0'),
'Repeat Buyer Rate':('DIVIDE([Repeat Buyers], [Active Customers])','0.0%'),
'Revenue per Customer':('DIVIDE([Net Revenue], [Active Customers])','$#,0'),
'Accepted Lines':('COUNTROWS(FactSales)','#,0')}

def main():
    tables=[];contracts={}
    for p in sorted((ROOT/'data/gold').glob('*.csv')):
        if p.stem=='quarantine':continue
        rows=list(csv.DictReader(p.open()));names=list(rows[0]);types={}
        for k,v in rows[0].items():
            if k=='Date':typ='dateTime'
            elif k.endswith('Key') or k in ['Quantity','ReturnedQty','ShippedOrder','LateOrder','DeliveryDays','Year','Month','Rows']:typ='int64'
            elif k in ['ListPrice','UnitCost','GrossSales','DiscountAmount','RefundAmount','NetRevenue','NetCOGS','Freight','Contribution']:typ='decimal'
            else:typ='string'
            types[k]=typ
        contracts[p.stem]=types
        mtypes={'dateTime':'type date','int64':'Int64.Type','decimal':'Currency.Type','string':'type text'}
        conv=', '.join('{"'+k+'", '+mtypes[t]+'}' for k,t in types.items())
        m=f'''let
    Raw = if SourceMode = "Fabric" then Sql.Database(FabricServer, FabricDatabase){{[Schema="dbo", Item="{p.stem.lower()}"]}}[Data]
          else Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "/{p.name}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Raw, {{{conv}}}, "en-US")
in Typed'''
        columns=[]
        for k,t in types.items():
            display_name=k+'Amount' if p.stem=='FactSales' and k in ['Contribution','Freight'] else k
            c={'name':display_name,'dataType':t,'sourceColumn':k,'summarizeBy':'none','lineageTag':str(uuid.uuid5(uuid.NAMESPACE_URL,p.stem+'.'+k))}
            if k.endswith('Key'):c['isHidden']=True
            if t=='decimal':c['formatString']='$#,0.00;($#,0.00)'
            if t=='dateTime':c['formatString']='yyyy-MM-dd'
            if p.stem=='DimDate' and k=='MonthName':c['sortByColumn']='Month'
            columns.append(c)
        t={'name':p.stem,'columns':columns,'partitions':[{'name':p.stem,'mode':'import','source':{'type':'m','expression':m.splitlines()}}]}
        if p.stem=='FactSales':t['measures']=[{'name':n,'expression':dax,'formatString':fmt,'displayFolder':'Business metrics','description':'See docs/metric-contract.md for grain and exclusions.'} for n,(dax,fmt) in measures.items()]
        tables.append(t)
    params=[]
    for name,value in [('DataFolder','C:/Northstar/data/gold'),('SourceMode','Local'),('FabricServer','REPLACE_WITH_SQL_ENDPOINT'),('FabricDatabase','REPLACE_WITH_LAKEHOUSE_NAME')]:
        params.append({'name':name,'kind':'m','expression':json.dumps(value)+' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'})
    model={'name':'Northstar','compatibilityLevel':1600,'model':{'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3','sourceQueryCulture':'en-US','tables':tables,'expressions':params,'relationships':[{'name':str(uuid.uuid5(uuid.NAMESPACE_URL,'northstar'+d)),'fromTable':'FactSales','fromColumn':d+'Key','toTable':'Dim'+d,'toColumn':d+'Key','crossFilteringBehavior':'oneDirection'} for d in ['Date','Product','Store','Customer','Channel']], 'roles':[{'name':'SouthRegionExample','modelPermission':'read','tablePermissions':[{'name':'DimStore','filterExpression':'[Region] = "South"'}]}]}}
    save(OUT/'Northstar.SemanticModel/model.bim',model)
    save(OUT/'Northstar.SemanticModel/definition.pbism',{'$schema':schema('fabric/item/semanticModel/definitionProperties/1.0.0'),'version':'4.0','settings':{}})
    save(OUT/'Northstar.pbip',{'$schema':schema('fabric/pbip/pbipProperties/1.0.0'),'version':'1.0','artifacts':[{'report':{'path':'Northstar.Report'}}],'settings':{'enableAutoRecovery':True}})
    report=OUT/'Northstar.Report';save(report/'definition.pbir',{'$schema':schema('fabric/item/report/definitionProperties/2.0.0'),'version':'4.0','datasetReference':{'byPath':{'path':'../Northstar.SemanticModel'}}})
    save(report/'definition/version.json',{'$schema':schema('fabric/item/report/definition/versionMetadata/1.0.0'),'version':'4.0.0'})
    save(report/'definition/report.json',{'$schema':schema('fabric/item/report/definition/report/3.0.0'),'themeCollection':{}})
    pages=[('overview','01 Executive overview'),('sales','02 Sales & margin'),('fulfillment','03 Fulfillment'),('customers','04 Customers'),('quality','05 Data quality — full batch'),('details','06 Order-line explorer')]
    save(report/'definition/pages/pages.json',{'$schema':schema('fabric/item/report/definition/pagesMetadata/1.0.0'),'pageOrder':[x[0] for x in pages],'activePageName':'overview'})
    count=0
    for name,title in pages:
        folder=report/'definition/pages'/name
        save(folder/'page.json',{'$schema':schema('fabric/item/report/definition/page/2.0.0'),'name':name,'displayName':title,'displayOption':'FitToPage','height':900,'width':1440,'objects':{'background':[{'properties':{'color':{'solid':{'color':expr("'#F4F7FA'")}},'transparency':expr('0D')}}]}})
        n=0
        def visual(kind,title,x,y,w,h,fields,sync=None):
            nonlocal n,count
            n+=1;count+=1;vn=name+'_'+str(n).zfill(2)
            query={role:{'projections':[{'field':field,'queryRef':ref,'nativeQueryRef':ref.split('.')[-1]} for field,ref in fs]} for role,fs in fields.items()}
            v={'visualType':kind,'query':{'queryState':query},'visualContainerObjects':{'title':[{'properties':{'show':expr('true'),'text':expr("'"+title.replace("'","''")+"'"),'fontSize':expr('13D'),'fontColor':{'solid':{'color':expr("'#183044'")}}}}], 'background':[{'properties':{'show':expr('true'),'color':{'solid':{'color':expr("'#FFFFFF'")}},'transparency':expr('0D')}}]}}
            if sync:v['syncGroup']={'groupName':sync,'fieldChanges':True,'filterChanges':True}
            save(folder/'visuals'/vn/'visual.json',{'$schema':schema('fabric/item/report/definition/visualContainer/2.4.0.0').replace('2.4.0.0','2.4.0'),'name':vn,'position':{'x':x,'y':y,'z':n,'width':w,'height':h,'tabOrder':n},'visual':v})
        def c(t,k):return (col(t,k),t+'.'+k)
        def m(k):return (meas(k),'FactSales.'+k)
        if name!='quality':
            for i,(t,k) in enumerate([('DimDate','YearMonth'),('DimStore','Region'),('DimChannel','Channel'),('DimProduct','Category')]):visual('slicer',k,20+i*355,15,335,90,{'Values':[c(t,k)]},k)
            cards={'fulfillment':['On Time Rate','Late Orders','Shipped Orders','Freight'],'customers':['Active Customers','Repeat Buyers','Repeat Buyer Rate','Revenue per Customer']}.get(name,['Net Revenue','Contribution','Contribution Margin','Orders'])
            for i,k in enumerate(cards):visual('card',k,20+i*355,125,335,120,{'Values':[m(k)]})
        if name=='overview':
            visual('lineChart','Monthly net revenue and contribution',20,265,850,290,{'Category':[c('DimDate','YearMonth')],'Y':[m('Net Revenue'),m('Contribution')]})
            visual('clusteredBarChart','Revenue by category',890,265,530,290,{'Category':[c('DimProduct','Category')],'Y':[m('Net Revenue')]})
            visual('clusteredBarChart','Contribution by region',20,575,700,300,{'Category':[c('DimStore','Region')],'Y':[m('Contribution')]})
            visual('tableEx','Channel performance',740,575,680,300,{'Values':[c('DimChannel','Channel'),m('Net Revenue'),m('Contribution Margin'),m('Return Rate'),m('On Time Rate')]})
        elif name=='sales':
            visual('clusteredBarChart','Contribution by channel',20,265,690,260,{'Category':[c('DimChannel','Channel')],'Y':[m('Contribution')]})
            visual('clusteredBarChart','Margin by category',730,265,690,260,{'Category':[c('DimProduct','Category')],'Y':[m('Contribution Margin')]})
            visual('tableEx','Product economics — order counts are not additive',20,545,1400,330,{'Values':[c('DimProduct','Product'),m('Orders'),m('Net Revenue'),m('Discounts'),m('Refunds'),m('Contribution'),m('Contribution Margin')]})
        elif name=='fulfillment':
            visual('clusteredBarChart','On-time rate by region',20,265,690,260,{'Category':[c('DimStore','Region')],'Y':[m('On Time Rate')]})
            visual('clusteredBarChart','On-time rate by channel',730,265,690,260,{'Category':[c('DimChannel','Channel')],'Y':[m('On Time Rate')]})
            visual('tableEx','Order delivery detail — LateOrder 1 means late',20,545,1400,330,{'Values':[c('FactSales','OrderID'),c('DimStore','Store'),c('DimChannel','Channel'),c('FactSales','LateOrder'),c('FactSales','DeliveryDays'),m('Freight')]})
        elif name=='customers':
            visual('clusteredBarChart','Revenue by customer segment',20,265,690,260,{'Category':[c('DimCustomer','Segment')],'Y':[m('Net Revenue')]})
            visual('clusteredBarChart','Return rate by segment',730,265,690,260,{'Category':[c('DimCustomer','Segment')],'Y':[m('Return Rate')]})
            visual('tableEx','Anonymous customer economics',20,545,1400,330,{'Values':[c('DimCustomer','Customer'),c('DimCustomer','Segment'),m('Orders'),m('Net Revenue'),m('Contribution'),m('Return Rate')]})
        elif name=='quality':
            visual('tableEx','Full-batch audit — independent of sales filters',20,30,900,500,{'Values':[c('DataQuality','Rule'),c('DataQuality','Rows')]})
        else:
            visual('tableEx','Order-line ledger — use slicers or select an order',20,265,1400,610,{'Values':[c('FactSales','OrderID'),c('FactSales','LineID'),c('DimDate','Date'),c('DimProduct','Product'),c('DimStore','Store'),c('DimChannel','Channel'),c('FactSales','Quantity'),c('FactSales','ReturnedQty'),m('Net Revenue'),m('Contribution')]})
    save(OUT/'Northstar-theme.json',{'name':'Northstar','dataColors':['#007E7C','#D58436','#355B83','#7FBFA7','#986D9E'],'background':'#F4F7FA','foreground':'#183044','tableAccent':'#007E7C'})
    save(ROOT/'docs/table-contract.json',contracts)
    (OUT/'measures.dax').write_text('\n\n'.join(n+' =\n'+d for n,(d,_) in measures.items())+'\n')
    print(f'Built {len(pages)} pages, {count} visuals, {len(measures)} measures, {len(tables)} tables.')
if __name__=='__main__':main()
