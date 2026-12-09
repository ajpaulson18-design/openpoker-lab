"""Independent one-pass authenticated cold reopen: exact output and I/O witness."""
from hashlib import blake2b
import struct

from tests.role_full52_durable_intermediate_reference import (
    pinned as prior_cases,words,digest,inventory,OUTPUT_CAP,
)
from tests.role_cold_durable_batch_reference import snapshot_digest
from tests.role_checkpoint_continuous_reference import take_world
from tests.role_full52_durable_phase_reference import timing
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need

FIXED_MANIFEST=232
SCAN_RECEIPT_BYTES=56
SCAN_RECEIPT_WORK=256


def manifest_entries(raw):
    need(len(raw)>=FIXED_MANIFEST and raw[:8]==b'OPLDBM01',
         'sequential exact prior manifest format')
    absolute_end,extent,live_bytes,visible,indexed=struct.unpack_from('<5Q',raw,128)
    need(absolute_end==32 and len(raw)==FIXED_MANIFEST+64*indexed,
         'sequential bounded exact predecessor extent')
    entries=[struct.unpack_from('<8Q',raw,FIXED_MANIFEST+64*i) for i in range(indexed)]
    need([r[:3] for r in entries]==sorted(set(r[:3] for r in entries)) and
         all(r[7] in (0,1) for r in entries) and sum(r[7] for r in entries)==visible and
         sum(r[6] for r in entries)==live_bytes,'sequential exact canonical prior index census')
    return entries,extent,live_bytes,visible,indexed


def physical_scan(before):
    entries,extent,live_bytes,visible,indexed=manifest_entries(before['manifest32.bin'])
    ordered=sorted((r[5],r[6],r[:5]) for r in entries if r[7])
    need(len(before['rows.bin'])==extent and len(ordered)==visible,
         'sequential authenticated prior backing extent')
    blocks=0
    cursor=0
    gaps=[]
    for offset,size,_ in ordered:
        need(cursor<=offset and 49<=size<=289 and offset+size<=extent,
             'sequential sorted nonoverlapping live frame extents')
        if offset>cursor:
            gaps.append((cursor,offset))
            blocks+=(offset-cursor+4095)//4096
        blocks+=1
        cursor=offset+size
    if cursor<extent:
        gaps.append((cursor,extent))
        blocks+=(extent-cursor+4095)//4096
    need(sum(end-start for start,end in gaps)+live_bytes==extent,
         'sequential complete physical prefix partition')
    old_reads=(extent+4095)//4096+visible
    order_work=8192+128*visible
    order_bytes=2176+16*visible
    return {'entries':entries,'ordered':ordered,'gaps':gaps,'extent':extent,
            'live_bytes':live_bytes,'visible':visible,'indexed':indexed,
            'read_calls':blocks,'seeks':1,'old_read_calls':old_reads,
            'old_seeks':visible+1,'old_bytes':extent+live_bytes,
            'order_work':order_work,'order_bytes':order_bytes}


def expected(case):
    scan=physical_scan(case['before'])
    order_work,order_bytes=scan['order_work'],scan['order_bytes']
    raw=case['intermediate_stdout']
    original=case['proof']
    reader=Reader(raw,original['model']['header'][7])
    reader.magic(b'OPLR9E16')
    header=list(reader.words(20))
    need(tuple(header)==original['model']['header'],'sequential exact independent prior wire header')
    header[4]+=order_work+SCAN_RECEIPT_WORK+32*SCAN_RECEIPT_BYTES
    header[5]+=order_bytes//8
    header[6]+=8*order_bytes
    header[7]+=SCAN_RECEIPT_BYTES
    header[12]+=order_work
    header[13]+=SCAN_RECEIPT_WORK
    out=bytearray(b'OPLR9E17'+words(header)+reader.take(32))
    reader.magic(b'OPLRDP01')
    out.extend(b'OPLRDP01'+reader.take(13*8+64))
    for epoch in range(33,49):
        out.extend(take_world(reader,epoch))
    reader.magic(b'OPLRDR01')
    out.extend(b'OPLRDR01'+reader.take(36*8))
    reader.magic(b'OPLR32S1')
    out.extend(b'OPLR32S1'+reader.take(12*8))
    reader.magic(b'OPLRSR16')
    out.extend(b'OPLRSR16'+reader.take((4*16+2)*8))
    reader.magic(b'OPLCRB01')
    cold=list(reader.words(18))
    metrics=reader.take(4*8)
    reserve=list(reader.words(11))
    cold[0]+=order_work
    reserve[0]+=order_work
    reserve[1]+=order_bytes
    reserve[10]+=order_bytes
    out.extend(b'OPLCRB01'+words(cold)+metrics+words(reserve))
    reader.magic(b'OPLCRA01')
    out.extend(b'OPLCRA01'+reader.take(4*8))
    reader.magic(b'OPLRDB01')
    out.extend(b'OPLRDB01'+reader.take(14*8+64))
    scan_receipt=(scan['extent'],scan['read_calls'],scan['seeks'],scan['live_bytes'],
                  scan['visible'],order_work)
    out.extend(b'OPLRSS01'+words(scan_receipt))
    reader.magic(b'OPLR9F16')
    parent,length=reader.words(2)
    reader.end()
    out.extend(b'OPLR9F17'+words((parent+SCAN_RECEIPT_WORK,length+SCAN_RECEIPT_BYTES)))
    wire=bytes(out)
    need(len(wire)==length+SCAN_RECEIPT_BYTES<=header[7] and header[4]<=500000000 and
         header[5]<=2000000 and header[6]<=1<<30 and header[12]<=75000000 and
         header[13]<=115000000 and header[7]<=OUTPUT_CAP and
         reserve[1]<=2*1024*1024 and reserve[2]<=64*1024 and cold[0]<=reserve[0],
         'sequential exact composed unchanged caps and complete wire')
    return wire,{'header':header,'cold_receipt':cold,'cold_reservation':reserve,
        'scan_receipt':scan_receipt,'prior_physical_bytes':scan['old_bytes'],
        'prior_physical_seeks':scan['old_seeks'],'prior_logical_read_calls':scan['old_read_calls'],
        'sequential_physical_bytes':scan['extent'],'sequential_physical_seeks':1,
        'sequential_logical_read_calls':scan['read_calls'],'bytes_avoided':scan['live_bytes'],
        'seeks_avoided':scan['visible'],'added_order_memory_bytes':order_bytes,
        'added_order_modeled_work':order_work,'raw_sha256':digest(wire),
        'manifest_digest':original['manifest_digest'],'physical_sha256':original['physical_sha256'],
        'retained_policy_sha256':original['retained_policy_sha256'],'output_bytes':len(wire)}


