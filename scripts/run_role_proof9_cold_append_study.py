"""Frozen append-only cold Store verification and paired native walk benchmark."""
import argparse
import json
from pathlib import Path
import sys

from scripts import build_role_proof9_cold_append as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof9_cold_kernel_study import historical
from tests.role_proof9_cold_append_reference import (MODES,forecast,request,old_request,
    verify,control_files,controls,sequence,summarize,timing)
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def run(baseline,append,output):
    executables=dict(zip(MODES,(Path(baseline).resolve(),Path(append).resolve())))
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'append fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_cold_append_study.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.sources('baseline'),*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'append complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built={m:authenticate(e,ROOT,builder.TARGETS[m]) for m,e in executables.items()}
    old,pins=historical()
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    for m,info in built.items():(output/(m+'-build.json')).write_bytes(info[0])

    def execute(label,mode,args,query=None,reason=None):
        argv=[str(executables[mode]),*map(str,args)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[mode][0]),'executable_sha256':built[mode][1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':None if query is None else sha(query)}))
        rc=run_bounded_child(argv,b'',output/label,stdout_limit=forecast()[3],timeout=120)
        code=0 if reason is None else 2
        need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,code,[]),
             'append actual bounded native exit '+label)
        raw,err=((output/label/n).read_bytes() for n in ('stdout.bin','stderr.bin'))
        need(bool(raw)==(code==0) and (reason is None or reason.encode() in err),
             'append native stdout or refusal diagnostic '+label)
        return raw,err

    def files(path):
        return {p.name:p.read_bytes() for p in path.iterdir()} if path.exists() else {}
    scratch=output/'append-controls-storage'
    raw,err=execute('append-controls','append',['--append-controls',scratch])
    need(raw.splitlines()==[b'COLD_APPEND_CONTROLS_PASS 5 3 2 0'] and not err and files(scratch)==control_files(),
         'append actual transaction, pending visibility, true short-read and physical failure controls')
    results=[];accepted=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        for mode,maker in (('baseline',old_request),('append',request)):
            (output/f'{mode}-{label}-request.bin').write_bytes(maker(seed))
        query=request(seed);query_path=output/f'append-{label}-request.bin';scratch=output/(label+'-storage')
        raw,err=execute(label,'append',[query_path,scratch],query)
        physical=files(scratch)
        need(not err and set(physical)=={'rows.bin'},'append exact one backing file')
        previous,_,prior_result=old[i]
        result=verify(raw,physical['rows.bin'],seed,previous,prior_result)
        result['seed_index']=i;results.append(result)
        accepted.append((raw,physical['rows.bin']))
        (output/label/'result.json').write_bytes(encode(result))
        print(encode(result).decode(),end='',flush=True)
    for label,given,reason in controls(SEEDS[0]):
        query=output/(label+'-request.bin');query.write_bytes(given)
        scratch=output/(label+'-storage')
        if label=='existing-scratch':
            scratch.mkdir();(scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        execute(label,'append',[query,scratch],given,reason)
        if label=='existing-scratch':
            need(files(scratch)=={'sentinel.bin':b'preserved existing scratch'},'append existing scratch immutable')
        else:need(not scratch.exists(),'append front-door guard before scratch creation')
    observations=[]
    for row in sequence():
        i,pair=row['seed_index'],row['pair']
        for mode in row['order']:
            label=f'seed{i}-pair{pair:02d}-{mode}'
            query=(old_request if mode=='baseline' else request)(SEEDS[i])
            query_path=output/f'{mode}-seed{i}-request.bin';scratch=output/(label+'-storage')
            raw,err=execute(label,mode,['--timed',query_path,scratch],query)
            previous,physical,_=old[i]
            want=(previous,physical) if mode=='baseline' else accepted[i]
            need((raw,files(scratch))==(want[0],{'rows.bin':want[1]}),
                 'append every timed execution exact admitted numerical and physical output '+label)
            row[mode]=timing(err,False,{})
        observations.append(row)
        print(encode(row).decode(),end='',flush=True)
    summary=summarize(observations)
    need(len(results)==3 and len(observations)==39 and all(r['quality_gate'] is False for r in results) and
         all(authenticate(executables[m],ROOT,builder.TARGETS[m])==built[m] for m in MODES) and
         historical()[1]==pins and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()),'append complete exact source, controls, timing and parent pins')
    report={'status':'verified-native-cold-append-study-completed','source_head':head,'source_files':len(names),
            'results':results,'observations':observations,'summary':summary,'native_calls':89,
            'numerical_parity':True,'quality_gate':False,'thirty_two_epoch_training_admitted':False,
            'component_work_changed':False}
    (output/'result.json').write_bytes(encode(report))
    print(encode({'summary':summary}).decode(),end='',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path);p.add_argument('append',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.baseline,a.append,a.output)
