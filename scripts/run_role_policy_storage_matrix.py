"""Compare explicit and derived uniform policies in the shared native Store."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_family_storage as builder, replay_joint_two_epoch_packet as helper
from scripts import replay_role_checkpoint_continuous as baseline
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_family_storage_matrix import cases, encode, request, retained, sha
from tests.role_checkpoint_split_reference import MAX_START
from tests.role_policy_storage_reference import POLICY_OUTPUT, controls, verify
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(executable,output):
    executable,output = Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'role policy storage fresh sibling evidence')
    builder.register()
    names = closure(('scripts/run_role_policy_storage_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'role policy storage committed source closure')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    build = authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for n,b in names.items():
        path = output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build-manifest.json').write_bytes(build[0])
    saved,pins = retained()
    original = saved['normal/result.json']
    need(sha(original)==baseline.REPORT and original==saved['optimized/result.json'],'role policy exact baseline scope')
    parents = {row['case']:row for row in helper.decode(original)['cases']}
    actions = []

    def invoke(label,args,reason=None):
        argv = [str(executable),*args]
        (output/(label+'-invocation.json')).write_bytes(encode({
            'argv':argv,'cwd':str(ROOT),'source_head':head,'build_manifest_sha256':sha(build[0]),
            'executable_sha256':build[1]['executable_sha256'],'stdin_bytes':0,'automatic_retries':0,
        }))
        r = run_bounded_child(argv,b'',output/label,stdout_limit=POLICY_OUTPUT,timeout=120)
        code = 0 if reason is None else 2
        stdout = (output/label/'stdout.bin').read_bytes()
        stderr = (output/label/'stderr.bin').read_bytes()
        need((r['status'],r['actual_exit_observed'],r['returncode'],r['failures'])==('exited',True,code,[]) and
             (bool(stdout),bool(stderr))==(code==0,code==2) and (reason is None or reason.encode() in stderr),
             'role policy storage exact process exit and wire '+label)
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return stdout

    control = controls(invoke('controls',['--policy-controls']))
    results = []
    for label,profile,seed,start in cases():
        case = output/label
        case.mkdir()
        source = case/'request-file.bin'
        source.write_bytes(request(profile,seed,start))
        if start>MAX_START:
            invoke(label+'/overflow',[str(source),'omit-uniform-policies','observe-policy'],
                   'continuous role lifetime, profile or absolute start')
            continue
        prior = saved['normal/'+label+'/continuous/stdout.bin']
        need(sha(prior)==parents[label]['output_sha256'] and prior==saved['optimized/'+label+'/continuous/stdout.bin'],
             'role policy exact independent native baseline')
        variants = []
        for mode in ('omit-zero-families','omit-uniform-policies'):
            wire = invoke(label+'/'+mode,[str(source),mode,'observe-policy'])
            record = verify(wire,prior,mode=='omit-uniform-policies')
            variants.append({**record,'mode':mode,'sha256':sha(wire)})
        need(variants[1]['policy_slots']<variants[0]['policy_slots'] and
             variants[1]['allocated_vector_bytes']==variants[0]['allocated_vector_bytes'],
             'role policy smaller measured buffers with identical optional R/A')
        record = {'case':label,'parent_sha256':sha(prior),'layouts':variants}
        (case/'result.json').write_bytes(encode(record))
        results.append(record)
        if label=='profile-0-ascending':
            invoke(label+'/observe-required',[str(source),'omit-uniform-policies'],'role family unknown storage layout')
    need(len(results)==10 and len(actions)==24 and authenticate(executable,ROOT,builder.TARGET)==build and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         retained()[1]==pins,'role policy final unchanged build, sources and baseline evidence')
    summary = {'status':'native-role-uniform-policy-storage-passed','source_head':head,'source_files':len(names),
               'cases':results,'controls':control,'actions':actions,'native_calls':len(actions),'quality_gate':None}
    for field in ('policy_slots','policy_vector_bytes','total_numeric_vector_bytes'):
        summary[field] = [sum(x['layouts'][i][field] for x in results) for i in range(2)]
    (output/'result.json').write_bytes(encode(summary))
    print(encode({k:v for k,v in summary.items() if k not in ('cases','actions')}).decode(),end='')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    opts = parser.parse_args()
    run(opts.executable,opts.output)
