"""Narrow staged local deployment. This module is not exposed through research/MCP."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time


def deploy(actions):
    actions.preflight()
    actions.validate_stage()
    actions.assert_idle()
    try:
        actions.stop()
        actions.install()
        actions.start()
        actions.verify()
    except Exception:
        actions.stop_failed_release()
        actions.restore()
        actions.start_previous()
        actions.verify_previous()
        raise
    return dict(installed=True,rolled_back=False,phase='runtime verified')


class LocalInstallation:
    def __init__(self,install,expected,python,git,data=None,stage_root=None):
        self.install_path=Path(install).resolve();self.expected=expected;self.python=python;self.git=git
        self.data=Path(data) if data else Path(os.environ['LOCALAPPDATA'])/'MystariaCombatLab/v1'
        self.stage_root=Path(stage_root).resolve() if stage_root else Path(tempfile.gettempdir()).resolve()
        self.stage=None;self.previous=None;self.previous_branch=None;self.changed=False;self.started=False;self.log_path=None
        if len(expected)!=40 or any(c not in '0123456789abcdef' for c in expected):raise ValueError('Exact reviewed commit required')
        if not (self.install_path/'combat_lab/launcher.py').is_file():raise ValueError('Existing Lab installation required')

    def log(self,message):
        if self.log_path:
            with self.log_path.open('a',encoding='utf-8') as stream:stream.write(message+'\n')

    def run(self,args,cwd=None,capture=False,check=True):
        result=subprocess.run(args,cwd=cwd or self.install_path,text=True,capture_output=True,encoding='utf-8',errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        if not capture:
            if result.stdout:print(result.stdout,end='',flush=True)
            if result.stderr:print(result.stderr,end='',file=sys.stderr,flush=True)
        if check and result.returncode:raise RuntimeError(f'Authorized deployment command failed: {Path(args[0]).name}; '+(result.stderr or result.stdout or 'see command output').strip()[:700])
        return result.stdout.strip() if capture else result

    def git_run(self,*args,**kwargs):return self.run([self.git,'-C',str(self.install_path),*args],**kwargs)
    def python_run(self,*args,cwd=None):return self.run([self.python,*args],cwd=cwd)

    def assert_idle(self):
        path=self.data/'experiments.sqlite3'
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            if db.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]:raise ValueError('Finish active/queued experiments before deployment; none cancelled')

    def preflight(self):
        origin=self.git_run('remote','get-url','origin',capture=True)
        if origin not in ('https://github.com/MyStalker/mystaria-combat-lab.git','git@github.com:MyStalker/mystaria-combat-lab.git'):raise ValueError('Unexpected source origin')
        if self.git_run('status','--porcelain','--untracked-files=normal',capture=True):raise ValueError('Reconcile local source edits; no automatic stash/reset')
        self.assert_idle()
        self.previous=self.git_run('rev-parse','HEAD',capture=True)
        branch=self.run([self.git,'-C',str(self.install_path),'symbolic-ref','--quiet','--short','HEAD'],capture=True,check=False)
        self.previous_branch=branch or None
        self.previous_version=self.run([self.python,'-c','from combat_lab import VERSION;print(VERSION)'],capture=True)

    def validate_stage(self):
        logs=self.data/'deployments';logs.mkdir(exist_ok=True)
        self.log_path=logs/(time.strftime('%Y%m%d-%H%M%S')+'.log')
        self.log('Requested reviewed commit '+self.expected+'; previous '+self.previous)
        self.git_run('fetch','origin','main')
        if self.git_run('rev-parse','origin/main',capture=True)!=self.expected:raise ValueError('Main moved; review current release before deploying')
        self.git_run('merge-base','--is-ancestor',self.previous,self.expected)
        self.stage_root.mkdir(parents=True,exist_ok=True)
        self.stage=Path(tempfile.mkdtemp(prefix='mystaria-stage-',dir=self.stage_root)).resolve()/'release'
        self.git_run('worktree','add','--detach',str(self.stage),self.expected)
        for args in (['-m','unittest','discover','-s','tests','-q'],['scripts/validate_examples.py','--smoke'],
            ['scripts/validate_hp_d20.py'],['scripts/verify_training_exports.py'],['scripts/validate_specialty_weapons.py'],['scripts/validate_research.py']):
            self.python_run(*args,cwd=self.stage)
        # Additive milestone checks apply only to a checkout containing them.
        # Earlier reviewed releases and rollback sources retain their old gates.
        for script in ('validate_engineering.py','validate_character.py','validate_powered.py','validate_technology.py','validate_machines.py','validate_runtime.py','validate_technology_combat.py','validate_machine_combat.py','validate_body_interface.py','validate_shared_status.py','validate_shared_burning.py','validate_encounters.py','validate_component_search.py','validate_hp_spatial.py','validate_hp_area.py','validate_hp_launcher.py','validate_hp_barrier.py','validate_hp_projection.py','validate_hp_interception.py','validate_hp_collimation.py','validate_hp_hostile.py','validate_hp_projector.py','validate_hp_hardlight.py','validate_hp_defense.py','validate_hp_environment.py','validate_hp_scenario.py','validate_hp_tactics.py','validate_hp_awareness.py','validate_hp_planning.py','validate_hp_sensors.py','validate_hp_countersensors.py','validate_hp_links.py','validate_hp_team.py','validate_hp_mission.py','inspect_mcp_discovery.py'):
            if (self.stage/'scripts'/script).is_file():
                self.python_run('scripts/'+script,cwd=self.stage)
        self.python_run('-c','from combat_lab import VERSION; assert VERSION=="4.0.0"',cwd=self.stage)
        self.log('Stage validated before stopping installed services')

    def stop(self):
        self.python_run('-m','combat_lab.launcher','stop','--console','--confirm-stop');self.log('Previous services stopped')
    def install(self):
        self.changed=True
        self.git_run('switch','-c','deployment/research-4-'+time.strftime('%Y%m%d-%H%M%S'),self.expected)
        self.log('Source switched to reviewed release')
    def start(self):
        self.started=True
        self.python_run('-m','combat_lab.launcher','start','--console')
    def stop_failed_release(self):
        if self.started:self.python_run('-m','combat_lab.launcher','stop','--console','--confirm-stop')
    def restore(self):
        if self.changed:
            if self.previous_branch:self.git_run('switch',self.previous_branch)
            else:self.git_run('switch','--detach',self.previous)
            if self.git_run('rev-parse','HEAD',capture=True)!=self.previous:raise RuntimeError('Rollback source mismatch; previous '+self.previous)
        self.log('Previous source restored')
    def start_previous(self):self.start()

    def verify_runtime(self,version,commit):
        path=self.data/'experiments.sqlite3'
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            beat=db.execute('SELECT heartbeat FROM worker WHERE id=1').fetchone()
            runtime=db.execute('SELECT engine_version,source_json FROM worker_runtime WHERE id=1').fetchone()
            cap=db.execute('SELECT version FROM worker_capabilities WHERE id=1').fetchone()
        if not beat or not 0<=time.time()-beat[0]<10:raise RuntimeError('No fresh worker heartbeat')
        if not runtime or runtime[0]!=version:raise RuntimeError('Worker version mismatch')
        running=json.loads(runtime[1])
        local=json.loads(self.run([self.python,'-c','import json;from combat_lab.training_batch import source_provenance;print(json.dumps(source_provenance()))'],capture=True))
        if running['source_commit']!=commit or local['source_commit']!=commit or running['engine_source_sha256']!=local['engine_source_sha256']:raise RuntimeError('Runtime source mismatch')
        if version=='4.0.0' and (not cap or cap[0]!='research-1'):raise RuntimeError('Research worker capability missing')
        if (self.install_path/'combat_lab/powered_jobs.py').is_file() and 'powered-1' not in running.get('extensions',[]):
            raise RuntimeError('Powered worker extension missing')
        if (self.install_path/'combat_lab/runtime_diagnostics.py').is_file():
            expected=json.loads(self.run([self.python,'-c','import json;from combat_lab.runtime_diagnostics import process_identity;print(json.dumps(process_identity()))'],capture=True))
            from .runtime_diagnostics import validate_evidence
            validate_evidence(running.get('runtime'),expected)
        self.python_run('-c','from combat_lab.mcp import TOOLS; from combat_lab.engine import canonical;assert len(TOOLS)==4 and len(canonical(TOOLS).encode())<32768')
        self.log('Runtime/adapter verified: '+version+' '+commit)
    def verify(self):self.verify_runtime('4.0.0',self.expected)
    def verify_previous(self):self.verify_runtime(self.previous_version,self.previous)

    def cleanup(self):
        # Git removes only this dedicated worktree; no recursive shell delete/move.
        if self.stage and self.stage.exists():
            root=self.stage_root
            if self.stage.is_relative_to(root) and self.stage.parent.name.startswith('mystaria-stage-'):
                self.git_run('worktree','remove',str(self.stage))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--install',required=True);parser.add_argument('--expected',required=True)
    parser.add_argument('--python',default=sys.executable);parser.add_argument('--git',default='git');parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args();actions=LocalInstallation(args.install,args.expected,args.python,args.git)
    try:
        if args.preflight_only:actions.preflight();print('Read-only preflight passed; no source/services changed')
        else:
            result=deploy(actions);print(json.dumps(dict(**result,commit=args.expected,previous=actions.previous,log=str(actions.log_path))))
            print('Invoke research capabilities and tournament through the existing ChatGPT tools; no discovery refresh should be needed.')
    except Exception as error:
        actions.log('FAILED: '+type(error).__name__+': '+str(error))
        raise SystemExit('Deployment stopped: '+str(error))
    finally:actions.cleanup()


if __name__=='__main__':main()
