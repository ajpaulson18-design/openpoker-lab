"""Exercise native family storage with independent exact state and capacity checks."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_family_storage as builder
from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
from scripts import replay_role_checkpoint_continuous as base
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import cases, encode, sha
from tests.role_checkpoint_continuous_reference import request
from tests.role_checkpoint_split_reference import MAX_START
from tests.role_family_storage_reference import OBSERVED_OUTPUT, controls, verify
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def retained():
    _,pack,pins = archive.load(base.PACKET,helper,pin=base.PIN,version='role-checkpoint-continuous',
        labels=('observations','builds','objects'),packager='package_role_checkpoint_continuous1.py.txt')
    return pack['observations'],pins


def run(executable,output):
    executable,output = Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'role family fresh external evidence')
    builder.register()
    sources = closure(('scripts/run_role_family_storage_matrix.py',))
    sources.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*sources),'role family committed closure')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    built = authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for n,b in sources.items():
        path = output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({
        'head':head,'python_optimized':sys.flags.optimize,'python_version':sys.version,
        'raw_sha256':{n:sha(b) for n,b in sources.items()},'committed_blobs':{n:tree[n] for n in sources},
    }))
    (output/'native-build-manifest.json').write_bytes(built[0])
    saved,pins = retained()
    original = saved['normal/result.json']
    need(sha(original)==base.REPORT and original==saved['optimized/result.json'],
         'role family original verified reference linkage')
    parents = {r['case']:r for r in helper.decode(original)['cases']}
    actions = []

    def invoke(label,args,reason=None):
        command = [str(executable),*args]
        (output/(label+'-invocation.json')).write_bytes(encode({
            'argv':command,'cwd':str(ROOT),'source_head':head,'build_manifest_sha256':sha(built[0]),
            'executable_sha256':built[1]['executable_sha256'],'stdin_bytes':0,'automatic_retries':0,
        }))
        got = run_bounded_child(command,b'',output/label,stdout_limit=OBSERVED_OUTPUT,timeout=120)
        code = 0 if reason is None else 2
        out = (output/label/'stdout.bin').read_bytes()
        err = (output/label/'stderr.bin').read_bytes()
        need((got['status'],got['actual_exit_observed'],got['returncode'],got['failures'])==('exited',True,code,[]) and
             (bool(out),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err),
             'role family exact process and private output '+label)
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return out

    control = controls(invoke('controls',['--controls']))
    runs, refused = [], []
    for label,profile,seed,start in cases():
        path = output/label
        path.mkdir()
        source = path/'request-file.bin'
        source.write_bytes(request(profile,seed,start))
        if start>MAX_START:
            invoke(label+'/overflow',[str(source),'omit-zero-families'],'continuous role lifetime, profile or absolute start')
            refused.append(label)
            continue
        historical = saved['normal/'+label+'/continuous/stdout.bin']
        need(historical==saved['optimized/'+label+'/continuous/stdout.bin'] and
             sha(historical)==parents[label]['output_sha256'],'role family exact independent parent trajectory')
        observed = []
        for mode in ('dense','omit-zero-families'):
            actual = invoke(label+'/'+mode,[str(source),mode])
            result = verify(actual,historical,mode=='omit-zero-families')
            observed.append({**result,'mode':mode,'sha256':sha(actual)})
        need(observed[1]['allocated_vector_bytes']<observed[0]['allocated_vector_bytes'] and
             observed[1]['integer_object_bytes']==observed[0]['integer_object_bytes'],
             'role family smaller actual numeric vector buffers on each admitted fixture')
        record = {'case':label,'parent_sha256':sha(historical),'layouts':observed}
        (path/'result.json').write_bytes(encode(record))
        runs.append(record)
        if label=='profile-0-ascending':
            invoke(label+'/unknown-layout',[str(source),'unknown'],'role family unknown storage layout')
    need(len(runs)==10 and len(actions)==24 and len(refused)==2 and
         authenticate(executable,ROOT,builder.TARGET)==built and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in sources.items()) and retained()[1]==pins,'role family exact final closure')
    totals = [sum(x['layouts'][i]['allocated_vector_bytes'] for x in runs) for i in range(2)]
    summary = {'status':'native-role-family-storage-passed','source_head':head,'source_files':len(sources),
               'cases':runs,'actual_vector_bytes_dense':totals[0],'actual_vector_bytes_optional':totals[1],
               'controls':control,'actions':actions,'native_calls':len(actions),'quality_gate':None}
    (output/'result.json').write_bytes(encode(summary))
    print(encode({k:v for k,v in summary.items() if k not in ('cases','actions')}).decode(),end='')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    options = parser.parse_args()
    run(options.executable,options.output)
