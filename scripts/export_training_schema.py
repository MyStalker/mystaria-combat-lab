"""Synchronize executable and transport schema exports without touching fixtures."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab import mcp
from combat_lab.training_schema import SCHEMA
for path,data in [('training-v1.schema.json',SCHEMA),('submit_experiment.schema.json',mcp.TOOLS['submit_experiment']['inputSchema'])]:
    (ROOT/'schemas'/path).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
