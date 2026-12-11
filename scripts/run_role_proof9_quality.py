"""Retain independent nine-card sampled-role policy quality and all seed results."""
import argparse
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_proof9_quality_reference import CHECKPOINTS, SEEDS, TARGET, Reference, forecast
from tests.opponent_role_epoch_reference import allocate, uniform


def save_policy(reference,epoch,directory):
    rows=[]
    for public,(key,source,k) in sorted(reference.transport.items()):
        if key not in reference.numeric:
            continue
        r,a=reference.numeric[key]
        current=reference.policy.get(key,uniform(k))
        want=allocate(r)
        need(current==want and k==len(r)==len(a),'proof9 saved sparse policy full row and exact rematch')
        rows.append([list(public),source,list(r),list(a),list(current),list(allocate(a))])
    need(len(rows)==len(reference.numeric) and len(rows)<=epoch*203,'proof9 saved complete sparse strategy')
    raw=(json.dumps({'epoch':epoch,'schema':'proof9-role-sparse-policy-v1','implicit_default':'uniform-Q52',
                     'rows':rows},separators=(',',':'))+'\n').encode()
    need(len(raw)<=1024*(epoch*203+1),'proof9 saved policy bounded extent')
    path=directory/('policy-'+str(epoch)+'.json')
    path.write_bytes(raw)
    return {'sha256':sha(raw),'bytes':len(raw),'retained_rows':len(rows)}


def run(output,seed_index):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists() and
         type(seed_index) is int and 0<=seed_index<len(SEEDS),'proof9 role fresh closed experiment')
    admission=forecast()
    sources=closure(('scripts/run_role_proof9_quality.py',))
    need(not git('status','--porcelain','--untracked-files=all','--',*sources),'proof9 role committed source closure')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
          for line in git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()
    for n,b in sources.items():
        path=output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in sources.items()},
        'committed_blobs':{n:tree[n] for n in sources}}))
    seed=SEEDS[seed_index]
    reference=Reference(seed)
    steps=[]
    snapshots=[]
    for epoch in range(CHECKPOINTS[-1]+1):
        if epoch:
            steps.append(reference.step(epoch-1))
        if epoch in CHECKPOINTS:
            snap=reference.snapshot(epoch)
            snap['saved_policy']=save_policy(reference,epoch,output)
            snapshots.append(snap)
            print(encode(snap).decode(),end='',flush=True)
    need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in sources.items()),
         'proof9 role final source drift')
    report={'status':'independent-proof9-role-quality-completed','source_head':head,'source_files':len(sources),
            'seed_index':seed_index,'seed':seed.hex(),'checkpoints':list(CHECKPOINTS),'target_bb':str(TARGET),
            'forecast':admission,'steps':steps,'snapshots':snapshots,'training_receipt':reference.meter.receipt(),
            'seed_receipt':{'blocks':reference.seed_blocks,'action_words':reference.seed_action_words,
                            'work':1024+2048*reference.seed_blocks+16*reference.seed_action_words},
            'native_calls':0,'quality_gate':snapshots[-1]['quality']['average']['passed_target']}
    encoded=encode(report)
    need(len(encoded)<=admission['report_wire_bytes'] and report['seed_receipt']['work']<=admission['seed_work'],
         'proof9 complete report and seeded work bounds')
    (output/'result.json').write_bytes(encoded)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--seed-index',type=int,required=True)
    options=parser.parse_args()
    run(options.output,options.seed_index)
