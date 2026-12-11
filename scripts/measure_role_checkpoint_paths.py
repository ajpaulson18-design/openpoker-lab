"""Paired, complete-call timing of two exactly verified four-epoch paths."""
import argparse
import json
from pathlib import Path
from platform import machine, platform
from statistics import median
import sys
from time import perf_counter_ns

from scripts import build_role_checkpoint_continuous as builder, joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper, replay_role_checkpoint_continuous as continuous
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_continuous_matrix import retained
from scripts.run_role_checkpoint_resume_matrix import cases, encode, sha
from tests.role_checkpoint_continuous_reference import OUTPUT as CONTINUOUS_OUTPUT, request as continuous_request
from tests.role_checkpoint_image_reference import extract
from tests.role_checkpoint_resume_reference import OUTPUT as RESUME_OUTPUT, digest, request as resume_request
from tests.role_seeded_checkpoint_reference import OUTPUT as FIRST_OUTPUT, request as first_request
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import RunClaim, run_bounded_child

LABELS = ('profile-0-ascending','profile-1-zero')
PAIRS_PER_CASE = 8
TARGETS = ('role-checkpoint-continuous','role-seeded-checkpoint','role-checkpoint-resume')
PATHS = ('continuous','split')


def load():
    (_, packet, packet_pin) = archive.load(
        continuous.PACKET,helper,pin=continuous.PIN,version='role-checkpoint-continuous',
        labels=('observations','builds','objects'),packager='package_role_checkpoint_continuous1.py.txt')
    parents, parent_pins = retained()
    return (packet['observations'],*parents),(packet_pin,*parent_pins)


def summarize(pairs):
    need(len(pairs)==PAIRS_PER_CASE*len(LABELS),'checkpoint timing complete pair census')
    results = []
    for label in LABELS:
        group = [pair for pair in pairs if pair['case']==label]
        ratios = []
        for i,pair in enumerate(group):
            order = PATHS if i%2==0 else PATHS[::-1]
            phases = pair['paths']
            need(pair['index']==i and tuple(pair['order'])==order and set(phases)==set(PATHS) and
                 all(v['duration_ns']>0 for v in phases.values()), 'checkpoint timing preset order and positive durations')
            ratios.append(phases['continuous']['duration_ns']/phases['split']['duration_ns'])
        need(len(group)==PAIRS_PER_CASE,'checkpoint timing all predeclared pairs')
        results.append({'case':label,'pairs':len(group),
                        'continuous_median_ns':median(p['paths']['continuous']['duration_ns'] for p in group),
                        'split_median_ns':median(p['paths']['split']['duration_ns'] for p in group),
                        'median_paired_continuous_over_split':median(ratios),
                        'paired_ratios':ratios})
    return results


