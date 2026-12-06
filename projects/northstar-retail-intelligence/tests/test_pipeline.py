import csv,json,sys,tempfile,shutil,unittest,hashlib
from pathlib import Path
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from transform import transform,read_csv,write_csv

class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.tables,cls.reject=transform(ROOT/'data/raw')
    def test_fixed_baseline_and_row_accounting(self):
        f=self.tables['FactSales'];q={r['Rule']:r['Rows'] for r in self.tables['DataQuality']}
        self.assertEqual((len(f),len(self.reject),q['Exact duplicates removed']),(27788,9,12))
        self.assertEqual(q['Source rows'],len(f)+len(self.reject)+q['Exact duplicates removed'])
        self.assertEqual(len({r['OrderID'] for r in f}),13812)
        expected={'NetRevenue':'5263723.24','NetCOGS':'3121875.14','Freight':'111789.60','Contribution':'2030058.50','RefundAmount':'257354.63'}
        for key,value in expected.items():self.assertEqual(sum(Decimal(str(r[key])) for r in f),Decimal(value))
    def test_exact_money_identity_and_foreign_keys(self):
        f=self.tables['FactSales']
        self.assertEqual(len(f),len({r['LineID'] for r in f}))
        for d in ['Date','Product','Store','Customer','Channel']:
            key=d+'Key';keys={r[key] for r in self.tables['Dim'+d]}
            self.assertTrue(all(r[key] in keys for r in f))
        for r in f:self.assertEqual(Decimal(str(r['NetRevenue']))-Decimal(str(r['NetCOGS']))-Decimal(str(r['Freight'])),Decimal(str(r['Contribution'])))
    def test_rejections_explain_bad_source(self):
        reasons={r['Reason'] for r in self.reject}
        self.assertIn('invalid quantity',reasons);self.assertIn('unknown ProductKey',reasons)
        self.assertTrue(any('Invalid isoformat' in x for x in reasons))
        self.assertTrue(all(r['LineID'].startswith('BAD') for r in self.reject))
    def test_partial_and_full_refund_cent_rounding(self):
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/'raw';shutil.copytree(ROOT/'data/raw',raw)
            row=read_csv(raw/'order_lines.csv')[0]
            row.update(Quantity='2',ReturnedQty='1',UnitPrice='10.01',UnitCost='4.25',DiscountPct='5',Freight='3.01')
            write_csv(raw/'order_lines.csv',[row]);tables,reject=transform(raw)
            actual=tables['FactSales'][0]
            self.assertEqual([actual[k] for k in ['GrossSales','DiscountAmount','RefundAmount','NetRevenue','NetCOGS','Contribution']],[20.02,1.0,9.51,9.51,4.25,2.25])
            row['ReturnedQty']='2';write_csv(raw/'order_lines.csv',[row]);tables,_=transform(raw)
            self.assertEqual(tables['FactSales'][0]['NetRevenue'],0)
            self.assertEqual(tables['FactSales'][0]['Contribution'],-3.01)
    def test_conflicting_duplicate_fails(self):
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/'raw';shutil.copytree(ROOT/'data/raw',raw)
            rows=read_csv(raw/'order_lines.csv');bad=dict(rows[0]);bad['UnitPrice']='999';rows.append(bad)
            write_csv(raw/'order_lines.csv',rows)
            with self.assertRaisesRegex(ValueError,'Conflicting duplicate'):transform(raw)
    def test_duplicate_dimension_fails(self):
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/'raw';shutil.copytree(ROOT/'data/raw',raw)
            rows=read_csv(raw/'products.csv');write_csv(raw/'products.csv',rows+[rows[0]])
            with self.assertRaisesRegex(ValueError,'Duplicate dimension'):transform(raw)
    def test_calendar_and_quantities_fail_safely(self):
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/'raw';shutil.copytree(ROOT/'data/raw',raw)
            rows=read_csv(raw/'order_lines.csv')
            for i,changes in enumerate([{'OrderDate':'2027-01-01','PromisedDate':'2027-01-05','DeliveredDate':'2027-01-05'},{'ReturnedQty':'99'},{'DiscountPct':'101'},{'UnitCost':'-1'}]):
                rows.append({**rows[0],**changes,'LineID':'TEST'+str(i)})
            write_csv(raw/'order_lines.csv',rows);_,reject=transform(raw)
            self.assertEqual(len(reject),13)
    def test_order_headers_consistent_and_no_future_delivery(self):
        orders={}
        for r in self.tables['FactSales']:
            value=tuple(r[k] for k in ['DateKey','CustomerKey','StoreKey','ChannelKey','ShippedOrder','LateOrder','DeliveryDays'])
            if r['OrderID'] in orders:self.assertEqual(orders[r['OrderID']],value)
            orders[r['OrderID']]=value
        self.assertTrue(all(r['DeliveredDate']<='2026-12-06' for r in read_csv(ROOT/'data/raw/order_lines.csv')))
    def test_notebooks_compile_and_share_reference_transform(self):
        source=(ROOT/'scripts/transform.py').read_text().split('\ndef run():')[0]
        for path in (ROOT/'fabric/notebooks').glob('*.ipynb'):
            nb=json.loads(path.read_text());cells=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
            for cell in cells:compile(cell,str(path),'exec')
            if '01_' in path.name:self.assertIn(source,cells)
    def test_bronze_reuse_and_mutation_guard(self):
        nb=json.loads((ROOT/'fabric/notebooks/00_bronze_snapshot.ipynb').read_text())
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)/'northstar';shutil.copytree(ROOT/'data/raw',base/'incoming')
            env={}
            for c in nb['cells']:
                if c['cell_type']=='code':exec(''.join(c['source']).replace('/lakehouse/default/Files/northstar',str(base)),env)
            manifest=(base/'bronze/demo_2026_11/manifest.json').read_bytes()
            last=''.join(nb['cells'][-2]['source'])
            exec(last,env);self.assertEqual((base/'bronze/demo_2026_11/manifest.json').read_bytes(),manifest)
            with (base/'incoming/products.csv').open('a') as f:f.write('\n')
            with self.assertRaisesRegex(ValueError,'Source changed'):exec(last,env)
    def test_powerbi_fields_and_layout(self):
        model=json.loads((ROOT/'powerbi/Northstar.SemanticModel/model.bim').read_text())['model']
        tables={t['name']:{c['name'] for c in t['columns']} for t in model['tables']}
        measures={m['name'] for t in model['tables'] for m in t.get('measures',[])}
        self.assertEqual(len(measures),20)
        for t in model['tables']:
            self.assertFalse({c['name'] for c in t['columns']} & {m['name'] for m in t.get('measures',[])},'A measure must not duplicate a column name in its table')
        paths=list((ROOT/'powerbi/Northstar.Report/definition/pages').glob('*/visuals/*/visual.json'))
        self.assertEqual(len(paths),55)
        for p in paths:
            v=json.loads(p.read_text());pos=v['position']
            self.assertLessEqual(pos['x']+pos['width'],1440);self.assertLessEqual(pos['y']+pos['height'],900)
            for role in v['visual']['query']['queryState'].values():
                for proj in role['projections']:
                    field=proj['field'];kind=next(iter(field));ref=field[kind]
                    self.assertIn(ref['Property'],measures if kind=='Measure' else tables[ref['Expression']['SourceRef']['Entity']])
    def test_gold_exports_match_transform(self):
        for name,rows in self.tables.items():
            actual=read_csv(ROOT/'data/gold'/f'{name}.csv')
            self.assertEqual(actual,[{k:str(v) for k,v in r.items()} for r in rows])

if __name__=='__main__':unittest.main()
