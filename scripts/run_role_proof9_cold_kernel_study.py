"""Frozen native cold-limb kernel experiment: exact raw equality before timing."""
import argparse
import json
from pathlib import Path
import sys

from scripts import build_role_proof9_cold_kernel as builder,replay_role_proof9_cold_training as retained_cold
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof9_cold_training_matrix import parents,verify_seed
from scripts.run_role_proof9_scheduled_matrix import retained
from tests.role_proof9_cold_kernel_reference import MODES,controls,sequence,summarize,timing
from tests.role_proof9_cold_training_reference import forecast,request
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def historical():
    old,pin=retained(retained_cold,retained_cold.VERSION,'package_role_proof9_cold_training1.py.txt')
    data=parents()
    rows=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        raw=old['normal/'+label+'/stdout.bin']
        physical=old['normal/'+label+'-storage/rows.bin']
        need(raw==old['optimized/'+label+'/stdout.bin'] and physical==old['optimized/'+label+'-storage/rows.bin'],
             'cold kernel exact prior paired native and physical evidence')
        result,canonical=verify_seed(i,raw,physical,data)
        need(json.loads(json.dumps(result))==json.loads(old['normal/'+label+'/result.json']) and
             canonical==old['normal/'+label+'/canonical-state.bin'],'cold kernel independently rebuilt prior exact state')
        rows.append((raw,physical,result))
    return rows,(pin,tuple(x[1] for x in data))

def run(baseline,limb,output):
    executables=dict(zip(MODES,(Path(baseline).resolve(),Path(limb).resolve())))
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'cold kernel fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_cold_kernel_study.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.sources('baseline'),*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'cold kernel complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built={m:authenticate(e,ROOT,builder.TARGETS[m]) for m,e in executables.items()}
    rows,pins=historical()
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    for m,info in built.items():(output/(m+'-build.json')).write_bytes(info[0])

    def execute(label,mode,args,query,limit):
        argv=[str(executables[mode]),*map(str,args)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[mode][0]),'executable_sha256':built[mode][1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(query)}))
        rc=run_bounded_child(argv,b'',output/label,stdout_limit=limit,timeout=120)
        need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,0,[]),
             'cold kernel actual bounded successful native exit '+label)
        return ((output/label/'stdout.bin').read_bytes(),(output/label/'stderr.bin').read_bytes())

    query,lines,census=controls()
    control_file=output/'controls-request.bin';control_file.write_bytes(query)
    raw,err=execute('limb-controls','limb',['--limb-controls',control_file],query,500000)
    need(raw.splitlines()==lines and not err,'cold kernel independent signed-width and malformed-record controls')
    print(encode({'controls':census}).decode(),end='',flush=True)
    for i,seed in enumerate(SEEDS):(output/f'seed{i}-request.bin').write_bytes(request(seed))
    observations=[]
    for row in sequence():
        i,pair=row['seed_index'],row['pair'];expected,physical,old=rows[i]
        query=request(SEEDS[i]);request_file=output/f'seed{i}-request.bin'
        for mode,profile in row['order']:
            field=mode+('_profile' if profile else '')
            label=f'seed{i}-pair{pair:02d}-{field}'
            scratch=output/(label+'-storage')
            raw,err=execute(label,mode,['--profile-cold' if profile else '--timed',request_file,scratch],query,forecast()[3])
            need(raw==expected and {p.name for p in scratch.iterdir()}=={'rows.bin'} and
                 (scratch/'rows.bin').read_bytes()==physical,
                 'cold kernel every actual run equals independent prior exact transcript and entire banks '+label)
            row[field]=timing(err,profile,old['backing_receipt'])
        observations.append(row)
        print(encode(row).decode(),end='',flush=True)
    summary=summarize(observations)
    need(len(observations)==39 and sum(len(x['order']) for x in observations)==120 and
         all(authenticate(executables[m],ROOT,builder.TARGETS[m])==built[m] for m in MODES) and
         historical()[1]==pins and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()),'cold kernel complete source, parent and process census')
    report={'status':'exact-cold-kernel-paired-study-completed','source_head':head,'source_files':len(names),
            'controls':census,'observations':observations,'summary':summary,'native_calls':121,
            'numerical_parity':True,'quality_gate':False,'reservation_changed':False,
            'thirty_two_epoch_training_admitted':False}
    (output/'result.json').write_bytes(encode(report))
    print(encode({'summary':summary}).decode(),end='',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path);p.add_argument('limb',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.baseline,a.limb,a.output)