def run(executables,output):
    output = Path(output).resolve()
    executables = dict(zip(TARGETS,map(lambda p:Path(p).resolve(),executables)))
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'checkpoint timing fresh sibling evidence directory')
    builder.register()
    names = closure(('scripts/measure_role_checkpoint_paths.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'checkpoint timing clean committed sources')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    builds = {name:authenticate(path,ROOT,name) for name,path in executables.items()}
    (one,first,last),pins = load()
    need(sha(one['normal/result.json'])==continuous.REPORT,'checkpoint timing exact accepted uninterrupted coverage')
    fixtures = {label:(profile,seed,start) for label,profile,seed,start in cases() if label in LABELS}
    need(set(fixtures)==set(LABELS),'checkpoint timing predeclared fixtures')
    for exe in executables.values():
        source = helper.decode((exe.parent/'source-identity.json').read_bytes())
        need(source['head']==continuous.ORIGIN and all(names[n] and sha(names[n])==h for n,h in source['raw_sha256'].items()),
             'checkpoint timing all binaries built from the same accepted native source closure')
    claim = RunClaim(output,head)
    try:
        for name,raw in names.items():
            path = output/'source'/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        for name,(raw,_) in builds.items():
            (output/(name+'-build-manifest.json')).write_bytes(raw)
        (output/'preflight.json').write_bytes(encode({
            'head':head,'build_head':continuous.ORIGIN,'source_sha256':{n:sha(b) for n,b in names.items()},
            'committed_blobs':{n:tree[n] for n in names},'phase_order':PATHS,'fixtures':LABELS,
            'pairs_per_case':PAIRS_PER_CASE,'python_version':sys.version,'os':platform(),'machine':machine(),
            'wall_interval':'request write through retained stdout read and exact wire identity; split includes the checkpoint handoff and second launch',
            'host_load_controlled':False,'automatic_retries':0,
        }))
        pairs = []

        def invoke(directory,target,raw,cap,expected,extra=()):
            path = directory/'request-file.bin'
            directory.mkdir()
            path.write_bytes(raw)
            command = [str(executables[target]),str(path),*extra]
            (directory/'invocation.json').write_bytes(encode({
                'argv':command,'request_sha256':sha(raw),'expected_output_sha256':sha(expected),
                'executable_sha256':builds[target][1]['executable_sha256'],
            }))
            receipt = run_bounded_child(command,b'',directory/'child',stdout_limit=cap,timeout=120)
            wire = (directory/'child'/'stdout.bin').read_bytes()
            need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
                 ('exited',True,0,[]) and wire==expected and (directory/'child'/'stderr.bin').read_bytes()==b'',
                 'checkpoint timing every complete output remains exactly verified')
            return wire,receipt['duration_seconds']

        for label in LABELS:
            profile,seed,start = fixtures[label]
            truth = (one['normal/'+label+'/continuous/stdout.bin'],first['normal/'+label+'/seeded/stdout.bin'],
                     last['normal/'+label+'/resumed/stdout.bin'])
            for i in range(PAIRS_PER_CASE):
                order = PATHS if i%2==0 else PATHS[::-1]
                pair = {'case':label,'index':i,'order':order,'paths':{}}
                location = output/label/str(i)
                location.mkdir(parents=True)
                for name in order:
                    t0 = perf_counter_ns()
                    if name=='continuous':
                        wire,elapsed = invoke(location/'continuous',TARGETS[0],continuous_request(profile,seed,start),
                                              CONTINUOUS_OUTPUT,truth[0])
                        path = {'bytes':len(wire),'native_child_seconds':(elapsed,)}
                    else:
                        early,first_elapsed = invoke(location/'first',TARGETS[1],first_request(profile,seed,start),
                                                     FIRST_OUTPUT,truth[1])
                        handoff = perf_counter_ns()
                        resumed = resume_request(profile,seed,start,extract(early))
                        expected = digest(resumed)
                        handoff_ns = perf_counter_ns()-handoff
                        late,second_elapsed = invoke(location/'resumed',TARGETS[2],resumed,RESUME_OUTPUT,truth[2],(expected,))
                        path = {'bytes':len(early)+len(late),'native_child_seconds':(first_elapsed,second_elapsed),
                                'handoff_ns':handoff_ns,'checkpoint_bytes':len(resumed)-72}
                    path['duration_ns'] = perf_counter_ns()-t0
                    pair['paths'][name] = path
                (location/'pair.json').write_bytes(encode(pair))
                pairs.append(pair)
        need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
             all(authenticate(executables[n],ROOT,n)==ident for n,ident in builds.items()) and load()[1]==pins,
             'checkpoint timing final source, binary and evidence drift')
        result = {'status':'exact-checkpoint-path-comparison-passed','head':head,'build_head':continuous.ORIGIN,
                  'pair_count':len(pairs),'native_calls':3*len(pairs),'timing':summarize(pairs),'pairs':pairs,
                  'quality_gate':None}
        (output/'result.json').write_bytes(encode(result))
        claim.finish('complete',{'native_calls':result['native_calls'],'output_sha256':sha(encode(result))})
        return result
    except BaseException as error:
        claim.finish('failed',{'error_type':type(error).__name__,'diagnostic':str(error)[:4096]})
        raise


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('continuous',type=Path)
    parser.add_argument('seeded',type=Path)
    parser.add_argument('resume',type=Path)
    parser.add_argument('output',type=Path)
    options = parser.parse_args()
    result = run((options.continuous,options.seeded,options.resume),options.output)
    print(json.dumps({k:result[k] for k in ('status','head','build_head','pair_count','native_calls','timing')},indent=2))
