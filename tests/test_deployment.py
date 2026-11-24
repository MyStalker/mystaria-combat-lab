"""Exercise deployment Python transport under actual Windows PowerShell 5.1.

Only function definitions are loaded. No Git fetch, installation edit, launcher,
tunnel or real queue is touched. State is disposable and outside LOCALAPPDATA.
"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
POWERSHELL = Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'

HARNESS = r'''
$ErrorActionPreference='Stop'
$taskAst=[System.Management.Automation.Language.Parser]::ParseFile($env:DEPLOYMENT_SCRIPT,[ref]$null,[ref]$null)
foreach ($taskName in @('Assert-TaskIdle','Invoke-TaskPython','Invoke-TaskPythonSource')) {
    $taskFunction=$taskAst.Find({param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $taskName},$true)
    . ([scriptblock]::Create($taskFunction.Extent.Text))
}
$PythonPath=$env:DEPLOYMENT_PYTHON
if ($env:DEPLOYMENT_CASE -eq 'queue') {
    Assert-TaskIdle
    Write-Output 'IDLE'
} elseif ($env:DEPLOYMENT_CASE -eq 'source') {
    Invoke-TaskPythonSource @'
import json
print(json.dumps({'quoted': "SELECT 'running', 'queued'", 'path': 'C:/a path/v1'}))
'@
} elseif ($env:DEPLOYMENT_CASE -eq 'failure') {
    Invoke-TaskPythonSource 'raise ValueError("intentional disposable check")'
    throw 'Unexpected continuation'
} elseif ($env:DEPLOYMENT_CASE -eq 'forward') {
    Invoke-TaskPython --version
} elseif ($env:DEPLOYMENT_CASE -in @('capability','provenance')) {
    $taskPattern=if ($env:DEPLOYMENT_CASE -eq 'capability') { 'worker_capabilities' } else { 'installed_source' }
    $taskCall=$taskAst.Find({param($node) $node -is [System.Management.Automation.Language.CommandAst] -and $node.GetCommandName() -eq 'Invoke-TaskPythonSource' -and $node.Extent.Text -match $taskPattern},$true)
    $taskCode=$taskCall.CommandElements[1].Value
    if ($env:DEPLOYMENT_SCRIPT -match 'deploy_training_1.ps1') { $taskCode=$taskCode.Replace('from combat_lab import VERSION', 'VERSION = '+[char]39+'0.13.1'+[char]39) }
    Invoke-TaskPythonSource $taskCode
}
'''


@unittest.skipUnless(os.name == 'nt' and POWERSHELL.is_file(), 'Requires Windows PowerShell 5.1')
class DeploymentTransportTests(unittest.TestCase):
    def run_case(self, case, states=(), script_name='deploy_hp_d20_2.ps1'):
        # Sandboxed Windows package temp paths may be classified as remote by PS5.1.
        # Keep this local harness under the disposable, ignored workspace directory.
        scratch = ROOT/'validation-output'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='mystaria-deploy-ps51-',dir=scratch) as temporary:
            root = Path(temporary)
            data = root/'MystariaCombatLab/v1'
            data.mkdir(parents=True)
            db = sqlite3.connect(data/'experiments.sqlite3')
            db.execute('CREATE TABLE jobs (state TEXT)')
            db.execute('CREATE TABLE worker_capabilities (id INTEGER PRIMARY KEY, version TEXT)')
            db.execute('CREATE TABLE worker (id INTEGER PRIMARY KEY, heartbeat REAL)')
            db.execute('CREATE TABLE worker_runtime (id INTEGER PRIMARY KEY, engine_version TEXT, source_json TEXT)')
            import time
            from combat_lab import VERSION
            from combat_lab.training_batch import source_provenance
            db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
            db.execute('INSERT INTO worker_runtime VALUES (1,?,?)',('0.13.1' if script_name=='deploy_training_1.ps1' else VERSION,json.dumps(source_provenance())))
            db.execute("INSERT INTO worker_capabilities VALUES (1,?)",('specialty-weapons-1' if script_name=='deploy_training_1.ps1' else 'hp-d20-2',))
            db.executemany('INSERT INTO jobs VALUES (?)',[(s,) for s in states])
            db.commit()
            db.close()
            script = root/'deployment-test.ps1'
            script.write_text(HARNESS, encoding='utf-8')
            env = dict(os.environ, LOCALAPPDATA=temporary,
                DEPLOYMENT_SCRIPT=str(ROOT/'scripts'/script_name),
                DEPLOYMENT_PYTHON=sys.executable, DEPLOYMENT_CASE=case)
            return subprocess.run([str(POWERSHELL),'-NoProfile','-NonInteractive',
                '-ExecutionPolicy','RemoteSigned','-File',str(script)],cwd=ROOT,
                env=env,text=True,capture_output=True,timeout=15)

    def test_stdin_preserves_python_quotes(self):
        result = self.run_case('source')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),dict(quoted="SELECT 'running', 'queued'",path='C:/a path/v1'))

    def test_queue_read_accepts_idle_and_rejects_running_or_queued(self):
        result = self.run_case('queue',['completed'])
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('IDLE',result.stdout)
        for state in ('running','queued'):
            result = self.run_case('queue',[state])
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Active/queued experiments exist',result.stderr)

    def test_python_failure_stops_and_arguments_forward(self):
        result = self.run_case('failure')
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Deployment Python check failed',result.stderr)
        result = self.run_case('forward')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Python',result.stdout)

    def test_actual_worker_capability_and_provenance_snippets(self):
        result = self.run_case('capability')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Running worker capability: hp-d20-2',result.stdout)
        result = self.run_case('provenance')
        self.assertEqual(result.returncode,0,result.stderr)
        from combat_lab import VERSION
        self.assertEqual(json.loads(result.stdout)['engine_version'],VERSION)

    def test_upgrade3_actual_transport_queue_guard_and_runtime_snippet(self):
        result=self.run_case('source',script_name='deploy_training_1.ps1')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("SELECT 'running', 'queued'",json.loads(result.stdout)['quoted'])
        result=self.run_case('queue',['completed'],script_name='deploy_training_1.ps1')
        self.assertEqual(result.returncode,0,result.stderr)
        result=self.run_case('queue',['queued'],script_name='deploy_training_1.ps1')
        self.assertNotEqual(result.returncode,0)
        result=self.run_case('capability',script_name='deploy_training_1.ps1')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['worker_capability'],'specialty-weapons-1')
