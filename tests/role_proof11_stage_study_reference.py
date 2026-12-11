"""Independent correctness and performance contract for the cold Stage lease-mark experiment."""
from hashlib import sha256
from statistics import median

from tests.role_proof11_budget32_profile_reference import parse
from tests.role_proof9_cold_training_reference import encoded
from tests.role_proof11_sampled_reference import Q,D
from tests.virtual_role_walk_reference import need

MODES=('baseline','marked')
PAIRS=12
WARMUPS=1
CONTROL_LABELS=('duplicate-zero','duplicate-retained','incomplete','fresh-generation')
STDERR_CAP=8192
def order(seed,rep):
    return MODES if (seed+rep)%2==0 else MODES[::-1]

def stage_control(label,raw,err,physical,fixture):
    expected={'duplicate-zero':(1,0,0),'duplicate-retained':(1,0,1),
              'incomplete':(1,0,0),'fresh-generation':(2,2,0)}[label]
    line='STAGE_CONTROL_PASS '+label+' '+' '.join(map(str,expected))
    need(raw.splitlines()==[line.encode()] and not err and set(physical)=={'rows.bin'},
         'Stage direct numeric owner control '+label)
    image=b''
    if label=='duplicate-retained':
        _,source,k=fixture.compact_key(0,0,0)
        need(k==4,'Stage independent root geometry')
        image=encoded(((0,0,0,source,k),(D,-D,0,0),(0,0,0,0),(Q,0,0,0)),1)
    need(physical['rows.bin']==image,'Stage independent controlled private backing bytes '+label)
    return {'label':label,'reported':list(expected),'physical_bytes':len(image),'physical_sha256':sha256(image).hexdigest()}

def summary(records,stage_counts):
    need(len(records)==3*(PAIRS+WARMUPS),'Stage complete predetermined paired sequence')
    seeds=[];pooled=[]
    for i in range(3):
        rows=[r for r in records if r['seed_index']==i and not r['warmup']]
        need(len(rows)==PAIRS and all(r['order']==list(order(i,r['rep'])) for r in rows) and
             sum(r['order']==list(MODES) for r in rows)==PAIRS//2,'Stage paired balanced crossover')
        ratios=[r['marked']['walk_ns']/r['baseline']['walk_ns'] for r in rows];pooled+=ratios
        seeds.append({'seed_index':i,'pairs':len(rows),'median_ratio':median(ratios),'faster_pairs':sum(x<1 for x in ratios),
                      'walk_medians_ns':{m:median(r[m]['walk_ns'] for r in rows) for m in MODES},
                      'export_medians_ns':{m:median(r[m]['export_ns'] for r in rows) for m in MODES},
                      'successful_stage_census':stage_counts[i],
                      'eliminated_second_directory_insertions_per_trajectory':stage_counts[i]})
    ratio=median(pooled)
    gate=ratio<=.95 and sum(r['median_ratio']<=.95 for r in seeds)>=2 and max(r['median_ratio'] for r in seeds)<=1.05
    return {'seeds':seeds,'paired_median_ratio':ratio,'faster_pairs':sum(x<1 for x in pooled),
            'speed_gate':gate,'promotion':'eligible-for-review' if gate else 'keep-opt-in',
            'thresholds':{'pooled':.95,'min_seeds_at_pooled_threshold':2,'each_seed':1.05},
            'measured_native_calls':3*PAIRS*2,'warmup_native_calls':3*WARMUPS*2,
            'scope':'unobserved inclusive native walk; final export timed separately; unchanged numerical and resource model'}

def timing(raw,cold):
    return parse(raw,'direct',cold)
