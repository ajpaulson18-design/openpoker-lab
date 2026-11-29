"""Resume authenticated native checkpoints and retain exact independent comparisons."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from scripts import build_role_checkpoint_resume as builder
from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
from scripts import replay_role_checkpoint_image as checked
from scripts import replay_role_checkpoint_split as split
from scripts import replay_role_seeded_checkpoint as seeded
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_seeded_checkpoint_matrix import cases
from tests.role_checkpoint_image_reference import extract, image_rows
from tests.role_checkpoint_resume_reference import INPUT, OUTPUT, digest, forecast, request, verify
from tests.role_checkpoint_split_reference import MAX_START
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def sha(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,indent=2)+'\n').encode()


def retained():
    kwargs = dict(labels=('observations','builds','objects'))
    original = archive.load(seeded.PACKET,helper,pin=seeded.PIN,version='role-seeded-checkpoint',
                            packager='package_role_seeded_checkpoint1.py.txt',**kwargs)
    verified = archive.load(checked.PACKET,helper,pin=checked.PIN,version='role-checkpoint-image',
                            packager='package_role_checkpoint_image1.py.txt',**kwargs)
    reference = archive.load(split.PACKET,helper,pin=split.PIN,version='role-checkpoint-split',
                             packager='package_role_checkpoint_split1.py.txt',**kwargs)
    return tuple((x[1]['observations'],x[2]) for x in (original,verified,reference))


def changed_word(data, offset, word):
    return data[:offset]+struct.pack('<Q',word)+data[offset+8:]


def malformed(raw):
    authentic = digest(raw)
    for name,offset in (('seed',40),('profile',16),('epoch',24),('image',len(raw)-1)):
        mutation = raw[:offset]+bytes([raw[offset]^1])+raw[offset+1:]
        yield 'different-'+name,mutation,authentic,'does not match the trusted digest'
    yield 'untrusted-digest',raw,'00'*32,'does not match the trusted digest'
    yield 'truncated-request',raw[:71],digest(raw[:71]),'request read or header length'
    large = raw.ljust(INPUT+1,b'\0')
    yield 'oversized-request',large,digest(large),'bounded regular request file'
    for name,offset,word,reason in (
        ('profile-domain',16,2,'absolute lifetime or image extent'),
        ('wire-extent',32,len(raw),'absolute lifetime or image extent'),
        ('cumulative-lifetime',80,4,'header, carriers and complete byte extent'),
        ('wrong-final-policy',len(raw)-8,(1<<52)+1,'signed regret, average or policy bound'),
        ('wrong-row-identity',72+56,2,'row actor, hand, menu or slot domain'),
    ):
        mutation = changed_word(raw,offset,word)
        yield name,mutation,digest(mutation),reason
    rows, _nr, _ns = image_rows(raw[72:])
    # Copy an entire earlier well-formed row over the last compatible menu.
    # This exercises the owner after several valid staged rows are present.
    for prior,_,prior_position in rows[:-1]:
        last,_,last_position = rows[-1]
        if prior[-1]==last[-1]:
            extent = 40+64*prior[-1]
            mutation = raw[:72+last_position]+raw[72+prior_position:72+prior_position+extent]
            yield 'late-duplicate-row',mutation,digest(mutation),'duplicate full information row'
            break
    else:
        raise ValueError('role resume fixture needs a late duplicate of the same menu width')


def run(executable, output):
    executable, output = Path(executable).resolve(), Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'role resume fresh sibling evidence directory')
    builder.register()
    sources = closure(('scripts/run_role_checkpoint_resume_matrix.py',))
    sources.update({name:(ROOT/name).read_bytes() for name in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*sources),'role resume committed source closure')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()
    for name,raw in sources.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    identity = authenticate(executable,ROOT,builder.TARGET)
    (output/'native-build-manifest.json').write_bytes(identity[0])
    (output/'source-identity.json').write_bytes(encode({
        'head':head,'python_optimized':sys.flags.optimize,'python_version':sys.version,
        'raw_sha256':{name:sha(body) for name,body in sources.items()},
        'committed_blobs':{name:tree[name] for name in sources},
    }))
    (original,original_pin),(validated,validated_pin),(reference,reference_pin) = retained()
    originals = {}
    results, refusals = [], []

    def invoke(directory,label,raw,expected,reason=None):
        parent = output/directory
        path = parent/(label+'-request.bin')
        path.write_bytes(raw)
        command = [str(executable),str(path),expected]
        (parent/(label+'-invocation.json')).write_bytes(encode({
            'argv':command,'cwd':str(ROOT),'source_head':head,'executable_sha256':identity[1]['executable_sha256'],
            'build_manifest_sha256':sha(identity[0]),'request_sha256':sha(raw),'stdin_bytes':0,'automatic_retries':0,
        }))
        receipt = run_bounded_child(command,b'',parent/label,stdout_limit=OUTPUT,timeout=120)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,0 if reason is None else 2,[]),'role resume native exit '+directory+'/'+label)
        stdout = (parent/label/'stdout.bin').read_bytes()
        stderr = (parent/label/'stderr.bin').read_bytes()
        need((bool(stdout),bool(stderr))==(reason is None,reason is not None) and
             (reason is None or reason.encode() in stderr),'role resume private rejection '+directory+'/'+label)
        if reason is not None:
            refusals.append({'case':directory,'variant':label,'diagnostic':reason})
        return stdout

    for label,profile,seed,start in cases():
        (output/label).mkdir()
        historical = original['normal/'+label+'/seeded/stdout.bin']
        image = extract(historical)
        evidence = helper.decode(validated['normal/'+label+'/result.json'])
        need(image==validated['normal/'+label+'/validated-image.bin'] and
             evidence['parent_pin']==list(seeded.PIN) and evidence['parent_sha256']==sha(historical),
             'role resume independently validated provenance')
        raw = request(profile,seed,start,image)
        if start>MAX_START:
            invoke(label,'lifetime-refusal',raw,digest(raw),'absolute lifetime or image extent')
            continue
        proof_path = label+'.json'
        truth = reference['study/normal-results/'+proof_path]
        need(truth==reference['study/optimized-results/'+proof_path],
             'role resume independently retained normal/optimized parity')
        ref = helper.decode(truth)
        need((ref['case'],ref['profile'],ref['seed'],ref['start_epoch'])==(label,profile,seed.hex(),start)
             and len(ref['continuation'])==2,'role resume independently retained schedule identity')
        result = verify(invoke(label,'resumed',raw,digest(raw)),profile,seed,start,image,ref['continuation'])
        result.update(case=label,prior_wire_sha256=sha(historical),reference_sha256=sha(truth),
                      output_sha256=sha((output/label/'resumed'/'stdout.bin').read_bytes()))
        (output/label/'result.json').write_bytes(encode(result))
        results.append(result)
        originals[label] = raw
        print(json.dumps(result),flush=True)
    label = 'profile-0-ascending'
    for variant,raw,expected,reason in malformed(originals[label]):
        invoke(label,variant,raw,expected,reason)
    need(len(results)==10 and len(refusals)==15 and authenticate(executable,ROOT,builder.TARGET)==identity and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==raw for n,raw in sources.items()) and
         tuple(pin for _,pin in retained())==(original_pin,validated_pin,reference_pin),
         'role resume complete matrix and final source, executable and evidence drift')
    summary = {'status':'native-role-checkpoint-resume-passed','source_head':head,'source_files':len(sources),
               'forecast':forecast(),'cases':results,'refusals':refusals,'native_calls':len(results)+len(refusals),
               'coordinates':sum(x['coordinates'] for x in results),'quality_gate':None}
    (output/'result.json').write_bytes(encode(summary))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    options = parser.parse_args()
    run(options.executable,options.output)
