"""Run the exact full52 sparse coupled-response lower bound from committed sources."""
import argparse
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_coupled_response_reference import report


def run(output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'coupled-response fresh sibling evidence')
    names=closure(('scripts/run_role_full52_coupled_response_study.py',))
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'coupled-response committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in
          git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    result=report()
    need(result['native_calls']==0 and result['physical_worlds_enumerated_full52']==0 and
         result['rank_calls']==0 and result['exact_exploitability'] is False and
         result['quality_pass_claim'] is False and sum(p['proven_target_miss'] for p in result['profiles'])==3,
         'coupled-response exact scoped lower bound')
    need(git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),'coupled-response source stable')
    (output/'result.json').write_bytes(encode(result))
    print('source_head',head)
    print('source_files',len(names))
    print('report_sha256',sha((output/'result.json').read_bytes()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    run(p.parse_args().output)
