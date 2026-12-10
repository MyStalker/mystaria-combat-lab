"""Actual deployment class and Git/worktree integration in disposable local state.

Services/expensive validation are stand-ins. The real transaction, preflight,
source switch, staging cleanup and rollback methods execute without live access.
"""
from pathlib import Path
import shutil
import sqlite3
from contextlib import closing
import subprocess
import sys
import tempfile
import unittest
from combat_lab.deployment import LocalInstallation,deploy

ROOT=Path(__file__).resolve().parent.parent
GIT=shutil.which('git')


@unittest.skipUnless(GIT,'Git required')
class RealDeploymentClassTests(unittest.TestCase):
    def setUp(self):
        scratch=ROOT/'validation-output';scratch.mkdir(exist_ok=True)
        self.temporary=tempfile.TemporaryDirectory(prefix='deployment-class-',dir=scratch)
        self.addCleanup(self.temporary.cleanup)
        root=Path(self.temporary.name).resolve();self.install=root/'installed';self.install.mkdir()
        self.remote=root/'remote.git';self.data=root/'state';self.data.mkdir()
        self.git('init','--bare',str(self.remote),cwd=root)
        self.git('init','-b','main')
        self.git('config','user.name','Disposable deployment test');self.git('config','user.email','test@example.invalid')
        (self.install/'combat_lab').mkdir()
        (self.install/'.gitignore').write_text('__pycache__/\n')
        (self.install/'combat_lab/__init__.py').write_text('VERSION = "0.13.1"\n')
        (self.install/'combat_lab/launcher.py').write_text('# Disposable service stand-in only\n')
        self.git('add','--','.gitignore','combat_lab/__init__.py','combat_lab/launcher.py')
        self.git('commit','-m','previous release');self.old=self.git('rev-parse','HEAD')
        self.git('remote','add','origin','https://github.com/MyStalker/mystaria-combat-lab.git')
        # Repository-scoped rewrite keeps every fetch/push on this disposable local bare repository.
        self.git('config','url.'+self.remote.as_uri()+'.insteadOf','https://github.com/MyStalker/mystaria-combat-lab.git')
        self.git('push','origin','main')
        (self.install/'combat_lab/__init__.py').write_text('VERSION = "4.0.0"\n')
        (self.install/'scripts').mkdir()
        for script in ('validate_engineering.py','validate_character.py','validate_powered.py','validate_technology.py','validate_machines.py','validate_runtime.py','validate_technology_combat.py','validate_machine_combat.py','validate_body_interface.py','validate_shared_status.py','validate_shared_burning.py','validate_encounters.py','validate_component_search.py','validate_hp_spatial.py','validate_hp_area.py','validate_hp_launcher.py','validate_hp_barrier.py','validate_hp_projection.py','validate_hp_interception.py','validate_hp_collimation.py','validate_hp_hostile.py','validate_hp_projector.py','validate_hp_hardlight.py','validate_hp_defense.py'):
            (self.install/'scripts'/script).write_text('# Disposable validator stand-in\n')
        self.git('add','--','combat_lab/__init__.py','scripts');self.git('commit','-m','reviewed release')
        self.new=self.git('rev-parse','HEAD');self.git('push','origin','main')
        self.git('switch','-c','installed-control',self.old)
        with closing(sqlite3.connect(self.data/'experiments.sqlite3')) as db:
            db.execute('CREATE TABLE jobs (state TEXT)');db.commit()

    def git(self,*args,cwd=None):
        return subprocess.check_output([GIT,*args],cwd=cwd or self.install,text=True,stderr=subprocess.STDOUT).strip()

    def actions(self,fail=None):
        class ProbeInstallation(LocalInstallation):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs);self.running='0.13.1';self.events=[];self.validations=[]
            def git_run(self,*args,**kwargs):
                # Fixture-only discovery bypasses URL rewriting; production still checks resolved origin.
                if args==('remote','get-url','origin'):
                    return super().git_run('config','--get','remote.origin.url',**kwargs)
                return super().git_run(*args,**kwargs)
            def current_version(self):
                return self.run([self.python,'-c','from combat_lab import VERSION;print(VERSION)'],capture=True)
            def python_run(self,*args,cwd=None):
                if cwd is not None:
                    self.events.append('validate_stage')
                    self.validations.append(args)
                    if fail in ('stage',args[0]):raise RuntimeError('injected stage failure')
                    assert (Path(cwd)/'.git').is_file()
                    assert '4.0.0' in (Path(cwd)/'combat_lab/__init__.py').read_text()
                elif args[:2]==('-m','combat_lab.launcher'):
                    self.events.append(args[2]);self.running=None if args[2]=='stop' else self.current_version()
                else:
                    raise AssertionError('Unexpected disposable deployment command '+repr(args))
            def verify_runtime(self,version,commit):
                self.events.append('verify '+version)
                if fail=='health' and version=='4.0.0':raise RuntimeError('injected new health failure')
                assert self.running==version
                assert self.current_version()==version
                assert self.git_run('rev-parse','HEAD',capture=True)==commit
        actions=ProbeInstallation(self.install,self.new,sys.executable,GIT,self.data,stage_root=self.data.parent/'staging')
        self.addCleanup(actions.cleanup)
        return actions

    def test_real_class_installs_reviewed_commit_and_cleans_stage(self):
        actions=self.actions()
        self.assertTrue(callable(actions.install),'An installation path must never shadow install()')
        self.assertTrue(deploy(actions)['installed'])
        self.assertEqual(self.git('rev-parse','HEAD'),self.new)
        self.assertEqual(actions.running,'4.0.0')
        for script in ('validate_engineering.py','validate_character.py','validate_powered.py','validate_technology.py','validate_machines.py','validate_runtime.py','validate_technology_combat.py','validate_machine_combat.py','validate_body_interface.py','validate_shared_status.py','validate_shared_burning.py','validate_encounters.py','validate_component_search.py','validate_hp_spatial.py','validate_hp_area.py','validate_hp_launcher.py','validate_hp_barrier.py','validate_hp_projection.py','validate_hp_interception.py','validate_hp_collimation.py','validate_hp_hostile.py','validate_hp_projector.py','validate_hp_hardlight.py','validate_hp_defense.py'):
            self.assertIn(('scripts/'+script,),actions.validations)
        actions.cleanup();self.assertFalse(actions.stage.exists())

    def test_real_class_rolls_back_source_and_services_after_failed_health(self):
        actions=self.actions('health')
        with self.assertRaisesRegex(RuntimeError,'new health'):deploy(actions)
        self.assertEqual(self.git('rev-parse','HEAD'),self.old)
        self.assertEqual(actions.running,'0.13.1')
        self.assertEqual(actions.events[-3:],['stop','start','verify 0.13.1'])
        self.assertTrue((self.data/'experiments.sqlite3').is_file())

    def test_real_class_stage_failure_preserves_running_previous_release(self):
        actions=self.actions('stage')
        with self.assertRaisesRegex(RuntimeError,'stage failure'):deploy(actions)
        self.assertEqual(actions.running,'0.13.1')
        self.assertEqual(self.git('rev-parse','HEAD'),self.old)
        self.assertNotIn('stop',actions.events)

    def test_combined_defense_gate_failure_prevents_service_cutover(self):
        actions=self.actions('scripts/validate_hp_defense.py')
        with self.assertRaisesRegex(RuntimeError,'stage failure'):deploy(actions)
        self.assertIn(('scripts/validate_hp_hardlight.py',),actions.validations)
        self.assertIn(('scripts/validate_hp_defense.py',),actions.validations)
        self.assertEqual(actions.running,'0.13.1')
        self.assertEqual(self.git('rev-parse','HEAD'),self.old)
        self.assertNotIn('stop',actions.events)
        self.assertTrue((self.data/'experiments.sqlite3').is_file())
