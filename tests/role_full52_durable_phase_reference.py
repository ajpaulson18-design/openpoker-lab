"""Independent fixed paired observation of exact durable native training phases."""
from hashlib import sha256
import math
import statistics

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_full52_durable_training_native as parent
from tests.virtual_role_walk_reference import need

PHASES=('request','cold_open','setup','walk','terminal_export_receipt','cold_close','candidate','remaining_publication')
BLOCKS=4
MEDIAN_RATIO_MAX=1.05
TAIL_RATIO_MAX=1.10
TAIL_COUNT_MAX=3


def digest(raw):
    return sha256(raw).hexdigest()


def pinned():
    _,packet,_=archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_durable_training_native1.py.txt')
    files=packet['observations']
    report=files['normal/result.json']
    need(report==files['optimized/result.json'] and digest(report)==parent.REPORT,
         'timing exact previously independently verified native matrix')
    cases={}
    for seed in range(3):
        state={}
        for stage in ('fresh','resume'):
            label=f'seed{seed}-{stage}'
            p='normal/'+label
            prefix=p+'-after/'
            after={name[len(prefix):]:value for name,value in files.items() if name.startswith(prefix)}
            expected_names={'rows.bin','manifest32.bin','wire32.bin'}
            if stage=='resume':
                expected_names|={'manifest48.bin','wire48.bin'}
            need(set(after)==expected_names and not files[p+'/stderr.bin'],
                 'timing exact archived stage artifacts')
            for key in state:
                need(after[key]==state[key] if key!='rows.bin' else after[key].startswith(state[key]),
                     'timing authenticated predecessor preserved')
            cases[seed,stage]={'request':files[p+'-request.bin'],'stdout':files[p+'/stdout.bin'],
                               'before':state,'after':after}
            state=after
    return cases,digest(report)


def timing(stderr):
    lines=stderr.splitlines()
    need(len(lines)==1,'timing exactly one native diagnostic line')
    fields=lines[0].split()
    need(len(fields)==10 and fields[0]==b'DURABLE_TIMING_V1' and
         all(v.isdigit() and v==str(int(v)).encode() for v in fields[1:]),
         'timing exact phase diagnostic schema')
    values=tuple(map(int,fields[1:]))
    phases,total=values[:-1],values[-1]
    need(0<total<=120_000_000_000 and sum(phases)==total and all(0<=v<=total for v in phases),
         'timing complete disjoint native phase partition')
    return {'phase_ns':dict(zip(PHASES,phases)),'total_ns':total}


def sequence():
    for block in range(BLOCKS):
        for seed in ((block+offset)%3 for offset in range(3)):
            modes=('baseline','timed') if (block+seed)%2==0 else ('timed','baseline')
            for mode in modes:
                for stage in ('fresh','resume'):
                    yield block,seed,mode,stage


def matrix(observe):
    cases,parent_report=pinned()
    results=[]
    for block,seed,mode,stage in sequence():
        label=f'b{block}-s{seed}-{mode}-{stage}'
        scratch=f'b{block}-s{seed}-{mode}-storage'
        expected=cases[seed,stage]
        raw,stderr,after,receipt=observe(label,scratch,expected['request'],expected['before'],mode)
        need(raw==expected['stdout'] and after==expected['after'],
             'timing native exact complete prior raw trajectory and storage '+label)
        need(receipt['status']=='exited' and receipt['actual_exit_observed'] is True and
             receipt['returncode']==0 and receipt['failures']==[],
             'timing observed successful child '+label)
        duration=receipt['duration_seconds']
        need(type(duration) in (int,float) and math.isfinite(duration) and 0<duration<=120,
             'timing bounded actual parent elapsed time')
        observed=timing(stderr) if mode=='timed' else None
        need(mode=='timed' or not stderr,'timing baseline emits no diagnostic')
        results.append({'label':label,'block':block,'seed':seed,'mode':mode,'stage':stage,
                        'duration_seconds':duration,'timing':observed,
                        'native_stdout_sha256':digest(raw),
                        'artifacts':{name:{'bytes':len(value),'sha256':digest(value)}
                                     for name,value in sorted(after.items())}})
    need(len(results)==48,'timing complete predeclared 48 actual calls')
    pairs=[]
    for block in range(BLOCKS):
        for seed in range(3):
            row=[x for x in results if x['block']==block and x['seed']==seed]
            baseline=sum(x['duration_seconds'] for x in row if x['mode']=='baseline')
            timed=sum(x['duration_seconds'] for x in row if x['mode']=='timed')
            pairs.append({'block':block,'seed':seed,'baseline_seconds':baseline,
                          'timed_seconds':timed,'elapsed_ratio':timed/baseline})
    ratios=[x['elapsed_ratio'] for x in pairs]
    median=statistics.median(ratios)
    tail=sum(x>TAIL_RATIO_MAX for x in ratios)
    summary={}
    for stage in ('fresh','resume'):
        rows=[x['timing'] for x in results if x['mode']=='timed' and x['stage']==stage]
        need(len(rows)==12,'timing complete phase sample inventory')
        summary[stage]={phase:{'median_ns':statistics.median(values),'min_ns':min(values),'max_ns':max(values)}
                        for phase,values in ((p,[r['phase_ns'][p] for r in rows]) for p in PHASES)}
        summary[stage]['total']={field:op([r['total_ns'] for r in rows])
                                 for field,op in (('median_ns',statistics.median),('min_ns',min),('max_ns',max))}
    return {'status':'observed-native-durable-training-phases','parent_report_sha256':parent_report,
            'all_prior_artifacts_exact':True,'native_calls':len(results),'blocks':BLOCKS,
            'observations':results,'pairs':pairs,'paired_median_ratio':median,'tail_ratio_count':tail,
            'predeclared_gate':{'median_ratio_max':MEDIAN_RATIO_MAX,'tail_ratio_max':TAIL_RATIO_MAX,
                                'tail_count_max':TAIL_COUNT_MAX},
            'overhead_gate_pass':median<=MEDIAN_RATIO_MAX and tail<=TAIL_COUNT_MAX,
            'phase_summary':summary,'quality_evaluated':False,'optimization_claim':False}
