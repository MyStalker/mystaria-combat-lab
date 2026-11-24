"""Bounded 3.4 smoke/replay report; in-process, no live queue or worker management."""
import json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.specialty_fixtures import examples
from combat_lab.training_batch import simulate
from combat_lab import VERSION


def main():
    records={}
    for name,spec in examples().items():
        saved=json.loads((ROOT/'examples'/f'training-3.4-{name}.json').read_text(encoding='utf-8'))
        assert spec==saved,name+' example out of sync'
        first=simulate(spec,lambda _:True);second=simulate(spec,lambda _:True)
        assert first['simulation_sha256']==second['simulation_sha256'],name
        records[name]=dict(seed=42,trials=spec['trials'],matchups=len(first['matchups']),
            simulation_sha256=first['simulation_sha256'],repeat_matched=True)
        print('PASS:',name,first['simulation_sha256'],flush=True)
    for version in ('3.2','3.3'):
        control=json.loads((ROOT/'docs'/f'training-{version}-regression.json').read_text(encoding='utf-8'))
        records_to_check=control['examples'] if version=='3.3' else control
        for name,record in records_to_check.items():
            filename=f'training-{version}-{name}' if version=='3.3' else name
            expected=record['simulation_sha256'] if isinstance(record,dict) else record
            spec=json.loads((ROOT/'examples'/f'{filename}.json').read_text(encoding='utf-8'))
            assert simulate(spec,lambda _:True)['simulation_sha256']==expected
    result=dict(engine_version=VERSION,worker_capability='specialty-weapons-1',
        verification='In-process Linux smoke; Windows protected-worker checks are separate; no live deployment asserted',examples=records,
        historical_controls='All Upgrade 3.2 and 3.3 example digests preserved',
        source_sha256=first['provenance']['engine_source_sha256'])
    print(json.dumps(result,indent=2))
    if '--write' in sys.argv:
        (ROOT/'docs/training-3.4-regression.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
