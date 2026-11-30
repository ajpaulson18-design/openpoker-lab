"""Verify exact direct-stage domain, authorization, and independently replayed policies."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof9_direct_stage as builder,replay_role_proof9_leased_catalog as leased
from scripts import replay_role_proof9_quality as reference
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.replay_joint_two_epoch_packet import decode
from scripts.run_role_proof9_leased_catalog_matrix import parents as prior_parents
from scripts.run_role_proof9_scheduled_matrix import retained
from tests.role_proof9_direct_stage_reference import forecast,request,verify
from tests.role_proof9_five_worlds_wire_reference import OUT
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

CONTROL=[b'DIRECT_STORE_MASS_PASS 0',b'DIRECT_STORE_SHAPE_PASS 0',b'DIRECT_STORE_CENTER_PASS 0',
         b'DIRECT_STORE_DENOMINATOR_PASS 0',b'DIRECT_STORE_REGRET_BOUND_PASS 0',
         b'DIRECT_FACADE_CENTER_PASS 0',b'DIRECT_FACADE_AVERAGE_PASS 0',
         b'DIRECT_FACADE_REGRET_BOUND_PASS 0',b'DIRECT_FACADE_UNVISITED_PASS 0']


def parents():
    return (retained(leased,'role-proof9-leased-catalog-five-worlds','package_role_proof9_leased_catalog1.py.txt'),
            *prior_parents())


def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'direct stage fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_direct_stage_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'direct stage exact committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built=authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names.items()}}))
    (output/'native-build-manifest.json').write_bytes(built[0])
    data=parents()
    (base,_),(scheduled,_),(old,_),(saved,_)=data
    actions=[]

    def execute(label,given=None,reason=None):
        if given is None:
            need(label=='direct-stage-controls','direct stage closed synthetic control')
            argv=[str(executable),'--direct-stage-controls']
        else:
            query=output/(label+'-request.bin');query.write_bytes(given)
            argv=[str(executable),str(query)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':None if given is None else sha(given)}))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=OUT,timeout=120)
        raw=(output/label/'stdout.bin').read_bytes();err=(output/label/'stderr.bin').read_bytes()
        code=0 if reason is None else 2
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,code,[]) and (bool(raw),bool(err))==(code==0,code==2) and
             (reason is None or reason.encode() in err),'direct stage exact native exit and private refusal '+label)
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return raw

    need(execute('direct-stage-controls').splitlines()==CONTROL,'direct stage nine exact authorization and arithmetic guards')
    results=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';prefix=f'attempt2/{i}/normal'
        ref=saved[prefix+'/result.json'];policy=saved[prefix+'/policy-5.json']
        raw_base=base['normal/'+label+'/stdout.bin'];raw_scheduled=scheduled['normal/'+label+'/stdout.bin'];raw_old=old['normal/'+label+'/stdout.bin']
        need(sha(ref)==reference.REPORTS[i] and ref==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'] and
             raw_base==base['optimized/'+label+'/stdout.bin'] and raw_scheduled==scheduled['optimized/'+label+'/stdout.bin'] and
             raw_old==old['optimized/'+label+'/stdout.bin'],'direct stage pinned complete old numerical evidence')
        wire=execute(label,request(seed))
        result,canonical=verify(wire,seed,raw_base,raw_scheduled,raw_old,decode(ref),policy)
        result.update(seed_index=i,native_sha256=sha(wire),canonical_state_sha256=sha(canonical),leased_native_sha256=sha(raw_base))
        (output/label/'canonical-state.bin').write_bytes(canonical);(output/label/'result.json').write_bytes(encode(result))
        results.append(result)
        print(encode(result).decode(),end='',flush=True)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',request(SEEDS[0],profile=0),reason),('wrong-count',request(SEEDS[0],count=4),reason),
        ('wrong-start',request(SEEDS[0],start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',request(SEEDS[0])+b'\0','role input trailing bytes'),
    ):
        execute(label,given,diagnostic)
    need(len(results)==3 and len(actions)==9 and all(x['quality_gate'] is False for x in results) and
         authenticate(executable,ROOT,builder.TARGET)==built and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()) and tuple(x[1] for x in parents())==tuple(x[1] for x in data),
         'direct stage complete unchanged source and evidence')
    summary={'status':'verified-native-proof9-direct-stage-completed','source_head':head,'source_files':len(names),
        'forecast':forecast(),'accounting_changed':False,'results':results,'actions':actions,
        'coordinates':sum(x['coordinates'] for x in results),'native_calls':len(actions),'quality_gate':False}
    (output/'result.json').write_bytes(encode(summary))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.executable,a.output)
