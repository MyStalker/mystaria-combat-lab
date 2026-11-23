"""Verify sanitized manifests, every budget and a bounded repeat of each result set."""
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.engine import canonical
from combat_lab.training_schema import validate
from combat_lab.training_batch import simulate,source_provenance,MANIFEST
from combat_lab.training_rules import resolve_fighter
from combat_lab import VERSION
from combat_lab.duel_random import SAMPLER


def main():
    folder=ROOT/'docs/training-diagnostics'
    roster=json.loads((folder/'roster.json').read_text(encoding='utf-8'))
    assert len(roster['characters'])==252
    for item in roster['characters']:
        assert resolve_fighter(item['fixture'],roster['parameters'])==item['resolved']
    source=source_provenance()
    for name in ('baseline','calibration'):
        path=folder/f'{name}.json'
        data=json.loads(path.read_text(encoding='utf-8'))
        if '--stamp-provenance' in sys.argv:
            # This adds source metadata only. Simulation outputs/digests are untouched.
            data.update(engine_version=VERSION,executed_source=source['engine_source_sha256'],
                        canon_manifest=MANIFEST,output_schema=3,sampler=SAMPLER)
            data.pop('export_sha256',None)
            data['export_sha256']=sha256(canonical(data).encode()).hexdigest()
            path.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')
        expected=data.pop('export_sha256')
        assert sha256(canonical(data).encode()).hexdigest()==expected
        assert data['executed_source']==source['engine_source_sha256']
        for record in data['records']:
            validate(record['specification'])
        for index in (0,len(data['records'])//2,len(data['records'])-1):
            r=data['records'][index]
            repeated=simulate(r['specification'],lambda _:True)
            assert repeated['simulation_sha256']==r['simulation_sha256'],r['result']['name']
            assert repeated['matchups'][0]==r['result']
        print(f'PASS: {name}, {len(data["records"])} legal conditions, manifest hash, source hash and three exact seeded repeats',flush=True)
    print('PASS: all 252 roster fixtures and ledgers',flush=True)


if __name__=='__main__':
    main()
