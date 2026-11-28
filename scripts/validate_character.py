"""Portable M2 schema/example/unit validation; never opens the live queue."""
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from scripts.build_character_examples import exports,examples
from combat_lab.character_rules import report


def main():
    for name,text in exports().items():
        if (ROOT/name).read_text(encoding='utf-8')!=text:
            raise ValueError('Export out of sync: '+name)
    for action,payload in examples().values():
        result=report(payload,action)
        assert result['engine']=='character-1'
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_character.py','-q'],cwd=ROOT,check=True)
    print('Character-1 numerical milestone verified; no combat or installed deployment claimed.')


if __name__=='__main__':main()
