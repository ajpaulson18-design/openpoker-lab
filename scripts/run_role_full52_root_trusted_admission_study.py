"""Run the exact root-trusted whole-game prior admission study from committed sources."""
import argparse
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_root_trusted_admission_reference import report


def run(output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'root-trusted admission fresh sibling evidence')
    names=closure(('scripts/run_role_full52_root_trusted_admission_study.py',))
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'root-trusted admission committed source closure')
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
    artifacts={}
    def emit(index,items):
        need(index not in artifacts and 0<=index<3,'root-trusted admission unique exact artifact seed')
        seed_root=output/f'seed{index}'
        seed_root.mkdir()
        for name,raw in items.items():
            relative=Path(name)
            need(not relative.is_absolute() and all(p not in ('..','.') for p in relative.parts),
                 'root-trusted admission bounded artifact path')
            path=seed_root/relative
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(raw)
        artifacts[index]=items
    result=report(emit=emit)
    need(result['native_calls']==0 and result['complete_independent_prior_and_successor_audits'] is True and
         result['requires_externally_trusted_audited_issuer'] is True and
         result['native_training_admission_verified'] is False and len(result['seeds'])==3 and
         set(artifacts)=={0,1,2},'root-trusted admission exact scoped page study')
    for i,row in enumerate(result['seeds']):
        expected={x['name']:(x['bytes'],x['sha256']) for x in row['artifacts']}
        seed_root=output/f'seed{i}'
        need(set(expected)==set(artifacts[i])=={p.relative_to(seed_root).as_posix() for p in seed_root.rglob('*') if p.is_file()} and
             all((len(raw),sha(raw))==expected[name] and (seed_root/name).read_bytes()==raw
                 for name,raw in artifacts[i].items()),'root-trusted admission exact handoff artifact bytes')
    need(git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),'root-trusted admission source stable')
    (output/'result.json').write_bytes(encode(result))
    print('source_head',head)
    print('source_files',len(names))
    print('report_sha256',sha((output/'result.json').read_bytes()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    run(p.parse_args().output)
