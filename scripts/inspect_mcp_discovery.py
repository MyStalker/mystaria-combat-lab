"""Read the actual stdio tools/list wire response in disposable state.

This does not refresh ChatGPT's imported schema, start a worker, or touch a tunnel.
Use --adapter with the exact entry point configured in the existing tunnel profile.
Never include that profile's credentials or authentication headers in a report.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent.parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adapter',type=Path,default=ROOT/'run_mcp.py')
    args=parser.parse_args();adapter=args.adapter.resolve(strict=True)
    requests=[dict(jsonrpc='2.0',id=1,method='initialize',params=dict(protocolVersion='2025-06-18')),
        dict(jsonrpc='2.0',id=2,method='tools/list',params={})]
    compact=lambda value:json.dumps(value,sort_keys=True,separators=(',',':'))
    with tempfile.TemporaryDirectory(prefix='mystaria-discovery-') as temporary:
        run=subprocess.run([sys.executable,str(adapter)],cwd=adapter.parent,
            env=dict(os.environ,LOCALAPPDATA=temporary),input=''.join(compact(r)+'\n' for r in requests),
            capture_output=True,text=True,encoding='utf-8',timeout=15,check=True)
    replies=[json.loads(line) for line in run.stdout.splitlines()]
    init=next(r['result'] for r in replies if r.get('id')==1)
    catalog=next(r['result'] for r in replies if r.get('id')==2)
    submit=next(t for t in catalog['tools'] if t['name']=='submit_experiment')
    config=submit['inputSchema']['properties']['configuration']
    report=dict(adapter_path=str(adapter),server_info=init['serverInfo'],tool_names=[t['name'] for t in catalog['tools']],
        tools_list_bytes=len(compact(catalog).encode()),
        tools_list_sha256=sha256(compact(catalog).encode()).hexdigest(),
        submission_schema_sha256=sha256(compact(submit['inputSchema']).encode()).hexdigest(),
        advertises_upgrade_3_4='Upgrade 3.4' in submit['description'],
        configuration_uses_one_of='oneOf' in config,
        scope='Actual selected local stdio adapter; ChatGPT import and regular-chat submission require separate verification')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
