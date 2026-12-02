"""Matched T56 Stage study, with independent raw and fault parity."""
import argparse
import json
from pathlib import Path
import sys

from scripts import build_role_proof11_t56_stage_study as builder
from scripts import replay_role_proof11_t56_native_quality as evidence
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof9_scheduled_matrix import retained
from scripts.run_role_proof11_t56_matrix import parents, verify_seed
from tests.role_proof11_t56_wire_reference import request, refusal, CONTROL_QUOTAS, frontdoor, forecast
from tests.role_proof11_sampled_reference import SEEDS

from tests.role_proof11_stage_study_reference import MODES,PAIRS,WARMUPS,STDERR_CAP,CONTROL_LABELS,order,stage_control,summary,timing
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def parent():
    files, packet_pin = retained(evidence, evidence.VERSION, 'package_role_proof11_t56_quality1.py.txt')
    fixture, prior, math_pins, _ = parents()
    data = []
    for index in range(len(SEEDS)):
        label = f'normal/seed{index}'
        raw = files[label+'/stdout.bin']
        backing = files[label+'-storage/rows.bin']
        spool = files[label+'-storage/wire.bin']
        result, checkpoint, policy = verify_seed(index, raw, backing, spool, fixture, prior)
        need(json.loads(json.dumps(result)) == json.loads(files[label+'/result.json']) and
             checkpoint == files[label+'/canonical-state.bin'] and policy == files[label+'/policy.json'],
             'T56 Stage exact independently reconstructed timing parent')
        data.append((raw, backing, spool, result['rows']))
    return data, (packet_pin, math_pins), fixture

def run(baseline,marked,output):
    paths=dict(zip(MODES,(Path(baseline).resolve(),Path(marked).resolve())))
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'Stage exact fresh sibling evidence')
    builder.register();names=closure(('scripts/run_role_proof11_t56_stage_study.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.sources('baseline'),*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'Stage complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    builds={m:authenticate(p,ROOT,builder.TARGETS[m]) for m,p in paths.items()}
    data,pins,fixture=parent();model=forecast()
    output.mkdir()
    for n,b in names.items():
        p=output/'source'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    for m,info in builds.items():(output/(m+'-native-build.json')).write_bytes(info[0])

    def call(mode,label,request_file,flag=None,refuse=False):
        scratch=output/(label+'-storage')
        if 'existing-scratch' in label:
            scratch.mkdir();(scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        exe=paths[mode];b=builds[mode]
        argv=[str(exe),*([flag] if flag else []),str(request_file),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(b[0]),'executable_sha256':b[1]['executable_sha256'],'stdin_bytes':0,
            'automatic_retries':0,'request_sha256':sha(request_file.read_bytes()),'mode':mode}))
        rc=run_bounded_child(argv,b'',output/label,stdout_limit=model['output_disk_bytes'],stderr_limit=STDERR_CAP,timeout=120)
        need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,2 if refuse else 0,[]),
             'Stage observed native exit '+label)
        return ((output/label/'stdout.bin').read_bytes(),(output/label/'stderr.bin').read_bytes(),
                {p.name:p.read_bytes() for p in scratch.iterdir()} if scratch.exists() else {})

    requests=[]
    for i,seed in enumerate(SEEDS):
        p=output/f'seed{i}-request.bin';p.write_bytes(request(seed));requests.append(p)
    controls=[]
    for label in CONTROL_LABELS:
        a,b=(call(m,f'{m}-stage-{label}',requests[0],'--stage-'+label) for m in MODES)
        need(a==b,'Stage exact paired direct numeric failure/lifetime guard')
        controls.append(stage_control(label,*a,fixture))
    quotas=[]
    for label in CONTROL_QUOTAS:
        a,b=(call(m,m+'-'+label,requests[1],'--'+label,True) for m in MODES)
        need(a==b and set(a[2])=={'rows.bin','wire.bin'},'Stage exact paired quota refusal physical files')
        quotas.append(refusal(a[0],a[1],a[2]['rows.bin'],a[2]['wire.bin'],label,SEEDS[1],fixture))
    request_controls=[]
    for label,query,reason in frontdoor():
        p=output/(label+'-request.bin');p.write_bytes(query)
        a,b=(call(m,m+'-'+label,p,refuse=True) for m in MODES)
        need(a==b and not a[0] and reason.encode() in a[1] and
             a[2]==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'Stage unchanged early request refusal '+label)
        request_controls.append({'label':label,'diagnostic':reason})
    records=[]
    for i,(raw,physical,spool,_) in enumerate(data):
        for rep in range(PAIRS+WARMUPS):
            modes=order(i,rep);row={'seed_index':i,'rep':rep,'warmup':rep<WARMUPS,'order':list(modes)}
            for mode in modes:
                label=f's{i}-r{rep:02d}-{mode}'
                got,err,files=call(mode,label,requests[i],'--timed')
                need(got==raw and files=={'rows.bin':physical,'wire.bin':spool},'Stage exact authenticated original byte parity '+label)
                row[mode]=timing(err,None)
            records.append(row);(output/f's{i}-r{rep:02d}.json').write_bytes(encode(row))
            print(encode(row).decode(),end='',flush=True)
    need(parent()[1]==pins and all(authenticate(p,ROOT,builder.TARGETS[m])==builds[m] for m,p in paths.items()) and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'Stage exact source, parent and builds unchanged')
    result={'status':'verified-proof11-t56-cold-stage-lease-mark-study','source_head':head,'source_files':len(names),
            'native_calls':len(records)*2+2*(len(controls)+len(quotas)+len(request_controls)),
            'numerical_parity':True,'direct_store_controls':controls,'quota_controls':quotas,
            'early_request_controls':request_controls,'result':summary(records,[x[3] for x in data]),
            'unchanged_resource_model':model,'full_nlhe_quality_claim':False}
    (output/'result.json').write_bytes(encode(result))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path);p.add_argument('marked',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.baseline,a.marked,a.output)
