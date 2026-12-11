"""Check native nine-card five-world policies and exact quality from saved data."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof9_five_worlds as builder, joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper, replay_role_proof9_quality as reference
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof9_five_worlds_wire_reference import OUT,forecast,request,verify
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def retained():
    _,data,pins=archive.load(reference.PACKET,helper,pin=reference.PIN,version='role-proof9-quality',
        labels=('observations','builds','objects'),packager='package_role_proof9_quality2.py.txt')
    return data['observations'],pins


def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'proof9 native quality fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_five_worlds_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'proof9 native committed source closure')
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
    saved,pins=retained()
    actions=[]

    def execute(label,given,refusal=None):
        query=output/(label+'-request.bin')
        query.write_bytes(given)
        argv=[str(executable),str(query)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given)}))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=OUT,timeout=120)
        code=0 if refusal is None else 2
        out=(output/label/'stdout.bin').read_bytes()
        err=(output/label/'stderr.bin').read_bytes()
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,code,[]) and (bool(out),bool(err))==(code==0,code==2) and
             (refusal is None or refusal.encode() in err),'proof9 native exact observed native exit and stream '+label)
        actions.append({'mode':label,'expected_exit':code,'diagnostic':refusal})
        return out

    results=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        prefix=f'attempt2/{i}/normal'
        report=saved[prefix+'/result.json']
        policy=saved[prefix+'/policy-5.json']
        ref=helper.decode(report)
        need(sha(report)==reference.REPORTS[i] and report==saved[prefix.replace('/normal','/optimized')+'/result.json']
             and policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'],
             'proof9 native exact source-bound independent report and policy')
        wire=execute(label,request(seed))
        result,canonical=verify(wire,seed,ref,policy)
        result.update(seed_index=i,native_sha256=sha(wire),reference_report_sha256=sha(report),
                      reference_policy_sha256=sha(policy),canonical_state_sha256=sha(canonical))
        (output/label/'canonical-state.bin').write_bytes(canonical)
        (output/label/'result.json').write_bytes(encode(result))
        results.append(result)
        print(encode(result).decode(),end='',flush=True)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',request(SEEDS[0],profile=0),reason),
        ('wrong-count',request(SEEDS[0],count=4),reason),
        ('wrong-start',request(SEEDS[0],start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',request(SEEDS[0])+b'\0','role input trailing bytes'),
    ):
        execute(label,given,diagnostic)
    need(len(results)==3 and len(actions)==8 and all(x['quality_gate'] is False for x in results) and
         authenticate(executable,ROOT,builder.TARGET)==built and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()) and retained()[1]==pins,
         'proof9 native complete unchanged closure and retained target misses')
    summary={'status':'verified-native-proof9-five-worlds-completed','source_head':head,'source_files':len(names),
             'forecast':forecast(),'results':results,'actions':actions,'coordinates':sum(x['coordinates'] for x in results),
             'native_calls':len(actions),'quality_gate':False}
    (output/'result.json').write_bytes(encode(summary))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    opts=parser.parse_args()
    run(opts.executable,opts.output)
