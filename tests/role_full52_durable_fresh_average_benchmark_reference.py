"""Matched exact sequential/fresh_average successor observation."""
import math
import statistics

from tests.role_full52_durable_fresh_average_reference import pinned,verify
from tests.virtual_role_walk_reference import need

BLOCKS=4
NATIVE_RATIO_MAX=0.95
WALK_RATIO_MAX=0.95
WALK_MIN_FASTER=9
WALL_RATIO_MAX=0.95
MIN_FASTER=9


def sequence():
    for block in range(BLOCKS):
        for seed in ((block+offset)%3 for offset in range(3)):
            for timed in ((False,True) if (block+seed)%2==0 else (True,False)):
                modes=('sequential','fresh_average') if (block+seed+int(timed))%2==0 else ('fresh_average','sequential')
                for mode in modes:
                    yield block,seed,timed,mode


def matrix(observe):
    cases,parent=pinned()
    observations=[]
    for block,seed,timed,mode in sequence():
        label=f'b{block}-s{seed}-{mode}'+('-timed' if timed else '-untimed')
        case=cases[seed]
        raw,stderr,after,receipt=observe(label,case[mode+'_request'],case['before'],mode,timed)
        need(receipt['status']=='exited' and receipt['actual_exit_observed'] is True and
             receipt['returncode']==0 and receipt['failures']==[],
             'matched fresh_average actual successful native exit')
        exact=verify(case,raw,stderr,case['before'],after,receipt['returncode'],mode=mode,timed=timed)
        seconds=receipt['duration_seconds']
        need(type(seconds) in (float,int) and math.isfinite(seconds) and 0<seconds<=120,
             'matched fresh_average bounded parent elapsed time')
        observations.append({'label':label,'block':block,'seed':seed,'duration_seconds':seconds,**exact})
    need(len(observations)==48,'matched fresh_average complete 48-call fixed sequence')
    pairs=[]
    for block in range(BLOCKS):
        for seed in range(3):
            for timed in (False,True):
                pair={v['mode']:v for v in observations if v['block']==block and v['seed']==seed and v['timed']==timed}
                need(set(pair)=={'sequential','fresh_average'},'matched exact paired inventory')
                sequential,fresh_average=pair['sequential'],pair['fresh_average']
                row={'block':block,'seed':seed,'timed':timed,
                     'parent_ratio':fresh_average['duration_seconds']/sequential['duration_seconds']}
                if timed:
                    row['native_ratio']=fresh_average['timing']['total_ns']/sequential['timing']['total_ns']
                    row['walk_ratio']=fresh_average['timing']['phase_ns']['walk']/sequential['timing']['phase_ns']['walk']
                pairs.append(row)
    wall=[p['parent_ratio'] for p in pairs if not p['timed']]
    native=[p['native_ratio'] for p in pairs if p['timed']]
    walk=[p['walk_ratio'] for p in pairs if p['timed']]
    def gate(values,threshold,minimum=MIN_FASTER):
        median=statistics.median(values)
        faster=sum(value<1 for value in values)
        return {'ratios':values,'median_ratio':median,'faster_pairs':faster,
                'median_max':threshold,'minimum_faster_pairs':minimum,
                'pass':median<=threshold and faster>=minimum}
    summaries={}
    for mode in ('sequential','fresh_average'):
        rows=[v['timing'] for v in observations if v['mode']==mode and v['timed']]
        phases=rows[0]['phase_ns']
        summaries[mode]={p:statistics.median(v['phase_ns'][p] for v in rows) for p in phases}
        summaries[mode]['total']=statistics.median(v['total_ns'] for v in rows)
    return {'status':'matched-native-fresh_average-continuation-observation',
            'parent_report_sha256':parent,'native_calls':48,'all_exact_numerical_state':True,
            'observations':observations,'pairs':pairs,'native_gate':gate(native,NATIVE_RATIO_MAX),
            'walk_gate':gate(walk,WALK_RATIO_MAX,WALK_MIN_FASTER),
            'untimed_parent_gate':gate(wall,WALL_RATIO_MAX),'phase_median_ns':summaries,
            'independent_receipt_reductions':[cases[i]['fresh_average_proof'] for i in range(3)],
            'quality_evaluated':False}
