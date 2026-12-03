"""Validate bounded catalogue compilation and actual stdio read-only transport."""
from pathlib import Path
import json,os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from scripts.build_technology_examples import exports
from combat_lab.engine import canonical
from combat_lab.technology_research import compile_case,example_case


def main():
    for name,text in exports().items():
        if (ROOT/name).read_text(encoding='utf-8')!=text:raise ValueError('Export differs: '+name)
    compile_case(example_case())
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_technology_research.py','-q'],cwd=ROOT,check=True)
    with tempfile.TemporaryDirectory(prefix='mystaria-technology-') as temporary:
        fixture=json.loads(exports()['examples/technology-4.1-m3b/qualified_case.json'])
        requests=[dict(jsonrpc='2.0',id=1,method='tools/list',params={}),
                  dict(jsonrpc='2.0',id=2,method='tools/call',params=dict(name='submit_experiment',arguments=fixture))]
        run=subprocess.run([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=dict(os.environ,LOCALAPPDATA=temporary),
            input='\n'.join(map(canonical,requests))+'\n',text=True,capture_output=True,timeout=20,check=True)
        rows=[json.loads(line) for line in run.stdout.splitlines() if line.strip()]
        assert len(rows[0]['result']['tools'])==4
        result=rows[1]['result'];assert not result.get('isError'),result
        data=json.loads(result['content'][0]['text']);assert data['engine']=='technology-research-1'
        assert data['receipts']['construction']['feasible']
    print('Technology M3b contracts, full matrix qualification and actual stdio compiler verified; no installed deployment claimed.')


if __name__=='__main__':main()