def pinned():
    cases,parent=prior_cases()
    for seed,case in cases.items():
        wire,proof=expected(case)
        case['sequential_request']=b'OPLR9I17'+case['intermediate_request'][8:]
        case['sequential_stdout']=wire
        case['sequential_after']={**case['intermediate_after'],'wire48.bin':wire}
        case['sequential_proof']=proof
    return cases,parent


def verify(case,raw,stderr,before,after,code,*,mode='sequential',timed=False):
    need(mode in ('intermediate','sequential') and code==0 and before==case['before'] and
         raw==case[mode+'_stdout'] and after==case[mode+'_after'],
         'sequential exact complete native generation '+mode)
    observed=timing(stderr) if timed else None
    need(timed or not stderr,'sequential untimed emits no diagnostic')
    return {'mode':mode,'timed':timed,'exit':code,'timing':observed,'stdout_sha256':digest(raw),
            'before':inventory(before),'after':inventory(after)}


def controls(case):
    before=case['before']
    request=case['sequential_request']
    scan=physical_scan(before)
    entries=list(scan['entries'])
    live=[i for i,r in enumerate(entries) if r[7]]
    first,second=live[:2]
    altered=list(entries[second])
    altered[5]=entries[first][5]
    need(altered[5]+altered[6]<=scan['extent'],'sequential overlapping control bounded extent')
    entries[second]=tuple(altered)
    # Reauthenticate both outer manifest and its backing digest. The refusal
    # therefore exercises semantic overlap validation, not digest mismatch.
    raw=bytearray(before['manifest32.bin'])
    raw[168:232]=bytes.fromhex(snapshot_digest(32,before['rows.bin'],entries))
    raw[FIXED_MANIFEST:]=b''.join(words(r) for r in entries)
    trust=blake2b(raw).digest()
    need(scan['gaps'],'sequential real obsolete-prefix gap control')
    gap=bytearray(before['rows.bin'])
    gap[scan['gaps'][0][0]]^=1
    return (
        ('old-magic',case['intermediate_request'],before,'role input version magic'),
        ('wrong-digest',request[:-64]+bytes(64),before,'durable manifest trusted digest or extent'),
        ('unknown-suffix',request,{**before,'rows.bin':before['rows.bin']+b'\x01'},'cold batch exact input extent'),
        ('overlapping-live',request[:-64]+trust,{**before,'manifest32.bin':bytes(raw)},
         'cold sequential overlapping live extent'),
        ('corrupt-obsolete-gap',request,{**before,'rows.bin':bytes(gap)},'cold batch trusted digest mismatch'),
        ('existing-candidate',request,case['sequential_after'],'durable trainer existing prior and fresh candidate'),
    )


def matrix(observe):
    cases,parent=pinned()
    successes=[]
    refusals=[]
    for index,case in cases.items():
        label=f'seed{index}-sequential'
        raw,err,after,code=observe(label,case['sequential_request'],case['before'],0)
        actual=verify(case,raw,err,case['before'],after,code)
        successes.append({'seed':case['seed'],'proof':case['sequential_proof'],'native':actual})
    for label,request,before,reason in controls(cases[0]):
        raw,err,after,code=observe(label,request,before,2)
        need(code==2 and not raw and err.splitlines()==[reason.encode()] and before==after,
             'sequential exact refusal and unchanged predecessor '+label)
        refusals.append({'name':label,'exit':code,'reason':reason,'before':inventory(before),'after':inventory(after)})
    return {'status':'verified-native-full52-durable-sequential-reopen','native_calls':9,
            'parent_report_sha256':parent,'successes':successes,'refusals':refusals,
            'quality_evaluated':False,'os_crash_durability_verified':False}
