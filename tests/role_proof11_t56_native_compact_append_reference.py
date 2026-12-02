"""Independent wire and physical-byte model for native compact T56 append."""
from hashlib import sha256
from statistics import median
import struct

from scripts.forecast_role_proof11_t56_compact_append import encode, decode
from tests.opponent_role_epoch_reference import allocate
from tests.role_checkpoint_continuous_reference import stage, take_world
from tests.role_proof11_stage_study_reference import PAIRS, WARMUPS, timing
from tests.role_proof11_t56_wire_reference import CONTROL_QUOTAS, EPOCHS, control_expected, forecast, frontdoor, request
from tests.role_proof11_sampled_reference import SEEDS
from tests.role_proof9_cold_training_reference import world_shapes
from tests.virtual_role_walk_reference import D, Q, need
from tests.virtual_role_walk_wire_reference import Reader

MODES = ('fixed', 'compact')
RECORD = 296
TIMED = '--timed'

def query(mode, data):
    return b'OPLR9I10' + data[8:] if mode == 'compact' else data

def order(index, rep):
    return MODES if (index+rep)%2==0 else MODES[::-1]

def complete(raw, physical, expected_rows):
    reader = Reader(raw, forecast()['output_disk_bytes'])
    reader.magic(b'OPLR9E09')
    reader.words(20)
    reader.take(32)
    seen, state, locations = {}, {}, {}
    packed = bytearray()
    moved = reads = bytes_read = writes = 0
    for epoch in range(1,EPOCHS+1):
        data = take_world(reader, epoch)
        shapes = world_shapes(data)
        for shape in shapes:
            previous = locations.get(shape[:3])
            if previous:
                reads += 1
                bytes_read += previous[1]
        stage(data, seen, state)
        moved += len(shapes)
        for shape in shapes:
            key = shape[:3]
            if key in state:
                original = physical[writes*RECORD:(writes+1)*RECORD]
                need(struct.unpack_from('<5Q',original) == shape, 'compact independent append key order')
                frame = encode(original)
                at = len(packed)
                packed.extend(frame)
                value, end = decode(packed,at)
                need(value==original and end==len(packed), 'compact independent physical offset round trip')
                locations[key] = at,len(frame)
                writes += 1
            else:
                need(key not in locations, 'compact independent complete retained census')
    need(moved==expected_rows and writes*RECORD==len(physical) and set(locations)==set(state),
         'compact independent physical write census')
    live = sum(size for _,size in locations.values())
    bytes_read += live
    reads += len(locations)
    # The fixed parent has been fully verified against the literal solver.
    # Its exact next-state and wire bytes remain the comparison fixtures.
    result = bytearray(raw)
    result[:8] = b'OPLR9E10'
    need(result[-24:-16]==b'OPLR9F09', 'compact independent original terminal footer')
    result[-24:-16] = b'OPLR9F10'
    def offset(magic):
        at = raw.rfind(magic)
        need(at>=reader.at and raw.find(magic)==at, 'compact independent unique storage footer')
        return at+8
    cold = offset(b'OPLCRB01')
    append = offset(b'OPLCRA01')
    previous = struct.unpack_from('<18Q',raw,cold)
    need((previous[6],previous[7],previous[8],previous[9],previous[14])
         == (reads,reads*RECORD,writes,len(physical),len(physical)), 'compact original fixed physical receipts')
    previous_append = struct.unpack_from('<4Q',raw,append)
    need(previous_append[0]==reads and previous_append[2:]==(len(physical),len(locations)*RECORD),
         'compact original offset receipt')
    for index, value in ((7,bytes_read),(9,len(packed)),(14,len(packed))):
        struct.pack_into('<Q',result,cold+8*index,value)
    struct.pack_into('<2Q',result,append+16,len(packed),live)
    return bytes(result),bytes(packed),{
        'records_read': reads, 'records_written': writes,
        'fixed_read_bytes': reads*RECORD, 'compact_read_bytes': bytes_read,
        'fixed_append_bytes': len(physical), 'compact_append_bytes': len(packed),
        'fixed_live_bytes': len(locations)*RECORD, 'compact_live_bytes': live,
        'compact_sha256': sha256(packed).hexdigest(),
    }

def quota(mode,label,seed,fixture):
    receipt,wire,physical,reason = control_expected(label,seed,fixture)
    if mode == 'compact':
        frames = [encode(physical[i:i+RECORD]) for i in range(0,len(physical),RECORD)]
        committed = receipt[11]//RECORD
        need(receipt[11]%RECORD==0 and receipt[12]==len(physical), 'compact original private refusal span')
        physical = b''.join(frames)
        size = sum(map(len,frames[:committed]))
        receipt = (*receipt[:11],size,len(physical),receipt[13])
        wire = b'OPLR9E10'+wire[8:]
    err = b'BUDGET32_REFUSAL '+b' '.join(str(n).encode() for n in receipt)
    return wire,physical,(err,reason.encode()),receipt

