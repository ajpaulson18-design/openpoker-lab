"""Source-frozen exact role phase measurement, with disabled/enabled overhead controls."""
import argparse
from itertools import permutations
import json
from pathlib import Path
import re
import statistics
import sys

from scripts import build_role_proof9_phase as diagnostic,build_role_proof9_leased_catalog as direct
from scripts import replay_role_proof9_leased_catalog as historical,replay_role_proof9_quality as reference
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof9_leased_catalog_matrix import parents
from scripts.run_role_proof9_scheduled_matrix import retained
from tests.role_proof9_leased_catalog_reference import request,verify
from tests.role_proof9_five_worlds_wire_reference import OUT
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

MODES=('direct','disabled','enabled')
TRIPLETS=12
WARMUPS=1
POSITIONS=('chance_lease_setup','walk_construction','traversal','seal','stage',
           'raw_serialization','lease_finalize','commit','return')
MAX_NS=120000000000
DIAGNOSTIC=(8192,256,16384)
TIMING=re.compile(rb'ROLE_WALK_NS ([1-9][0-9]*) ROLE_EXPORT_NS ([1-9][0-9]*)')
ORDER=tuple(permutations(MODES))


def parse_timing(raw,mode):
    need(mode in MODES and 0<len(raw)<=4096 and raw.endswith(b'\n'),'phase bounded timing stream')
    lines=raw.replace(b'\r\n',b'\n').split(b'\n')[:-1]
    need(len(lines)==(7 if mode=='enabled' else 1),'phase complete fixed timing lines')
    match=TIMING.fullmatch(lines[0])
    need(match is not None,'phase exact outer timing line')
    walk,export=map(int,match.groups())
    need(0<walk<=MAX_NS and 0<export<=MAX_NS,'phase positive bounded outer timings')
    result={'walk_ns':walk,'export_ns':export}
    if mode!='enabled':return result
    scope=lines[1].split(b' ')
    need(scope==[b'ROLE_PHASE_SCOPE',b'5',b'50',*(str(x).encode() for x in DIAGNOSTIC),str(walk).encode()],
         'phase exact fixed recorder census/reservation')
    marks=[]
    previous=0
    totals={name:0 for name in POSITIONS}
    epoch_ns=0
    for i,line in enumerate(lines[2:]):
        tokens=line.split(b' ')
        need(len(tokens)==12 and tokens[:2]==[b'ROLE_PHASE_EPOCH',str(i+1).encode()] and
             all(re.fullmatch(rb'0|[1-9][0-9]*',v) and len(v)<=12 for v in tokens[2:]),'phase exact epoch marker grammar')
        values=list(map(int,tokens[2:]))
        need(previous<=values[0] and values==sorted(values) and values[-1]<=walk,
             'phase ordered nonoverlapping bounded markers')
        need(values[-1]>values[0],'phase positive world span')
        previous=values[-1];marks.append(values)
        epoch_ns+=values[-1]-values[0]
        for name,a,b in zip(POSITIONS,values,values[1:]):
            totals[name]+=b-a
    need(len(marks)==5 and sum(totals.values())==epoch_ns<=walk,'phase exact nonoverlapping exhaustive census')
    totals['outer_residual']=walk-epoch_ns
    result.update(marks=marks,phase_ns=totals,clock_reads=50)
    return result


def order(seed_index,triplet):
    need(0<=seed_index<3 and 0<=triplet<TRIPLETS+WARMUPS,'phase fixed triplet address')
    return ORDER[(seed_index+triplet)%len(ORDER)]


def summarize(records):
    med=statistics.median
    need(len(records)==3*(TRIPLETS+WARMUPS),'phase fixed full observation census')
    measures=[r for r in records if not r['warmup']]
    pooled={name:[] for name in ('disabled_over_direct','enabled_over_disabled','enabled_over_direct')}
    seeds=[]
    def phases(rows):
        durations={n:sum(row['enabled']['phase_ns'][n] for row in rows) for n in (*POSITIONS,'outer_residual')}
        total=sum(row['enabled']['walk_ns'] for row in rows)
        need(sum(durations.values())==total and total>0,'phase complete nonoverlapping total')
        return {'total_ns':total,'phase_ns':durations,'shares':{n:v/total for n,v in durations.items()},
                'median_per_call_ns':{n:med(row['enabled']['phase_ns'][n] for row in rows) for n in durations},
                'median_final_export_ns':med(row['enabled']['export_ns'] for row in rows)}
    for i in range(3):
        rows=[r for r in measures if r['seed_index']==i]
        need(len(rows)==TRIPLETS,'phase fixed seed triplet census')
        ratios={name:[] for name in pooled}
        for r in rows:
            d,o,e=(r[name]['walk_ns'] for name in MODES)
            ratios['disabled_over_direct'].append(o/d)
            ratios['enabled_over_disabled'].append(e/o)
            ratios['enabled_over_direct'].append(e/d)
        for n,v in ratios.items():pooled[n].extend(v)
        seeds.append({'seed_index':i,'triplets':len(rows),'median_ratios':{n:med(v) for n,v in ratios.items()},
                      'observed_phases':phases(rows)})
    medians={n:med(v) for n,v in pooled.items()}
    # Both controls must pass. Also bound total enabled/direct distortion.
    thresholds={'disabled_over_direct':1.05,'enabled_over_disabled':1.05,'enabled_over_direct':1.10}
    seed_thresholds={'disabled_over_direct':1.10,'enabled_over_disabled':1.10,'enabled_over_direct':1.15}
    gate=all(medians[n]<=thresholds[n] and max(x['median_ratios'][n] for x in seeds)<=seed_thresholds[n] for n in pooled)
    return {'diagnostic_overhead_gate':gate,'pairwise_pooled_medians':medians,
        'predeclared_pooled_limits':thresholds,'predeclared_per_seed_limits':seed_thresholds,
        'seeds':seeds,'observed_pooled_phases':phases(measures),
        'measured_native_calls':3*3*TRIPLETS,'warmup_native_calls':3*3*WARMUPS,
        'scope':'Inclusive nonoverlapping wall-clock intervals on the exact leased proof9 T5 fixture; not exclusive CPU or general NLHE shares.'}


