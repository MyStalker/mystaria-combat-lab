"""Validate read-only process/queue evidence using disposable adapter state."""
from pathlib import Path
import json,os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.engine import canonical


def main():
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_runtime_diagnostics.py','-q'],cwd=ROOT,check=True)
    fixture=json.loads((ROOT/'examples/runtime-4/runtime_status.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory(prefix='mystaria-runtime-') as temporary:
        request=dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name='submit_experiment',arguments=fixture))
        run=subprocess.run([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=dict(os.environ,LOCALAPPDATA=temporary),
            input=canonical(request)+'\n',text=True,capture_output=True,timeout=20,check=True)
        reply=json.loads(run.stdout)['result'];assert not reply.get('isError'),reply
        result=json.loads(reply['content'][0]['text'])
        assert result['queue']['idle'] and result['queue']['pending_count']==0
        assert result['worker']['runtime'] is None and not result['worker']['online']
        assert Path(result['adapter']['source_directory']).resolve()==ROOT.resolve()
        assert Path(result['adapter']['python_executable']).resolve()==Path(sys.executable).resolve()
    print('Read-only runtime stdio, unknown worker evidence and unchanged queue verified; native protection is checked separately on Windows.')


if __name__=='__main__':main()
