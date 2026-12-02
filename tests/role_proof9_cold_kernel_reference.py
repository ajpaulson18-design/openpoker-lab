"""Independent six-limb signed wire and native cold-phase timing oracles."""
import random
import re
import statistics
import struct

from tests.virtual_role_walk_reference import need

Q=1<<52
D=1<<365
RECORD=296
PAIRS=12
WARMUPS=1
PROFILE_PAIRS=6
PHASES=('read_io','validate','write_io','flush','policy','decode','encode')
MODES=('baseline','limb')
TIMING=re.compile(rb'ROLE_COLD_WALK_NS ([1-9][0-9]*) ROLE_COLD_EXPORT_NS ([1-9][0-9]*)')
PHASE=re.compile(rb'ROLE_COLD_PHASES(?: [0-9]+){14}')

def words(*n):
    return struct.pack('<'+'Q'*len(n),*n)

def uniform(k):
    return tuple(Q//k+(i<Q%k) for i in range(k))

def raw_record(shape,regrets,averages,policy,padding=None):
    rows=bytearray(words(*shape))
    for r,a,p in zip(regrets,averages,policy):
        rows+=r.to_bytes(48,'little',signed=True)+words(a,p)
    need(len(rows)<=RECORD,'cold limb controls record cap')
    rows+=bytes(RECORD-len(rows))
    if padding is not None:rows[padding]^=1
    return bytes(rows)

def valid(raw,shape,age):
    actor,holding,ordinal,source,k=shape
    if not (actor<2 and holding<2 and ordinal>>33<1105 and source<388 and
            2<=k<=4 and 1<=age<=32 and struct.unpack_from('<5Q',raw)==shape):
        return False
    rs=[];av=[];pol=[]
    for i in range(k):
        at=40+64*i
        rs.append(int.from_bytes(raw[at:at+48],'little',signed=True))
        a,p=struct.unpack_from('<2Q',raw,at+48);av.append(a);pol.append(p)
    return (all(abs(r)<=16*age*D for r in rs) and sum(av)<=age*Q and sum(pol)==Q and
            bool(any(rs) or any(av)) and not any(raw[40+64*k:]))

def controls():
    cases=[]
    def add(age,first=0,k=4,shape=None,wire_shape=None,avg=None,policy=None,regrets=None,padding=None):
        shape=shape or (0,1,1104<<33|17,387,k)
        wire_shape=wire_shape or shape
        rs=regrets if regrets is not None else (first,)+(0,)*(k-1)
        aa=avg if avg is not None else (1,)+(0,)*(k-1)
        pp=policy if policy is not None else uniform(k)
        raw=raw_record(wire_shape,rs,aa,pp,padding)
        cases.append((age,shape,raw))
    # Bound edge and all signed carry chains, not just values observed in T5.
    for age in (1,5,32):
        bound=16*age*D
        for sign in (-1,1):
            for offset in (-1,0,1):
                for k in (2,3,4):add(age,sign*(bound+offset),k)
    for width in (1,2,63,64,65,127,128,129,191,192,193,255,256,257,319,320,321,369,370,371,372,373,374,375,376,382):
        for sign in (-1,1):
            for offset in (-1,0,1):add(32,sign*((1<<width)+offset))
    add(32,-(1<<383));add(32,(1<<383)-1)
    add(32,0,avg=(0,0,0,0))
    add(0,1);add(33,1)
    for bad in ((2,1,1,1,4),(0,2,1,1,4),(0,1,1105<<33,1,4),(0,1,1,388,4),(0,1,1,1,1),(0,1,1,1,5)):
        add(5,1,shape=bad)
    add(5,1,wire_shape=(1,1,1,1,4))
    add(5,1,avg=(5*Q,1,0,0))
    add(5,1,avg=((1<<64)-1,0,0,0))
    add(5,1,policy=(Q+1,0,0,0))
    add(5,1,policy=(Q-1,0,0,0))
    add(5,1,k=2,padding=40+2*64+17)
    add(5,1,k=3,padding=RECORD-1)
    add(32,0,avg=(32*Q,0,0,0))
    rng=random.Random(0x4F504C435246)
    for i in range(192):
        age=rng.randrange(1,33);k=rng.randrange(2,5)
        bound=16*age*D
        if i%4==0:
            rs=tuple(rng.randrange(-(1<<383),(1<<383)) for _ in range(k))
        else:
            rs=tuple(rng.randrange(-bound,bound+1) for _ in range(k))
        total=rng.randrange(age*Q+1)
        div=sorted((0,total,*[rng.randrange(total+1) for _ in range(k-1)]))
        a=tuple(y-x for x,y in zip(div,div[1:]))
        ppdiv=sorted((0,Q,*[rng.randrange(Q+1) for _ in range(k-1)]))
        p=tuple(y-x for x,y in zip(ppdiv,ppdiv[1:]))
        if i%7==0:p=(p[0]+1,*p[1:])
        add(age,k=k,regrets=rs,avg=a,policy=p)
    need(0<len(cases)<=1024,'cold limb complete deterministic control census')
    query=bytearray(b'OPLRLC01'+words(len(cases)));lines=[]
    accepted=encoded=rejected=0
    for i,(age,shape,raw) in enumerate(cases):
        query+=words(age,*shape)+raw
        passed=int(valid(raw,shape,age));accepted+=passed
        lines.append(f'{i} {passed}'.encode())
        for a in range(4):
            at=40+64*a
            integer=int.from_bytes(raw[at:at+48],'little',signed=True)
            enc=int(abs(integer).bit_length()<=375)
            encoded+=enc;rejected+=1-enc
            lines.append(f'{integer} {enc} {enc}'.encode())
    return bytes(query),lines,{'records':len(cases),'accepted':accepted,'refused':len(cases)-accepted,
                              'signed_values':4*len(cases),'encoded':encoded,'width_refused':rejected}

def timing(raw,profile,receipt):
    lines=raw.splitlines()
    need(len(lines)==(2 if profile else 1),'cold kernel exact timing line count')
    m=TIMING.fullmatch(lines[0]);need(m is not None,'cold kernel timing format')
    walk,export=map(int,m.groups())
    result={'walk_ns':walk,'export_ns':export}
    if profile:
        need(PHASE.fullmatch(lines[1]) is not None,'cold kernel timing phase format')
        fields=list(map(int,lines[1].split()[1:]))
        calls=fields[::2];times=fields[1::2]
        hits,writes,lookups,commits=(receipt[n] for n in ('hits','writes','lookups','commits'))
        want=[hits,hits+writes,writes,commits,lookups,hits,writes]
        need(calls==want and all(n>=0 and (c!=0 or n==0) for c,n in zip(calls,times)) and
             0<sum(times)<=walk,'cold kernel exact disjoint measured phase calls and inclusive interval')
        result['phases']={n:{'calls':c,'ns':v} for n,c,v in zip(PHASES,calls,times)}
    return result

def sequence():
    for i in range(3):
        for pair in range(WARMUPS+PAIRS):
            order=MODES if (i+pair)%2==0 else MODES[::-1]
            row={'seed_index':i,'pair':pair,'warmup':pair<WARMUPS,'profile':pair<WARMUPS+PROFILE_PAIRS}
            # Alternate not only the native kernel order but also whether
            # the optional observer or plain clock runs first in each block.
            blocks=(False,True) if (i+pair)%2==0 else (True,False)
            row['order']=[(m,p) for p in blocks if not p or row['profile'] for m in (order if not p else order[::-1])]
            yield row

def summarize(records):
    med=statistics.median
    pooled=[];seeds=[];overhead={m:[] for m in MODES}
    for i in range(3):
        rs=[x for x in records if x['seed_index']==i and not x['warmup']]
        need(len(rs)==PAIRS and sum(x['profile'] for x in rs)==PROFILE_PAIRS,'cold timing fixed paired census')
        ratios=[x['limb']['walk_ns']/x['baseline']['walk_ns'] for x in rs];pooled+=ratios
        profile=[x for x in rs if x['profile']]
        row={'seed_index':i,'pairs':len(rs),'median_ratio':med(ratios),'faster_pairs':sum(r<1 for r in ratios),
             'walk_medians_ns':{m:med(x[m]['walk_ns'] for x in rs) for m in MODES},
             'export_medians_ns':{m:med(x[m]['export_ns'] for x in rs) for m in MODES},
             'observer_ratios':{},'phase_median_ns':{},'phase_share_median':{}}
        for m in MODES:
            rr=[x[m+'_profile']['walk_ns']/x[m]['walk_ns'] for x in profile]
            overhead[m]+=rr;row['observer_ratios'][m]=med(rr)
            row['phase_median_ns'][m]={n:med(x[m+'_profile']['phases'][n]['ns'] for x in profile) for n in PHASES}
            row['phase_share_median'][m]={n:med(x[m+'_profile']['phases'][n]['ns']/x[m+'_profile']['walk_ns'] for x in profile)
                                          for n in PHASES}
        row['profile_codec_ratio']=med(sum(x['limb_profile']['phases'][n]['ns'] for n in ('decode','encode','validate'))/
            max(1,sum(x['baseline_profile']['phases'][n]['ns'] for n in ('decode','encode','validate'))) for x in profile)
        seeds.append(row)
    speed=med(pooled)<=0.95 and sum(x['median_ratio']<=0.95 for x in seeds)>=2 and max(x['median_ratio'] for x in seeds)<=1.05
    observer={m:med(overhead[m])<=1.05 and max(x['observer_ratios'][m] for x in seeds)<=1.10 for m in MODES}
    return {'speed_gate':speed,'paired_median_ratio':med(pooled),'faster_pairs':sum(x<1 for x in pooled),
            'observer_gate':observer,'observer_pooled_median_ratio':{m:med(overhead[m]) for m in MODES},
            'seeds':seeds,'phase_attribution_qualified':all(observer.values()),
            'gates':{'speed_pooled_max':0.95,'speed_min_seeds':2,'speed_each_seed_max':1.05,
                     'observer_pooled_max':1.05,'observer_each_seed_max':1.10},
            'pairs':len(pooled),'measured_native_calls':2*3*PAIRS+2*3*PROFILE_PAIRS,
            'warmup_native_calls':4*3*WARMUPS,
            'measured_interval':'steady_clock inclusive write_seeded_worlds; separate final export; phase clocks only inside walk'}
