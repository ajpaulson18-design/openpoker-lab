"""Independent bounded sixteen-epoch walk attribution for the I17 successor."""
import itertools
import math
import statistics

from tests.role_full52_durable_sequential_reference import pinned,verify
from tests.role_full52_durable_phase_reference import timing
from tests.virtual_role_walk_reference import need

EPOCHS=16
MODES=('direct','disabled','active')
PERMUTATIONS=tuple(itertools.permutations(MODES))
PHASES=('world_prepare','walk_setup','traversal','seal','stage',
        'raw_serialization','pre_commit','commit','world_cleanup')
GATES={'disabled_over_direct':(1.05,1.10),
       'active_over_disabled':(1.05,1.10),
       'active_over_direct':(1.10,1.15)}


def unsigned(raw):
    need(0<len(raw)<=12 and raw.isdigit() and (len(raw)==1 or raw[:1]!=b'0'),
         'walk observer bounded canonical unsigned field')
    return int(raw)


def parse(stderr,mode):
    need(mode in MODES and isinstance(stderr,bytes) and 0<len(stderr)<=8192,
         'walk observer exact bounded diagnostic mode')
    lines=stderr.splitlines()
    outer=timing(lines[0]+b'\n')
    walk=outer['phase_ns']['walk']
    need(walk>0,'walk observer positive inclusive walk')
    if mode!='active':
        need(len(lines)==1,'walk observer disabled emits only outer timing')
        return {'outer':outer,'walk_ns':walk,'profile':None}
    need(len(lines)==EPOCHS+2,'walk observer complete T16 line census')
    scope=lines[1].split()
    need(len(scope)==7 and scope[0]==b'ROLE_PHASE_SCOPE','walk observer exact scope header')
    epoch,count,work,entries,payload,whole=map(unsigned,scope[1:])
    need((epoch,count,work,entries,payload)==(EPOCHS,160,32768,256,16384)
         and 0<whole<=walk,'walk observer exact diagnostic reservation and inclusive bound')
    marks=[]
    phases=dict.fromkeys(PHASES,0)
    previous=0
    for i,line in enumerate(lines[2:],1):
        fields=line.split()
        need(len(fields)==12 and fields[0]==b'ROLE_PHASE_EPOCH' and unsigned(fields[1])==i,
             'walk observer exact local epoch inventory')
        times=tuple(map(unsigned,fields[2:]))
        need(previous<=times[0] and times[-1]<=whole and tuple(sorted(times))==times,
             'walk observer monotone disjoint epoch intervals')
        previous=times[-1]
        for n,(a,b) in enumerate(zip(times,times[1:])):
            phases[PHASES[n]]+=b-a
        marks.append(times)
    phases['inter_epoch_residual']=whole-sum(phases.values())
    phases['outer_scope_residual']=walk-whole
    need(min(phases.values())>=0 and sum(phases.values())==walk,'walk observer complete disjoint time reconciliation')
    return {'outer':outer,'walk_ns':walk,'profile':{'inner_ns':whole,'phase_ns':phases,
                                                   'local_epoch_marks_ns':marks}}


def parser_controls():
    # Synthetic positive outer total 1,800 ns, 1,600 ns walk; recorder
    # covers 1,500 ns with sixteen disjoint 90-ns intervals.
    head=b'DURABLE_TIMING_V1 20 20 20 1600 20 20 20 80 1800'
    scope=b'ROLE_PHASE_SCOPE 16 160 32768 256 16384 1500'
    records=[b'ROLE_PHASE_EPOCH '+str(i+1).encode()+b' '+b' '.join(str(i*90+j*10).encode() for j in range(10))
             for i in range(EPOCHS)]
    def frame(rows):return b'\n'.join(rows)+b'\n'
    positive=parse(frame([head,scope,*records]),'active')
    need(positive['profile']['phase_ns']['traversal']==160,'walk observer independent synthetic phase total')
    tests=(
        ('missing-mark-line','active',[head,scope,*records[:-1]]),
        ('wrong-census','active',[head,scope.replace(b'160 32768',b'159 32768'),*records]),
        ('nonmonotone','active',[head,scope,records[0].replace(b'0 10 20',b'0 20 10'),*records[1:]]),
        ('inner-above-outer','active',[head,scope.replace(b'1500',b'1601'),*records]),
        ('wrong-epoch','active',[head,scope,records[0].replace(b'EPOCH 1',b'EPOCH 2'),*records[1:]]),
        ('disabled-extra-line','disabled',[head,scope]),
        ('noncanonical-number','active',[head,scope.replace(b'32768',b'032768'),*records]),
    )
    refusals=[]
    for name,mode,rows in tests:
        try:
            parse(frame(rows),mode)
        except ValueError:
            refusals.append(name)
        else:
            raise ValueError('walk observer parser mutation accepted '+name)
    return refusals


