"""Independent exact I19 absent-prior average-only Stage specialization witness."""
from tests.role_full52_durable_sequential_reference import (
    pinned as prior,manifest_entries,controls as prior_controls,words,digest,inventory,OUTPUT_CAP,
)
from tests.role_checkpoint_continuous_reference import take_world
from tests.role_full52_durable_phase_reference import timing
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need,Q
from tests.opponent_role_epoch_reference import uniform

RECEIPT_BYTES=32
RECEIPT_WORK=256
CHECK_WORK=128
EXTRA_ENTRIES=8
EXTRA_PAYLOAD_BITS=512


def census(raw,live):
    r=Reader(raw,OUTPUT_CAP)
    r.magic(b'OPLRWO01')
    h=r.words(18)
    r.take(280)
    counts={'rows':0,'slots':0,'payload':0,'visited':h[15],'visited_slots':h[16],
            'prior_live_visits':0,'new_with_regret':0,'new_empty':0}
    seen=set()
    for _ in range(h[15]):
        desc=r.words(6)
        key=desc[:3]
        k=desc[4]
        need(key not in seen and 2<=k<=4,'fresh-average exact distinct raw key')
        seen.add(key)
        policy,regrets,averages=map(tuple,zip(*[(r.words(1)[0],r.integer(7),r.words(1)[0]) for _ in range(k)]))
        if key in live:
            counts['prior_live_visits']+=1
        else:
            need(policy==uniform(k),'fresh-average absent prior uses exact implicit Q52')
            if any(regrets):
                counts['new_with_regret']+=1
            elif any(averages):
                need(averages==policy and sum(averages)==Q,'fresh-average exact complete raw average partition')
                counts['rows']+=1
                counts['slots']+=k
                counts['payload']+=2048+64*k+sum(v.bit_length() for v in averages)
            else:
                counts['new_empty']+=1
        if any(regrets) or any(averages):
            live.add(key)
    r.take(64*h[17])
    r.magic(b'OPLREN01')
    need(r.words(3)[1:]==(h[15],h[16]),'fresh-average exact raw stage footer')
    r.end()
    need(counts['visited']==sum(counts[k] for k in ('rows','prior_live_visits','new_with_regret','new_empty')),
         'fresh-average complete eligibility partition')
    return counts


def expected(case):
    raw=case['sequential_stdout']
    original=case['sequential_proof']
    r=Reader(raw,original['header'][7])
    r.magic(b'OPLR9E17')
    header=list(r.words(20))
    need(header==original['header'],'fresh-average exact independently verified prior header')
    quota=header[18]
    extra_component=CHECK_WORK*quota
    header[4]+=extra_component+RECEIPT_WORK+32*RECEIPT_BYTES
    header[5]+=EXTRA_ENTRIES
    header[6]+=EXTRA_PAYLOAD_BITS
    header[7]+=RECEIPT_BYTES
    header[12]+=extra_component
    header[13]+=RECEIPT_WORK
    out=bytearray(b'OPLR9E19'+words(header)+r.take(32))
    r.magic(b'OPLRDP01')
    out.extend(b'OPLRDP01'+r.take(13*8+64))
    entries,_,_,visible,indexed=manifest_entries(case['before']['manifest32.bin'])
    live={row[:3] for row in entries if row[7]}
    need(len(live)==visible and len(entries)==indexed,'fresh-average exact initial retained key set')
    per_epoch=[]
    for epoch in range(33,49):
        world=take_world(r,epoch)
        per_epoch.append({'epoch':epoch,**census(world,live)})
        out.extend(world)
    totals={key:sum(row[key] for row in per_epoch) for key in per_epoch[0] if key!='epoch'}
    r.magic(b'OPLRDR01')
    store=list(r.words(36))
    need(store[11]==totals['visited'] and store[12]==totals['visited_slots'],'fresh-average exact actual visit census')
    store[9]+=CHECK_WORK*totals['visited']
    out.extend(b'OPLRDR01'+words(store))
    for magic,extent in ((b'OPLR32S1',12*8),(b'OPLRSR16',(4*16+2)*8),
                         (b'OPLCRB01',(18+4+11)*8),(b'OPLCRA01',4*8),
                         (b'OPLRDB01',14*8+64),(b'OPLRSS01',6*8)):
        r.magic(magic)
        out.extend(magic+r.take(extent))
    fast=(totals['rows'],totals['slots'],totals['payload'])
    out.extend(b'OPLRFA01'+words(fast))
    r.magic(b'OPLR9F17')
    parent,length=r.words(2)
    r.end()
    out.extend(b'OPLR9F19'+words((parent+RECEIPT_WORK,length+RECEIPT_BYTES)))
    wire=bytes(out)
    need(len(wire)==length+RECEIPT_BYTES<=header[7]<=OUTPUT_CAP and header[4]<=500000000 and
         header[5]<=2000000 and header[6]<=1<<30 and header[12]<=75000000 and header[13]<=115000000 and
         0<fast[0]<=totals['visited'] and fast[1]<=totals['visited_slots'] and fast[2]<=4096*fast[0],
         'fresh-average exact unchanged caps and bounded direct specialization')
    return wire,{'header':header,'owner_receipt':store,'fast_receipt':fast,'epoch_census':per_epoch,'totals':totals,
        'absent_average_entry_constructions_avoided':fast[0],'signed_zero_fields_avoided':fast[1],
        'additional_conservative_component_reservation':extra_component,
        'additional_actual_check_work':CHECK_WORK*totals['visited'],
        'retained_policy_sha256':original['retained_policy_sha256'],'physical_sha256':original['physical_sha256'],
        'manifest_digest':original['manifest_digest'],'output_bytes':len(wire),'raw_sha256':digest(wire)}


