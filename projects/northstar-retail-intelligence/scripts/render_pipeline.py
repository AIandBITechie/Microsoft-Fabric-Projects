"""Fill tenant-specific IDs in a pipeline definition. Does not deploy or authenticate."""
import argparse,json,uuid
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--workspace',required=True)
p.add_argument('--bronze',required=True)
p.add_argument('--silver',required=True)
p.add_argument('--gold',required=True)
p.add_argument('--batch',default='demo_2026_11')
p.add_argument('--output',default='pipeline-content.json')
a=p.parse_args()
import re
if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',a.batch):p.error('Invalid batch name')
ids=[str(uuid.UUID(v)) for v in [a.workspace,a.bronze,a.silver,a.gold]]
source=Path(__file__).resolve().parents[1]/'fabric/pipelines/pipeline-content.template.json'
obj=json.loads(source.read_text())
for i,act in enumerate(obj['properties']['activities']):
    act['typeProperties'].update(workspaceId=ids[0],notebookId=ids[i+1])
    act['typeProperties']['notebookParameters']['batch_id']['value']=a.batch
Path(a.output).write_text(json.dumps(obj,indent=2)+'\n')
print('Rendered definition:',a.output,'— import/update it using your authorized Fabric workspace.')
