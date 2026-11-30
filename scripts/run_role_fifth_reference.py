"""Freeze and record independent fifth-world continuations from the accepted T4 archive."""
import argparse
from pathlib import Path
import sys

from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as packet
from scripts import replay_role_checkpoint_continuous as base
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import cases, encode, sha
from tests.role_fifth_world_reference import FifthReference, MAX_START, fourth_image, resources


def retained():
    _, data, pins = archive.load(base.PACKET,packet,pin=base.PIN,version='role-checkpoint-continuous',
        labels=('observations','builds','objects'),packager='package_role_checkpoint_continuous1.py.txt')
    return data['observations'],pins


def run(output):
    output = Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'fifth reference fresh sibling evidence')
    names = closure(('scripts/run_role_fifth_reference.py',))
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'fifth reference committed source closure')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    parent,pins = retained()
    previous = parent['normal/result.json']
    need(previous==parent['optimized/result.json'] and sha(previous)==base.REPORT,'fifth reference accepted T4 report')
    digests = {x['case']:x['output_sha256'] for x in packet.decode(previous)['cases']}
    output.mkdir()
    for n,b in names.items():
        path = output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    results,refusals = [],[]
    for label,profile,seed,start in cases():
        if start>MAX_START:
            try:
                FifthReference(profile,seed,start)
            except ValueError as error:
                need(str(error)=='fifth reference closed request domain','fifth reference exact early rejection')
                refusals.append(label)
                continue
            raise ValueError('fifth reference absolute lifetime incorrectly accepted')
        reference = parent['normal/'+label+'/continuous/stdout.bin']
        need(sha(reference)==digests[label] and reference==parent['optimized/'+label+'/continuous/stdout.bin'],
             'fifth reference original verified T4 bytes')
        admitted = resources(profile)
        initial = fourth_image(reference)
        oracle = FifthReference(profile,seed,start)
        oracle.load(initial)
        raw,state = oracle.advance()
        case = output/label
        case.mkdir()
        (case/'fifth-world.bin').write_bytes(raw)
        (case/'fifth-state.bin').write_bytes(state)
        row = {'case':label,'source_t4_sha256':sha(reference),'input_state_sha256':sha(initial),
               'raw_sha256':sha(raw),'state_sha256':sha(state),'raw_bytes':len(raw),'state_bytes':len(state),
               'final_rows':len(oracle.numeric),'final_slots':sum(len(x[0]) for x in oracle.numeric.values()),
               'forecast':admitted,'reference_actual':oracle.meter.receipt()}
        (case/'result.json').write_bytes(encode(row))
        results.append(row)
    need(len(results)==10 and len(refusals)==2 and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()) and retained()[1]==pins,'fifth reference complete stable scope')
    summary = {'status':'independent-fifth-world-reference-passed','source_head':head,'sources':len(names),
               'parent_archive_sha256':pins,'cases':results,'absolute_lifetime_refusals':refusals,
               'native_calls':0,'quality_gate':None}
    (output/'result.json').write_bytes(encode(summary))
    print(encode({k:v for k,v in summary.items() if k!='cases'}).decode(),end='')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    run(parser.parse_args().output)
