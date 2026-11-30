"""Verify scheduled proof9 native admission with exact historical trajectory parity."""
import argparse
import json
from pathlib import Path
import struct
import sys

from scripts import build_role_proof9_scheduled as builder, joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper, replay_role_proof9_five_worlds as native
from scripts import replay_role_proof9_quality as reference
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof9_five_worlds_wire_reference import OUT,forecast,request,verify
from tests.role_proof9_quality_reference import SEEDS
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.virtual_role_walk_wire_reference import Reader
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

REGRET_ROWS=76
T=5
ROWS=203
# The existing work unit charges remain unchanged. Only the admitted
# count of quantizations and permitted export epochs is reduced.
DELTA=T*(ROWS-REGRET_ROWS)*12000+(T*(T+1)//2-T)*ROWS*(256+4*(23+13+8))+128*(T-1)


def scheduled_forecast():
    previous=list(forecast())
    result=previous.copy()
    result[0]-=DELTA
    result[8]-=DELTA
    need(DELTA==8497472 and result[0]==105142134 and result[8]==18289928,
         'scheduled proof9 exact independent reduced admission')
    return tuple(result)


def scheduled_request(seed,count=5,profile=2,start=0):
    return b'OPLR9I02'+request(seed,count,profile,start)[8:]


def verify_scheduled(raw,seed,original_wire,ref,policy):
    reader=Reader(raw,OUT)
    reader.magic(b'OPLR9E02')
    need(reader.words(20)==(1,2,0,T,*scheduled_forecast()) and reader.take(32)==seed,
         'scheduled proof9 independently reduced complete header')
    keys,owned={},{}
    quantized=[]
    for epoch in range(1,T+1):
        value=stage(take_world(reader,epoch),keys,owned)
        need(value[5]<=REGRET_ROWS,'scheduled proof9 exact per-epoch regret row receipt')
        quantized.append(value[5])
    need(raw[-24:-16]==b'OPLR9F02','scheduled proof9 final frame identity')
    normalized=bytearray(raw)
    normalized[:8]=b'OPLR9E01'
    struct.pack_into('<16Q',normalized,40,*forecast())
    normalized[-24:-16]=b'OPLR9F01'
    need(bytes(normalized)==original_wire,'scheduled proof9 complete unchanged historical body and accounting')
    result,canonical=verify(bytes(normalized),seed,ref,policy)
    need(result['quality_gate'] is False,'scheduled proof9 retained quality miss')
    return {**result,'quantized_per_epoch':quantized,'normalized_sha256':sha(normalized)},canonical


def retained(module,version,packager):
    _,data,pins=archive.load(module.PACKET,helper,pin=module.PIN,version=version,
        labels=('observations','builds','objects'),packager=packager)
    return data['observations'],pins


def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'scheduled native fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_scheduled_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'scheduled native committed source closure')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
          for line in git('ls-tree','-r',head).decode().splitlines()}
    built=authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build-manifest.json').write_bytes(built[0])
    previous,pins=retained(native,'role-proof9-five-worlds','package_role_proof9_five_worlds1.py.txt')
    saved,reference_pins=retained(reference,'role-proof9-quality','package_role_proof9_quality2.py.txt')
    actions=[]

    def execute(label,given=None,reason=None,option=None):
        if given is None:
            need(option=='--scheduled-controls','scheduled native closed synthetic control')
            argv=[str(executable),option]
        else:
            query=output/(label+'-request.bin')
            query.write_bytes(given)
            argv=[str(executable),str(query)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':None if given is None else sha(given)}))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=OUT,timeout=120)
        code=0 if reason is None else 2
        wire=(output/label/'stdout.bin').read_bytes();err=(output/label/'stderr.bin').read_bytes()
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,code,[]) and (bool(wire),bool(err))==(code==0,code==2) and
             (reason is None or reason.encode() in err),'scheduled native exact exit and stream '+label)
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return wire

    controls=execute('scheduled-controls',option='--scheduled-controls')
    need(controls.splitlines()==[b'SCHEDULED_QUANTIZER_GUARD_PASS 1 4',b'SCHEDULED_EXPORT_GUARD_PASS 1 0'],
         'scheduled native exact private pre-allocation and premature-export guards')
    results=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        prefix=f'attempt2/{i}/normal'
        report=saved[prefix+'/result.json'];policy=saved[prefix+'/policy-5.json']
        old=previous['normal/'+label+'/stdout.bin']
        need(sha(report)==reference.REPORTS[i] and report==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'] and
             old==previous['optimized/'+label+'/stdout.bin'],'scheduled native pinned exact baseline')
        wire=execute(label,scheduled_request(seed))
        result,canonical=verify_scheduled(wire,seed,old,helper.decode(report),policy)
        result.update(seed_index=i,native_sha256=sha(wire),canonical_state_sha256=sha(canonical),
                      original_native_sha256=sha(old))
        (output/label/'canonical-state.bin').write_bytes(canonical)
        (output/label/'result.json').write_bytes(encode(result))
        results.append(result)
        print(encode(result).decode(),end='',flush=True)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',scheduled_request(SEEDS[0],profile=0),reason),
        ('wrong-count',scheduled_request(SEEDS[0],count=4),reason),
        ('wrong-start',scheduled_request(SEEDS[0],start=1),reason),
        ('unknown-seed',scheduled_request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',scheduled_request(SEEDS[0])+b'\0','role input trailing bytes'),
    ):
        execute(label,given,diagnostic)
    need(len(results)==3 and len(actions)==9 and authenticate(executable,ROOT,builder.TARGET)==built and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         retained(native,'role-proof9-five-worlds','package_role_proof9_five_worlds1.py.txt')[1]==pins and
         retained(reference,'role-proof9-quality','package_role_proof9_quality2.py.txt')[1]==reference_pins,
         'scheduled native exact complete unchanged source and evidence')
    summary={'status':'verified-native-proof9-scheduled-five-worlds-completed','source_head':head,'source_files':len(names),
             'forecast':scheduled_forecast(),'previous_forecast':forecast(),'quantized_rows_per_epoch_bound':REGRET_ROWS,
             'allowed_export_epochs':[T],'forecast_work_reduction':DELTA,'results':results,'actions':actions,
             'coordinates':sum(x['coordinates'] for x in results),'native_calls':len(actions),'quality_gate':False}
    (output/'result.json').write_bytes(encode(summary))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    opts=parser.parse_args()
    run(opts.executable,opts.output)