def controls(raw,err,physical):
    need(raw.splitlines()==[
        b'COMPACT_CONTROL frames 3',b'COMPACT_CONTROL visibility 267 161 373',
        b'COMPACT_CONTROL partial-write 123 49 106',b'COMPACT_CONTROL short-read 48 49 0',
    ] and not err, 'compact native control output')
    def image(shape, regrets):
        k=shape[-1]
        payload=b''.join(r.to_bytes(48,'little',signed=True)+struct.pack('<2Q',Q if i==0 else 0,p)
                         for i,(r,p) in enumerate(zip(regrets,allocate(regrets))))
        return struct.pack('<5Q',*shape)+payload+bytes(RECORD-40-k*64)
    a=encode(image((0,0,0,0,2),(0,0)))
    b=encode(image((1,1,1,1,3),(0,0,0)))
    updated=encode(image((0,0,0,0,2),(D,-D)))
    need(physical=={'visibility.bin':a+b+updated,'partial-write.bin':a+b+updated[:17],'short-read.bin':a[:-1]},
         'compact exact native control physical bytes')
    return {name:{'bytes':len(data),'sha256':sha256(data).hexdigest()} for name,data in sorted(physical.items())}

def summarize(records, metrics):
    need(len(records)==len(metrics)*(PAIRS+WARMUPS),'compact complete predetermined timing extent')
    seeds, pooled = [], []
    for index, measure in enumerate(metrics):
        rows = [row for row in records if row['seed_index']==index and not row['warmup']]
        need(len(rows)==PAIRS and all(row['order']==list(order(index,row['rep'])) for row in rows)
             and sum(row['order']==list(MODES) for row in rows)==PAIRS//2,
             'compact balanced pair order')
        ratios = [row['compact']['walk_ns']/row['fixed']['walk_ns'] for row in rows]
        pooled.extend(ratios)
        seeds.append({'seed_index':index, 'physical':measure, 'median_ratio':median(ratios),
                      'faster_pairs':sum(ratio<1 for ratio in ratios),
                      'walk_medians_ns':{mode:median(row[mode]['walk_ns'] for row in rows) for mode in MODES},
                      'export_medians_ns':{mode:median(row[mode]['export_ns'] for row in rows) for mode in MODES}})
    ratio = median(pooled)
    gate = ratio<=.95 and sum(s['median_ratio']<=.95 for s in seeds)>=2 and max(s['median_ratio'] for s in seeds)<=1.05
    return {'seeds':seeds, 'paired_median_ratio':ratio, 'faster_pairs':sum(x<1 for x in pooled),
            'speed_gate':gate, 'thresholds':{'pooled':.95,'min_seeds_at_pooled_threshold':2,'each_seed':1.05},
            'measured_native_calls':len(metrics)*2*PAIRS, 'warmup_native_calls':len(metrics)*2*WARMUPS}


def study(observe, data, fixture):
    sizes = [complete(raw,backing,rows) for raw,backing,_,rows in data]
    storage = controls(*observe('controls','io-controls',None))
    refusals = []
    for label in CONTROL_QUOTAS:
        for mode in MODES:
            wire, physical, lines, receipt = quota(mode,label,SEEDS[1],fixture)
            raw, err, actual = observe(mode,mode+'-'+label,query(mode,request(SEEDS[1])),'--'+label,2)
            need(not raw and tuple(err.splitlines())==lines and actual=={'wire.bin':wire,'rows.bin':physical},
                 'compact exact independent quota first refusal '+mode+' '+label)
            refusals.append({'mode':mode,'label':label,'receipt':receipt,'diagnostic':lines[1].decode()})
    front = []
    for label, given, reason in frontdoor():
        for mode in MODES:
            request_bytes = given if label=='wrong-magic' else query(mode,given)
            raw, err, actual = observe(mode,mode+'-'+label,request_bytes,None,2)
            need(not raw and err.splitlines()==[reason.encode()] and
                 actual==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
                 'compact exact independent request refusal '+mode+' '+label)
            front.append({'mode':mode,'label':label,'diagnostic':reason})
    for mode, foreign in (('fixed','compact'),('compact','fixed')):
        raw, err, actual = observe(mode,mode+'-cross-wire',query(foreign,request(SEEDS[0])),None,2)
        need(not raw and err.splitlines()==[b'role input version magic'] and not actual,
             'compact distinct request versions before backing allocation')
        front.append({'mode':mode,'label':'cross-wire','diagnostic':'role input version magic'})
    records=[]
    for i,(fixed,physical,spool,_) in enumerate(data):
        new, compact, _ = sizes[i]
        for rep in range(PAIRS+WARMUPS):
            modes=order(i,rep)
            row={'seed_index':i,'rep':rep,'warmup':rep<WARMUPS,'order':list(modes)}
            for mode in modes:
                label=f's{i}-r{rep:02d}-{mode}'
                raw, err, actual = observe(mode,label,query(mode,request(SEEDS[i])),TIMED)
                expected = (fixed,physical,spool) if mode=='fixed' else (new,compact,new)
                need((raw,actual)==(expected[0],{'rows.bin':expected[1],'wire.bin':expected[2]}),
                     'compact exact wire, physical, state and policy evidence '+label)
                row[mode]=timing(err,None)
            records.append(row)
    return {'storage_controls':storage,'quota_refusals':refusals,'request_refusals':front,
            'numerical_parity':True,'quality_evaluated':False,'full_nlhe_quality_claim':False,
            'reservation':forecast(),'result':summarize(records,[x[2] for x in sizes])}
