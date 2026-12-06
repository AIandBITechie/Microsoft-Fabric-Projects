"""Optional structural validation using official Microsoft schemas; no native Power BI execution.
Install jsonschema>=4.22 in a virtual environment, then run this script.
Schemas are cached outside the project. The first run needs internet access.
"""
import argparse,json,tempfile,urllib.request,urllib.parse
from pathlib import Path
from jsonschema.validators import validator_for
from referencing import Registry,Resource
from referencing.jsonschema import DRAFT7
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--schema-dir',type=Path,default=Path(tempfile.gettempdir())/'northstar-schemas')
a=p.parse_args();root=Path(__file__).resolve().parents[1]/'powerbi'
BASE='https://developer.microsoft.com/json-schemas/'
RAW='https://raw.githubusercontent.com/microsoft/json-schemas/main/'
objects=[]
for path in root.rglob('*'):
    if path.suffix in ('.json','.pbir','.pbism','.pbip'):
        obj=json.loads(path.read_text())
        if '$schema' in obj:objects.append((path,obj))
queue=[obj['$schema'] for _,obj in objects];schemas={}
while queue:
    url=queue.pop(0).split('#')[0]
    if url in schemas:continue
    if not url.startswith(BASE):raise ValueError('Unexpected schema origin: '+url)
    rel=url[len(BASE):]
    if '..' in Path(rel).parts:raise ValueError('Invalid schema path')
    dest=a.schema_dir/rel
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        with urllib.request.urlopen(RAW+rel,timeout=30) as response:dest.write_bytes(response.read())
    schema=json.loads(dest.read_text());schemas[url]=schema
    def walk(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if k=='$ref' and not v.startswith('#'):queue.append(urllib.parse.urljoin(url,v))
                else:walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
    walk(schema)
registry=Registry().with_resources((url,Resource.from_contents(s,default_specification=DRAFT7)) for url,s in schemas.items())
errors=[]
for path,obj in objects:
    schema=schemas[obj['$schema']]
    validator=validator_for(schema)(schema,registry=registry)
    errors.extend(f'{path.relative_to(root)}: {list(e.path)}: {e.message}' for e in validator.iter_errors(obj))
if errors:raise SystemExit('\n'.join(errors))
print(f'PASS: {len(objects)} schema-based Power BI files against {len(schemas)} official schemas.')
print('This does not validate model.bim execution, DAX/M evaluation, native visual rendering or tenant access.')
