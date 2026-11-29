"""Verify uninterrupted native training against the retained split trajectory."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_checkpoint_continuous as builder
from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
from scripts import replay_role_checkpoint_resume as resume, replay_role_seeded_checkpoint as seeded
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import cases, changed_word, encode, sha
from tests.role_checkpoint_continuous_reference import OUTPUT, forecast, request, verify
from tests.role_checkpoint_split_reference import MAX_START
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def retained():
    kwargs = dict(labels=('observations','builds','objects'))
    first = archive.load(seeded.PACKET,helper,pin=seeded.PIN,version='role-seeded-checkpoint',
                         packager='package_role_seeded_checkpoint1.py.txt',**kwargs)
    second = archive.load(resume.PACKET,helper,pin=resume.PIN,version='role-checkpoint-resume',
                          packager='package_role_checkpoint_resume1.py.txt',**kwargs)
    return (first[1]['observations'],second[1]['observations']),(first[2],second[2])


def run(executable,output):
    executable,output = Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'uninterrupted role fresh external evidence')
    builder.register()
    sources = closure(('scripts/run_role_checkpoint_continuous_matrix.py',))
    sources.update({name:(ROOT/name).read_bytes() for name in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*sources),'uninterrupted role committed source closure')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    identity = authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for name,raw in sources.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({
        'head':head,'python_optimized':sys.flags.optimize,'python_version':sys.version,
        'raw_sha256':{n:sha(b) for n,b in sources.items()},'committed_blobs':{n:tree[n] for n in sources},
    }))
    (output/'native-build-manifest.json').write_bytes(identity[0])
    (first,second),pins = retained()
    summary = second['normal/result.json']
    need(summary==second['optimized/result.json'] and sha(summary)==resume.ORIGINAL_REPORT,
         'uninterrupted role linked to exact prior verified continuation matrix')
    reports = {rec['case']:rec for rec in helper.decode(summary)['cases']}
    results, refusals = [], []

    def invoke(label,variant,raw,reason=None):
        parent = output/label
        path = parent/(variant+'-request.bin')
        path.write_bytes(raw)
        command = [str(executable),str(path)]
        (parent/(variant+'-invocation.json')).write_bytes(encode({
            'argv':command,'cwd':str(ROOT),'source_head':head,'executable_sha256':identity[1]['executable_sha256'],
            'build_manifest_sha256':sha(identity[0]),'request_sha256':sha(raw),'stdin_bytes':0,'automatic_retries':0,
        }))
        receipt = run_bounded_child(command,b'',parent/variant,stdout_limit=OUTPUT,timeout=120)
        code = 0 if reason is None else 2
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,code,[]),'uninterrupted role exact native exit '+label+'/'+variant)
        wire = (parent/variant/'stdout.bin').read_bytes()
        err = (parent/variant/'stderr.bin').read_bytes()
        need((bool(wire),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err),
             'uninterrupted role private refusals or successful wire')
        if code:
            refusals.append({'case':label,'variant':variant,'diagnostic':reason})
        return wire

    for label,profile,seed,start in cases():
        (output/label).mkdir()
        raw = request(profile,seed,start)
        if start>MAX_START:
            invoke(label,'lifetime-refusal',raw,'continuous role lifetime, profile or absolute start')
            continue
        prior = first['normal/'+label+'/seeded/stdout.bin']
        continuation = second['normal/'+label+'/resumed/stdout.bin']
        record = reports[label]
        need(continuation==second['optimized/'+label+'/resumed/stdout.bin'] and
             (sha(prior),sha(continuation))==(record['prior_wire_sha256'],record['output_sha256']),
             'uninterrupted role exact prior separately verified transcripts')
        native = invoke(label,'continuous',raw)
        result = verify(native,profile,seed,start,prior,continuation)
        result.update(case=label,output_sha256=sha(native),first_sha256=sha(prior),second_sha256=sha(continuation))
        (output/label/'result.json').write_bytes(encode(result))
        results.append(result)
        print(encode(result).decode(),end='',flush=True)
        if label=='profile-0-ascending':
            for count in (2,3,5):
                invoke(label,'invalid-lifetime-'+str(count),changed_word(raw,24,count),
                       'continuous role lifetime, profile or absolute start')
            invoke(label,'invalid-profile',changed_word(raw,16,2),'continuous role lifetime, profile or absolute start')
            invoke(label,'trailing',raw+b'\0','role input trailing bytes')
    need(len(results)==10 and len(refusals)==7 and git('rev-parse','HEAD').decode().strip()==head and
         authenticate(executable,ROOT,builder.TARGET)==identity and all((ROOT/n).read_bytes()==b for n,b in sources.items()) and
         retained()[1]==pins,'uninterrupted role final scope and source, executable and evidence stability')
    (output/'result.json').write_bytes(encode({
        'status':'native-role-continuous-four-epochs-passed','source_head':head,'source_files':len(sources),
        'forecast':forecast(),'cases':results,'refusals':refusals,'coordinates':sum(x['coordinates'] for x in results),
        'native_calls':len(results)+len(refusals),'quality_gate':None,
    }))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    opts = parser.parse_args()
    run(opts.executable,opts.output)
