"""Generate portable Fabric notebooks with the same reference transformations as the demo."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def md(s):return {'cell_type':'markdown','metadata':{},'source':s.splitlines(True)}
def code(s,param=False):return {'cell_type':'code','metadata':{'tags':['parameters']} if param else {},'source':s.splitlines(True),'execution_count':None,'outputs':[]}
def save(name,cells):
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Synapse PySpark','language':'python','name':'synapse_pyspark'},'language_info':{'name':'python'}},'cells':cells}
    for i,c in enumerate(cells):c['id']=name+'-'+str(i)
    (ROOT/'fabric/notebooks'/f'{name}.ipynb').write_text(json.dumps(nb,indent=2)+'\n')
params='''# Mark this as the parameter cell after importing into Fabric.
batch_id = "demo_2026_11"
'''
common='''from pathlib import Path
import json, hashlib, re, datetime as dt
from decimal import Decimal
if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", batch_id):
    raise ValueError("Use a short batch_id containing only letters, numbers, underscores or hyphens")
base = Path("/lakehouse/default/Files/northstar")
bronze = base / "bronze" / batch_id
files = ["products.csv", "stores.csv", "customers.csv", "channels.csv", "order_lines.csv"]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def verify_bronze():
    manifest = json.loads((bronze / "manifest.json").read_text())
    if manifest["batch_id"] != batch_id: raise ValueError("Batch identity mismatch")
    for name in files:
        if digest(bronze / name) != manifest["sha256"][name]:
            raise ValueError("Bronze changed: " + name)
    return manifest
'''
save('00_bronze_snapshot',[
md('''# 00 · Keep the source evidence
Northstar is a fictional retailer. Attach **lh_northstar** as the default Lakehouse before running. Upload all five source CSVs into `Files/northstar/incoming` first (or use the Copy activities in the walkthrough). This small-data lab uses the default Lakehouse file mount.

A batch is immutable: rerunning the same bytes is safe; different bytes under the same batch name fail. Use a new batch ID for a new export. Do not run concurrent batches in this starter lab.'''),code(params,True),code(common),code('''import shutil
incoming = base / "incoming"
source_hashes = {name: digest(incoming / name) for name in files}
if (bronze / "manifest.json").exists():
    old = verify_bronze()
    if old["sha256"] != source_hashes:
        raise ValueError("Source changed. Choose a new batch_id; do not rewrite a completed batch.")
    print("Reusing verified bronze batch:", batch_id)
else:
    bronze.mkdir(parents=True, exist_ok=True)
    for name in files:
        target = bronze / name
        if target.exists() and digest(target) != source_hashes[name]:
            raise ValueError("Partial batch conflicts with incoming source: " + name)
        if not target.exists(): shutil.copyfile(incoming / name, target)
    manifest = {"batch_id": batch_id, "captured_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "sha256": source_hashes}
    (bronze / "manifest.json").write_text(json.dumps(manifest, indent=2))
    verify_bronze()
    print("Captured five source files:", batch_id)
'''),md('Next: run **01_silver_transform** with the same batch_id. A manifest proves the copied bytes, not the truth of business data.')])
transform=(ROOT/'scripts/transform.py').read_text().split('\ndef run():')[0]
contract=json.loads((ROOT/'docs/table-contract.json').read_text())
save('01_silver_transform',[
md('''# 01 · Reject bad rows and prepare a trusted snapshot
The reference transformation below is the same code used locally. Exact duplicates are removed; conflicting versions of one LineID stop the run. Bad dates, quantities, unknown keys and negative amounts are quarantined.

This is deliberately a **small-data teaching implementation**: validation runs on the Python driver, followed by Spark/Delta writes. At production volume, replace driver lists with distributed joins, window-based deduplication and decimal Spark expressions, preserving this metric contract. Gold publication is a separate, gated step.'''),code(params,True),code(common),code(transform),code('''from pyspark.sql.types import StructType, StructField, StringType
manifest = verify_bronze()
tables, rejected = transform(bronze)
quality = {r["Rule"]: r["Rows"] for r in tables["DataQuality"]}
if quality["Source rows"] != quality["Accepted lines"] + quality["Exact duplicates removed"] + quality["Quarantined lines"]:
    raise ValueError("Row-accounting gate failed")
if quality["Quarantined lines"] / quality["Source rows"] > 0.01:
    raise ValueError("Quarantine exceeds 1%: inspect the source before publishing")
# Verify each order has a consistent customer, channel, store and delivery outcome.
orders = {}
for row in tables["FactSales"]:
    signature = tuple(row[k] for k in ("DateKey", "CustomerKey", "StoreKey", "ChannelKey", "ShippedOrder", "LateOrder", "DeliveryDays"))
    if row["OrderID"] in orders and orders[row["OrderID"]] != signature:
        raise ValueError("Inconsistent order header: " + row["OrderID"])
    orders[row["OrderID"]] = signature
accepted_ids = {r["LineID"] for r in tables["FactSales"]}
unique = {}
for row in read_csv(bronze / "order_lines.csv"):
    if row["LineID"] in accepted_ids: unique[row["LineID"]] = row
accepted = list(unique.values())
# String-typed source columns retain original representations; Gold is explicitly typed.
def write_silver(name, rows, columns):
    schema = StructType([StructField(k, StringType(), False) for k in columns])
    records = [tuple(str(r[k]) for k in columns) for r in rows]
    spark.createDataFrame(records, schema).write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(name)
write_silver("silver_order_lines", accepted, list(accepted[0]))
raw_columns = list(read_csv(bronze / "order_lines.csv")[0])
write_silver("silver_quarantine", rejected, raw_columns + ["Reason"])
for name in ("products", "stores", "customers", "channels"):
    rows = read_csv(bronze / (name + ".csv"))
    write_silver("silver_" + name, rows, list(rows[0]))
staged = base / "staged" / batch_id
staged.mkdir(parents=True, exist_ok=True)
for name, rows in tables.items():
    (staged / (name + ".json")).write_text(json.dumps(rows))
stage_manifest = {"batch_id": batch_id, "bronze_sha256": manifest["sha256"], "tables": {n: {"rows": len(r), "sha256": digest(staged / (n + ".json"))} for n, r in tables.items()}}
(staged / "manifest.json").write_text(json.dumps(stage_manifest, indent=2))
print(quality)
'''),md('Next: run **02_gold_publish**. The dedicated lab Lakehouse’s silver tables are full-snapshot replacements. They do not accumulate one copy per rerun.')])
save('02_gold_publish',[
md('''# 02 · Publish typed Delta tables and reconcile
The seven gold tables feed the Power BI model through the Lakehouse SQL analytics endpoint. Use a **dedicated lab Lakehouse**: this notebook replaces those tables. It does not run an incremental MERGE.

All input checks run before writes. Individual Delta table writes are atomic; a seven-table refresh is **not one transaction**. Run batches sequentially, schedule model refresh only after this notebook succeeds, and rerun a failed publication before refreshing the report.'''),code(params,True),code(common),code('contract = '+repr(contract)),code('''from pyspark.sql.types import StructType, StructField, StringType, LongType, DateType, DecimalType
from pyspark.sql import functions as F
manifest = verify_bronze()
staged = base / "staged" / batch_id
stage = json.loads((staged / "manifest.json").read_text())
if stage["batch_id"] != batch_id or stage["bronze_sha256"] != manifest["sha256"]:
    raise ValueError("Staged snapshot does not match bronze")
tables = {}
for name in contract:
    path = staged / (name + ".json")
    if digest(path) != stage["tables"][name]["sha256"]: raise ValueError("Staged data changed: " + name)
    tables[name] = json.loads(path.read_text())
    if len(tables[name]) != stage["tables"][name]["rows"]: raise ValueError("Count mismatch: " + name)
fact = tables["FactSales"]
for key in ("Date", "Product", "Store", "Customer", "Channel"):
    column = key + "Key"
    values = {r[column] for r in tables["Dim" + key]}
    if len(values) != len(tables["Dim" + key]): raise ValueError("Duplicate dimension key")
    if any(r[column] not in values for r in fact): raise ValueError("Orphan key: " + column)
if len({r["LineID"] for r in fact}) != len(fact): raise ValueError("Duplicate gold line")
for r in fact:
    if Decimal(str(r["NetRevenue"])) - Decimal(str(r["NetCOGS"])) - Decimal(str(r["Freight"])) != Decimal(str(r["Contribution"])):
        raise ValueError("Contribution identity failed")
# Build all typed frames before the first publication.
frames = {}
for name, columns in contract.items():
    types = {"string": StringType(), "int64": LongType(), "decimal": DecimalType(18, 2), "dateTime": DateType()}
    schema = StructType([StructField(k, types[t], False) for k, t in columns.items()])
    def convert(v, t):
        if t == "int64": return int(v)
        if t == "decimal": return Decimal(str(v)).quantize(Decimal("0.01"))
        if t == "dateTime": return dt.date.fromisoformat(v)
        return str(v)
    frames[name] = spark.createDataFrame([tuple(convert(r[k], t) for k, t in columns.items()) for r in tables[name]], schema)
for name in [n for n in frames if n != "FactSales"] + ["FactSales"]:
    frames[name].write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(name.lower())
    if spark.table(name.lower()).count() != len(tables[name]): raise ValueError("Published count mismatch: " + name)
checks = spark.table("factsales").agg(*[F.sum(k).alias(k) for k in ("NetRevenue", "NetCOGS", "Freight", "Contribution")]).first().asDict()
for key, actual in checks.items():
    expected = sum(Decimal(str(r[key])) for r in fact)
    if actual != expected: raise ValueError("Published total mismatch: " + key)
audit = {"batch_id": batch_id, "completed_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "status": "succeeded", "lines": len(fact), "orders": len({r["OrderID"] for r in fact}), "totals": {k: str(v) for k, v in checks.items()}}
(base / "last_success.json").write_text(json.dumps(audit, indent=2))
print(json.dumps(audit, indent=2))
'''),md('Wait until all seven tables are visible through the SQL analytics endpoint; then refresh the Power BI import model. See the beginner walkthrough for connection parameters, reconciliation and publishing an app.')])
acts=[]
for i,name in enumerate(['00_bronze_snapshot','01_silver_transform','02_gold_publish']):
    acts.append({'name':name,'type':'TridentNotebook','dependsOn':[] if i==0 else [{'activity':acts[-1]['name'],'dependencyConditions':['Succeeded']}], 'policy':{'timeout':'0.01:00:00','retry':1,'retryIntervalInSeconds':60}, 'typeProperties':{'notebookId':'REPLACE_NOTEBOOK_'+str(i)+'_ID','workspaceId':'REPLACE_WORKSPACE_ID','notebookParameters':{'batch_id':{'value':'demo_2026_11','type':'string'}}}})
(ROOT/'fabric/pipelines/pipeline-content.template.json').write_text(json.dumps({'properties':{'description':'Northstar full-snapshot lab; attach the same default Lakehouse to all notebooks. Upload/copy all five inputs before running. No concurrent runs.','activities':acts}},indent=2)+'\n')
print('Built three notebooks and a parameterized pipeline definition template.')
