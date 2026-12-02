"""Execute and check the bounded five-world native contract from committed sources."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_five_worlds as builder, replay_joint_two_epoch_packet as helper
from scripts import replay_role_checkpoint_continuous as baseline
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import cases, encode, sha
from scripts.run_role_fifth_reference import retained
from tests.role_fifth_world_reference import FifthReference, MAX_START, fourth_image
from tests.role_five_worlds_wire_reference import OUT, forecast, request, verify
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

CONTROL = [b'TYPED_PREALLOCATION_PASS 49 196 200',b'SEMANTIC_VISITS_PASS 680 2720 4 8']
DOMAIN = 'five-world role lifetime, profile or absolute start'


def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'five-world native fresh external evidence')
    builder.register()
    names=closure(('scripts/run_role_five_worlds_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'five-world native committed closure')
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
    original=saved['normal/result.json']
    need(sha(original)==baseline.REPORT and original==saved['optimized/result.json'],'five-world exact accepted T4 matrix')
    hashes={x['case']:x['output_sha256'] for x in helper.decode(original)['cases']}
    actions=[]

    def execute(label,args,reject=None):
        argv=[str(executable),*args]
        (output/(label+'-invocation.json')).write_bytes(encode({
            'argv':argv,'cwd':str(ROOT),'source_head':head,'build_manifest_sha256':sha(built[0]),
            'executable_sha256':built[1]['executable_sha256'],'stdin_bytes':0,'automatic_retries':0,
        }))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=OUT,timeout=120)
        code=0 if reject is None else 2
        out=(output/label/'stdout.bin').read_bytes()
        err=(output/label/'stderr.bin').read_bytes()
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==('exited',True,code,[]) and
             (bool(out),bool(err))==(code==0,code==2) and (reject is None or reject.encode() in err),
             'five-world exact observed exit and stream '+label)
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reject})
        return out

    need(execute('typed-controls',['--typed-controls']).splitlines()==CONTROL,
         'five-world allocation refusal and semantic-visit versus retained-cell control')
    results=[]
    for label,profile,seed,start in cases():
        path=output/label
        path.mkdir()
        req=path/'request-file.bin'
        req.write_bytes(request(profile,seed,start))
        if start>MAX_START:
            execute(label+'/lifetime',[str(req)],DOMAIN)
            continue
        fourth=saved['normal/'+label+'/continuous/stdout.bin']
        need(sha(fourth)==hashes[label] and fourth==saved['optimized/'+label+'/continuous/stdout.bin'],
             'five-world exact independently accepted first four worlds')
        wire=execute(label+'/five',[str(req)])
        ref=FifthReference(profile,seed,start)
        ref.load(fourth_image(fourth))
        expect=ref.advance()
        (path/'independent-world.bin').write_bytes(expect[0])
        (path/'independent-state.bin').write_bytes(expect[1])
        record={**verify(wire,profile,seed,start,fourth,expect),'case':label,
                'native_sha256':sha(wire),'fifth_world_sha256':sha(expect[0]),'fifth_state_sha256':sha(expect[1])}
        (path/'result.json').write_bytes(encode(record))
        results.append(record)
        if label=='profile-0-ascending':
            for variant,bad,reason in (
                ('four',request(profile,seed,start,4),DOMAIN),('six',request(profile,seed,start,6),DOMAIN),
                ('profile',request(2,seed,start),DOMAIN),('trailing',request(profile,seed,start)+b'\0','role input trailing bytes'),
            ):
                bad_path=path/(variant+'-request.bin')
                bad_path.write_bytes(bad)
                execute(label+'/'+variant,[str(bad_path)],reason)
    need(len(results)==10 and len(actions)==17 and authenticate(executable,ROOT,builder.TARGET)==built and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         retained()[1]==pins,'five-world complete stable case, compiler and source closure')
    summary={'status':'verified-native-five-worlds-passed','source_head':head,'source_files':len(names),
             'forecast':forecast(),'cases':results,'actions':actions,'native_calls':len(actions),
             'coordinates':sum(x['coordinates'] for x in results),'quality_gate':None}
    (output/'result.json').write_bytes(encode(summary))
    print(encode({k:v for k,v in summary.items() if k not in ('cases','actions')}).decode(),end='')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    opts=parser.parse_args()
    run(opts.executable,opts.output)