def baseline():
    leased,pin=retained(historical,'role-proof9-leased-catalog-five-worlds','package_role_proof9_leased_catalog1.py.txt')
    data=parents()
    (scheduled,_),(old,_),(saved,_)=data
    results=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';prefix=f'attempt2/{i}/normal'
        raw=leased['normal/'+label+'/stdout.bin'];ref=saved[prefix+'/result.json'];policy=saved[prefix+'/policy-5.json']
        need(raw==leased['optimized/'+label+'/stdout.bin'] and sha(ref)==reference.REPORTS[i] and
             ref==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'],
             'phase exact pinned independent accepted policy and prior native bytes')
        verified,canonical=verify(raw,seed,scheduled['normal/'+label+'/stdout.bin'],old['normal/'+label+'/stdout.bin'],
                                  json.loads(ref),policy)
        need(verified['quality_gate'] is False and canonical==leased['normal/'+label+'/canonical-state.bin'],
             'phase fresh independent verification of exact baseline')
        results.append(raw)
    return results,(pin,tuple(x[1] for x in data))


def run(direct_exe,diagnostic_exe,output):
    direct_exe,diagnostic_exe,output=map(lambda x:Path(x).resolve(),(direct_exe,diagnostic_exe,output))
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),'phase fresh sibling evidence')
    diagnostic.register()
    names=closure(('scripts/run_role_proof9_phase_study.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*diagnostic.SOURCES,*diagnostic.DEPENDENCIES,*direct.SOURCES,*direct.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'phase exact committed source')
    tree={x.split('\t',1)[1]:x.split('\t',1)[0].split()[2] for x in git('ls-tree','-r',head).decode().splitlines()}
    builds={'direct':authenticate(direct_exe,ROOT,direct.TARGET),'diagnostic':authenticate(diagnostic_exe,ROOT,diagnostic.TARGET)}
    need(builds['direct'][1]['compiler']==builds['diagnostic'][1]['compiler'],'phase matched compiler')
    output.mkdir()
    for name,body in names.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_version':sys.version,
        'python_optimized':sys.flags.optimize,'raw_sha256':{n:sha(b) for n,b in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    for label,built in builds.items():(output/(label+'-build.json')).write_bytes(built[0])
    wires,pins=baseline()
    for i,seed in enumerate(SEEDS):(output/f'seed{i}-request.bin').write_bytes(request(seed))

    def invoke(label,which,flag,query,expected,diagnostic_text=None):
        exe=direct_exe if which=='direct' else diagnostic_exe
        built=builds[which]
        argv=[str(exe),flag,str(query)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(query.read_bytes())}))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=OUT,stderr_limit=4096,timeout=120)
        raw=(output/label/'stdout.bin').read_bytes();err=(output/label/'stderr.bin').read_bytes()
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,expected,[]) and (bool(raw),bool(err))==(expected==0,True) and
             (diagnostic_text is None or diagnostic_text.encode() in err),'phase actual bounded process and stream '+label)
        return raw,err

    refusals=[]
    bad=output/'wrong-profile-request.bin';bad.write_bytes(request(SEEDS[0],profile=0))
    for label,which,query,reason in (
        ('direct-refuses-phases','direct',output/'seed0-request.bin','one explicit five-world role request required'),
        ('diagnostic-refuses-wrong-profile','diagnostic',bad,'five-world role lifetime, profile or absolute start')):
        invoke(label,which,'--profile-phases',query,2,reason)
        refusals.append({'label':label,'exit':2,'diagnostic':reason})
    records=[]
    for i,seed in enumerate(SEEDS):
        for j in range(TRIPLETS+WARMUPS):
            modes=order(i,j)
            row={'seed_index':i,'triplet':j,'warmup':j<WARMUPS,'order':list(modes)}
            for mode in modes:
                label=f'seed{i}-triplet{j:02d}-{mode}'
                which='direct' if mode=='direct' else 'diagnostic'
                flag='--profile-phases' if mode=='enabled' else '--timed'
                raw,err=invoke(label,which,flag,output/f'seed{i}-request.bin',0)
                need(raw==wires[i],'phase every observed raw trajectory unchanged '+label)
                row[mode]={**parse_timing(err,mode),'wire_sha256':sha(raw),'timing_sha256':sha(err)}
            records.append(row)
            print(encode(row).decode(),end='',flush=True)
    need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         authenticate(direct_exe,ROOT,direct.TARGET)==builds['direct'] and
         authenticate(diagnostic_exe,ROOT,diagnostic.TARGET)==builds['diagnostic'] and baseline()[1]==pins,
         'phase exact final unchanged source, binary, and parent evidence')
    result={'status':'native-proof9-role-phase-study-complete','source_head':head,'source_files':len(names),
        'refusals':refusals,'records':records,'summary':summarize(records),'native_calls':3*len(records)+len(refusals),
        'quality_gate':False,'native_T32_admitted':False}
    (output/'result.json').write_bytes(encode(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('direct_executable','diagnostic_executable','output'):p.add_argument(name,type=Path)
    a=p.parse_args()
    run(a.direct_executable,a.diagnostic_executable,a.output)
