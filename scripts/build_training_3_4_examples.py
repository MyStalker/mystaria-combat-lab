"""Regenerate only the new, intentionally small 3.4 example requests."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.specialty_fixtures import examples
from combat_lab.training_schema import validate
for name,spec in examples().items():
    validate(spec)
    (ROOT/'examples'/f'training-3.4-{name}.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
    print(name)
