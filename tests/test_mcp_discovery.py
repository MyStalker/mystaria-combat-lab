"""Discovery stays small while the adapter strictly validates all versioned inputs."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import VERSION,mcp,store
from combat_lab.engine import canonical
from combat_lab.mcp_discovery import CONFIGURATION,diagnostics
from scripts.validate_examples import arguments

ROOT=Path(__file__).resolve().parent.parent


class DiscoveryTests(unittest.TestCase):
    def test_wire_discovery_is_small_current_and_matches_export(self):
        with tempfile.TemporaryDirectory() as temporary:
            db=store.connect(Path(temporary))
            try:
                wire=mcp.response(dict(jsonrpc='2.0',id=1,method='tools/list',params={}),db)['result']
            finally:db.close()
        self.assertLess(len(canonical(wire).encode()),32768)  # Project budget, not a claimed host limit.
        submission=next(t for t in wire['tools'] if t['name']=='submit_experiment')
        exported=json.loads((ROOT/'schemas/submit_experiment.schema.json').read_text())
        self.assertEqual(json.loads(canonical(submission['inputSchema'])),exported)
        self.assertNotIn('oneOf',submission['inputSchema']['properties']['configuration'])
        self.assertIn('Upgrade 3.4',submission['description'])
        self.assertIn('damage_identity',canonical(submission))
        self.assertEqual(len(wire['tools']),4)

    def test_all_published_examples_pass_strict_backend(self):
        paths=list((ROOT/'examples').glob('*.json'))+list((ROOT/'examples/flame-1').glob('*.json'))
        for path in paths:
            spec=json.loads(path.read_text(encoding='utf-8'))
            mcp.validate('submit_experiment',arguments(spec))

    def test_bad_nested_fields_and_budgets_reject_before_queue_insertion(self):
        spec=json.loads((ROOT/'examples/training-3.4-attack.json').read_text())
        with tempfile.TemporaryDirectory() as temporary:
            db=store.connect(Path(temporary))
            try:
                db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
                db.execute("INSERT INTO worker_capabilities VALUES (1,'specialty-weapons-1')");db.commit()
                for mutate in ('parameter','generator','equipment','budget','version','missing'):
                    args=arguments(spec);cfg=args['configuration']
                    if mutate=='parameter':cfg['parameters']['invented_bonus']=100
                    if mutate=='generator':cfg['build_generation']['version']=99
                    if mutate=='equipment':cfg['build_generation']['matchups'][0]['left']['equipment']['weapon']['hands']=3
                    if mutate=='budget':cfg['build_generation']['matchups'][0]['left']['equipment_budget']=-1
                    if mutate=='version':cfg['schema_version']=99
                    if mutate=='missing':del cfg['parameters']['training_schedule']
                    with self.assertRaises(ValueError,msg=mutate):mcp.call(db,'submit_experiment',args)
                    self.assertIsNone(db.execute('SELECT id FROM jobs WHERE id=?',(args['experiment_id'],)).fetchone())
            finally:db.close()

    def test_status_reports_adapter_schema_separately_from_worker(self):
        spec=json.loads((ROOT/'examples/training-3.4-attack.json').read_text());args=arguments(spec)
        with tempfile.TemporaryDirectory() as temporary:
            db=store.connect(Path(temporary))
            try:
                db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
                db.execute("INSERT INTO worker_capabilities VALUES (1,'specialty-weapons-1')")
                db.execute('INSERT INTO worker_runtime VALUES (1,?,?)',('0.13.0',canonical(dict(source_commit='old-worker-source'))));db.commit()
                reply=mcp.call(db,'submit_experiment',args)
                self.assertEqual(reply['state'],'queued')
                status=mcp.call(db,'experiment_status',dict(experiment_id=args['experiment_id']))
                info=status['adapter_discovery']
                self.assertEqual(info['adapter_version'],VERSION)
                self.assertEqual(status['worker_runtime']['engine_version'],'0.13.0')
                self.assertEqual(info['supported_training_generator_versions'],[1,2,3])
                self.assertEqual(info['submission_schema_sha256'],sha256(canonical(mcp.TOOLS['submit_experiment']['inputSchema']).encode()).hexdigest())
                self.assertEqual(info,diagnostics(mcp.TOOLS,VERSION))
            finally:db.close()

    def test_actual_stdio_tools_list_without_worker_or_live_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            requests=[dict(jsonrpc='2.0',id=1,method='initialize',params=dict(protocolVersion='2025-06-18')),
                dict(jsonrpc='2.0',id=2,method='tools/list',params={})]
            process=subprocess.run([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,
                env=dict(os.environ,LOCALAPPDATA=temporary),input=''.join(canonical(r)+'\n' for r in requests),
                capture_output=True,text=True,encoding='utf-8',timeout=15)
            self.assertEqual(process.returncode,0,process.stderr)
            replies=[json.loads(line) for line in process.stdout.splitlines()]
            self.assertEqual(replies[0]['result']['serverInfo']['version'],VERSION)
            self.assertEqual(len(replies[1]['result']['tools']),4)
            self.assertLess(len(canonical(replies[1]['result']).encode()),32768)
            self.assertIn('Upgrade 3.4',replies[1]['result']['tools'][0]['description'])