def sequence():
    for block in range(-1,6):
        for offset in range(3):
            seed=(block+offset)%3
            order=PERMUTATIONS[(block+seed)%6]
            for mode in order:
                yield block,seed,mode


def matrix(observe):
    cases,pin=pinned()
    observations=[]
    for block,seed,mode in sequence():
        label=('warmup' if block==-1 else f'b{block}')+f'-s{seed}-{mode}'
        case=cases[seed]
        flag='--profile-phases' if mode=='active' else None
        raw,stderr,after,receipt=observe(label,case['sequential_request'],case['before'],mode,flag,0)
        need(receipt['status']=='exited' and receipt['actual_exit_observed'] is True and
             receipt['returncode']==0 and receipt['failures']==[],
             'walk observer actual successful exit')
        measured=parse(stderr,mode)
        exact=verify(case,raw,stderr.splitlines()[0]+b'\n',case['before'],after,0,timed=True)
        elapsed=receipt['duration_seconds']
        need(type(elapsed) in (int,float) and math.isfinite(elapsed) and 0<elapsed<=120,
             'walk observer bounded actual parent elapsed')
        observations.append({'label':label,'block':block,'seed':seed,'mode':mode,'duration_seconds':elapsed,
                             'actual':exact,'timing':measured})
    need(len(observations)==63,'walk observer full frozen actual call inventory')
    pooled={name:[] for name in GATES}
    seeds=[]
    for seed in range(3):
        paired=[]
        for block in range(6):
            rows=[x for x in observations if x['seed']==seed and x['block']==block]
            need(tuple(x['mode'] for x in rows)==PERMUTATIONS[(block+seed)%6],
                 'walk observer exact counterbalanced sequence')
            paired.append({x['mode']:x for x in rows})
        ratios={}
        for name in GATES:
            left,right=name.split('_over_')
            values=[p[left]['timing']['walk_ns']/p[right]['timing']['walk_ns'] for p in paired]
            pooled[name].extend(values)
            ratios[name]={'ratios':values,'median_ratio':statistics.median(values)}
        phases={n:sum(p['active']['timing']['profile']['phase_ns'][n] for p in paired)
                for n in (*PHASES,'inter_epoch_residual','outer_scope_residual')}
        whole=sum(p['active']['timing']['walk_ns'] for p in paired)
        need(sum(phases.values())==whole,'walk observer pooled exact phase reconciliation')
        seeds.append({'seed':seed,'ratios':ratios,
                      'median_walk_ns':{mode:statistics.median(p[mode]['timing']['walk_ns'] for p in paired)
                                        for mode in MODES},
                      'active_phase_ns':phases,'active_phase_shares':{n:v/whole for n,v in phases.items()}})
    gates={}
    for n,(pooled_max,seed_max) in GATES.items():
        median=statistics.median(pooled[n])
        gates[n]={'ratios':pooled[n],'median_ratio':median,'pooled_cap':pooled_max,'per_seed_cap':seed_max,
                  'pass':median<=pooled_max and all(s['ratios'][n]['median_ratio']<=seed_max for s in seeds)}
    case=cases[0]
    refusals=[]
    for label,mode,flag,given,reason in (
        ('unknown-observer-mode','disabled','--unknown',case['sequential_request'],
         'durable walk observer explicit request, directory and optional flag'),
        ('pristine-profile-flag','direct','--profile-phases',case['sequential_request'],
         'durable trainer bounded request and generation directory required'),
        ('profile-old-wire','active','--profile-phases',case['intermediate_request'],'role input version magic'),
    ):
        raw,err,after,receipt=observe(label,given,case['before'],mode,flag,2)
        need(receipt['status']=='exited' and receipt['actual_exit_observed'] is True and
             receipt['returncode']==2 and receipt['failures']==[] and not raw and
             err.splitlines()==[reason.encode()] and after==case['before'],
             'walk observer actual refusal preserves predecessor '+label)
        refusals.append({'label':label,'exit':2,'reason':reason})
    return {'status':'observed-exact-full52-sequential-walk-phases','parent_report_sha256':pin,
            'native_calls':66,'measured_native_calls':54,'warmup_native_calls':9,'actual_refusals':refusals,
            'parser_refusals':parser_controls(),'all_exact_numeric_state':True,'observations':observations,
            'seeds':seeds,'gates':gates,'attribution_qualified':all(g['pass'] for g in gates.values()),
            'quality_evaluated':False}
