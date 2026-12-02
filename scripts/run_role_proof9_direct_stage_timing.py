"""Predeclared direct-stage paired native walk timing with exact full wire validation."""
import argparse
import json
from pathlib import Path
import re
import statistics
import sys

from scripts import build_role_proof9_direct_stage as candidate,build_role_proof9_leased_catalog as baseline
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof9_leased_catalog_reference import request as scheduled_request
from tests.role_proof9_direct_stage_reference import request
from tests.role_proof9_five_worlds_wire_reference import OUT
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

PAIRS=12
WARMUPS=1
TIMING=re.compile(rb'ROLE_WALK_NS ([1-9][0-9]*) ROLE_EXPORT_NS ([1-9][0-9]*)\r?\n')


def summarize(records):
    med=statistics.median
    seeds=[]
    pooled=[]
    for i in range(3):
        selected=[r for r in records if r['seed_index']==i and not r['warmup']]
        need(len(selected)==PAIRS,'candidate timing fixed paired census')
        ratios=[r['candidate']['walk_ns']/r['baseline']['walk_ns'] for r in selected]
        pooled.extend(ratios)
        seeds.append({'seed_index':i,'pairs':len(selected),'median_ratio':med(ratios),
            'baseline_walk_median_ns':med(r['baseline']['walk_ns'] for r in selected),
            'candidate_walk_median_ns':med(r['candidate']['walk_ns'] for r in selected),
            'baseline_export_median_ns':med(r['baseline']['export_ns'] for r in selected),
            'candidate_export_median_ns':med(r['candidate']['export_ns'] for r in selected),
            'pairs_candidate_faster':sum(x<1 for x in ratios)})
    gate=med(pooled)<=0.95 and sum(x['median_ratio']<=0.95 for x in seeds)>=2 and max(x['median_ratio'] for x in seeds)<=1.05
    return {'paired_median_ratio':med(pooled),'seeds':seeds,'speed_gate':gate,
        'predeclared_gate':{'pooled_median_at_most':0.95,'minimum_seed_medians_at_most_0_95':2,'maximum_seed_median':1.05},
        'measured_interval':'steady_clock: write_seeded_worlds (inclusive training, staging and in-memory raw serialization); export separately; no process launch or setup',
        'measured_native_calls':2*3*PAIRS,'warmup_native_calls':2*3*WARMUPS}


def run(baseline_exe,candidate_exe,baseline_evidence,candidate_evidence,output):
    baseline_exe,candidate_exe,baseline_evidence,candidate_evidence,output=map(lambda p:Path(p).resolve(),
        (baseline_exe,candidate_exe,baseline_evidence,candidate_evidence,output))
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'candidate timing fresh sibling evidence')
    candidate.register()
    names=closure(('scripts/run_role_proof9_direct_stage_timing.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*candidate.SOURCES,*candidate.DEPENDENCIES,*baseline.SOURCES,*baseline.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'candidate timing exact committed source')
    tree={x.split('\t',1)[1]:x.split('\t',1)[0].split()[2] for x in git('ls-tree','-r',head).decode().splitlines()}
    setups={'baseline':(baseline_exe,baseline.TARGET,baseline_evidence,scheduled_request),
            'candidate':(candidate_exe,candidate.TARGET,candidate_evidence,request)}
    identities={label:authenticate(exe,ROOT,target) for label,(exe,target,_,_) in setups.items()}
    wires={}
    reports={}
    for label,(exe,target,observed,query) in setups.items():
        report=(observed/'result.json').read_bytes()
        saved=json.loads(report)
        need(saved['source_head']==head and saved['quality_gate'] is False and
             (observed/'native-build-manifest.json').read_bytes()==identities[label][0] and len(saved['results'])==3,
             'candidate timing previously accepted current exact matrix')
        reports[label]=report
        for i,seed in enumerate(SEEDS):
            raw=(observed/f'seed{i}'/'stdout.bin').read_bytes()
            need(sha(raw)==saved['results'][i]['native_sha256'] and (observed/f'seed{i}-request.bin').read_bytes()==query(seed),
                 'candidate timing exact admitted baseline wire and seed')
            wires[label,i]=raw
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    for label,(exe,target,observed,query) in setups.items():
        (output/(label+'-build.json')).write_bytes(identities[label][0])
        (output/(label+'-matrix-result.json')).write_bytes(reports[label])
        for i,seed in enumerate(SEEDS):
            (output/f'{label}-seed{i}-request.bin').write_bytes(query(seed))
    records=[]
    # Purposefully serial, alternating order within each identical seed pair.
    for i in range(3):
        for pair in range(PAIRS+WARMUPS):
            order=('baseline','candidate') if (i+pair)%2==0 else ('candidate','baseline')
            row={'seed_index':i,'pair':pair,'warmup':pair<WARMUPS,'order':list(order)}
            for mode in order:
                exe,target,_,_=setups[mode]
                label=f'seed{i}-pair{pair:02d}-{mode}'
                query=output/f'{mode}-seed{i}-request.bin'
                argv=[str(exe),'--timed',str(query)]
                (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
                    'build_manifest_sha256':sha(identities[mode][0]),'executable_sha256':identities[mode][1]['executable_sha256'],
                    'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(query.read_bytes())}))
                receipt=run_bounded_child(argv,b'',output/label,stdout_limit=OUT,timeout=120)
                raw=(output/label/'stdout.bin').read_bytes()
                err=(output/label/'stderr.bin').read_bytes()
                observed=TIMING.fullmatch(err)
                need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
                     ('exited',True,0,[]) and raw==wires[mode,i] and observed is not None,
                     'candidate timing exact observed child and unchanged trajectory '+label)
                walk,export=map(int,observed.groups())
                need(0<walk<=120000000000 and 0<export<=120000000000,'candidate timing finite positive native interval')
                row[mode]={'walk_ns':walk,'export_ns':export,'wire_sha256':sha(raw),'timing_sha256':sha(err)}
            records.append(row)
            print(encode(row).decode(),end='',flush=True)
    need(len(records)==3*(PAIRS+WARMUPS) and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         all(authenticate(exe,ROOT,target)==identities[label] for label,(exe,target,_,_) in setups.items()),
         'candidate timing exact final unchanged source and tracked binary')
    result={'status':'native-proof9-direct-stage-paired-timing-completed','source_head':head,
        'source_files':len(names),'records':records,'summary':summarize(records),'native_calls':2*len(records),
        'quality_gate':False,'faster_claim_only_if_speed_gate':True}
    (output/'result.json').write_bytes(encode(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('baseline_executable','candidate_executable','baseline_evidence','candidate_evidence','output'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.baseline_executable,a.candidate_executable,a.baseline_evidence,a.candidate_evidence,a.output)