def pinned():
    cases,parent=prior()
    for case in cases.values():
        wire,proof=expected(case)
        case['fresh_average_request']=b'OPLR9I19'+case['sequential_request'][8:]
        case['fresh_average_stdout']=wire
        case['fresh_average_after']={**case['sequential_after'],'wire48.bin':wire}
        case['fresh_average_proof']=proof
    return cases,parent


def verify(case,raw,stderr,before,after,code,*,mode='fresh_average',timed=False):
    need(mode in ('sequential','fresh_average') and code==0 and before==case['before'] and
         raw==case[mode+'_stdout'] and after==case[mode+'_after'],
         'fresh-average exact complete native generation '+mode)
    observed=timing(stderr) if timed else None
    need(timed or not stderr,'fresh-average exactly silent untimed diagnostic')
    return {'mode':mode,'timed':timed,'exit':code,'timing':observed,'stdout_sha256':digest(raw),
            'before':inventory(before),'after':inventory(after)}


def controls(case):
    for label,request,before,reason in prior_controls(case):
        if label=='old-magic':
            yield label,case['sequential_request'],before,reason
        elif label=='existing-candidate':
            yield label,case['fresh_average_request'],case['fresh_average_after'],reason
        else:
            yield label,b'OPLR9I19'+request[8:],before,reason


def matrix(observe):
    cases,parent=pinned()
    successes=[]
    refusals=[]
    for index,case in cases.items():
        raw,err,after,code=observe(f'seed{index}-fresh_average',case['fresh_average_request'],case['before'],0)
        actual=verify(case,raw,err,case['before'],after,code)
        successes.append({'seed':case['seed'],'proof':case['fresh_average_proof'],'native':actual})
    for label,request,before,reason in controls(cases[0]):
        raw,err,after,code=observe(label,request,before,2)
        need(code==2 and not raw and err.splitlines()==[reason.encode()] and before==after,
             'fresh-average exact refusal and unchanged predecessor '+label)
        refusals.append({'name':label,'exit':2,'reason':reason,'before':inventory(before),'after':inventory(after)})
    return {'status':'verified-native-full52-fresh-average-stage','native_calls':9,
            'parent_report_sha256':parent,'successes':successes,'refusals':refusals,
            'quality_evaluated':False,'os_crash_durability_verified':False}
