"""Read-only machine arithmetic through the real disposable stdio adapter."""
from pathlib import Path
import json,os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from scripts.build_machine_examples import exports
from combat_lab.engine import canonical


def main():
    generated=exports()
    for name,data in generated.items():
        if (ROOT/name).read_text(encoding='utf-8')!=data:raise ValueError('Export drift: '+name)
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_machine_construction.py','-q'],cwd=ROOT,check=True)
    with tempfile.TemporaryDirectory(prefix='mystaria-machines-') as temporary:
        requests=[dict(jsonrpc='2.0',id=i,method='tools/call',params=dict(name='submit_experiment',arguments=json.loads(data)))
                  for i,(name,data) in enumerate(generated.items(),1) if name.startswith('examples/')]
        run=subprocess.run([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=dict(os.environ,LOCALAPPDATA=temporary),
            input='\n'.join(map(canonical,requests))+'\n',text=True,capture_output=True,timeout=20,check=True)
        replies=[json.loads(line)['result'] for line in run.stdout.splitlines() if line.strip()]
        assert len(replies)==3
        results=[]
        for reply in replies:
            assert not reply.get('isError'),reply
            results.append(json.loads(reply['content'][0]['text']))
        assert [r['max_hp'] for r in results]==[370,370,425]
        assert [r['weight'] for r in results]==[40,64,44]
        assert not any(r['canonical_legality_certified'] for r in results)
    print('Machine catalogue contracts and three actual disposable stdio receipts verified; no production deployment.')


if __name__=='__main__':main()
