"""Independent full-key and append-record replay; paired inclusive native timing."""
import statistics
from hashlib import sha256
import struct

from tests.role_proof9_cold_training_reference import (forecast as old_forecast,request as old_request,
    world_shapes,encoded,RESERVATION as OLD_RESERVATION,EPOCHS,EXTRA as OLD_EXTRA,RECORD)
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_five_worlds_wire_reference import read_state
from tests.virtual_role_walk_wire_reference import Reader
from tests.role_proof9_cold_kernel_reference import timing
from tests.virtual_role_walk_reference import need

EXTRA=40
PARENT=256
PAIRS=12
WARMUPS=1
MODES=('baseline','append')
Q=1<<52

def digest(data):
    return sha256(data).hexdigest()

def forecast():
    f=list(old_forecast())
    f[0]+=PARENT+16*EXTRA
    f[1]+=EXTRA
    f[2]+=8*EXTRA
    f[3]+=EXTRA
    f[9]+=PARENT
    return tuple(f)

def request(seed,count=5,profile=2,start=0):
    return b'OPLR9I06'+old_request(seed,count,profile,start)[8:]

def reservation():
    r=list(OLD_RESERVATION)
    # Cumulative writes, not current directory or two-bank address.
    r[3]=r[6]*RECORD
    return tuple(r)

class AppendModel:
    """Independent historical physical image; latest offsets publish only per complete epoch."""
    def __init__(self):
        self.raw=bytearray()
        self.offsets={}
        self.write_seeks=0
        self.epochs=[]
    def transition(self,epoch,shapes,before,after):
        # Before any staging, reconstruct the exact committed previous image.
        need({key:bytes(self.raw[at:at+RECORD]) for key,at in self.offsets.items()}==
             {key:encoded(row,epoch-1) for key,row in before.items()},'append previous exact committed offsets')
        prior=dict(self.offsets)
        old_extent=len(self.raw)
        pending={};writes=0
        for shape in shapes:
            key=shape[:3]
            row=encoded(after.get(key),epoch)
            if row is None:
                need(key not in prior,'append no prior retained cancellation')
                continue
            pending[key]=len(self.raw);self.raw.extend(row);writes+=1
        need(self.offsets==prior and all(at>=old_extent for at in pending.values()),
             'append prior offsets immutable until logical commit')
        self.offsets.update(pending)
        self.write_seeks+=bool(writes)
        need({k:bytes(self.raw[at:at+RECORD]) for k,at in self.offsets.items()}==
             {k:encoded(row,epoch) for k,row in after.items()},'append every complete committed state matches independent exact stage')
        self.epochs.append({'epoch':epoch,'writes':writes,'seek_calls':int(bool(writes)),
            'file_extent':len(self.raw),'live_records':len(self.offsets),'stale_records':len(self.raw)//RECORD-len(self.offsets)})

def verify(raw,physical,seed,baseline,baseline_result):
    reader=Reader(raw,forecast()[3]);old=Reader(baseline,old_forecast()[3])
    reader.magic(b'OPLR9E06');old.magic(b'OPLR9E05')
    need(reader.words(20)==(1,2,0,5,*forecast()) and old.words(20)==(1,2,0,5,*old_forecast()) and
         reader.take(32)==old.take(32)==seed,'append independently composed preflight and seed')
    model=AppendModel();seen={};owned={}
    for e in range(1,EPOCHS+1):
        world=take_world(reader,e)
        need(world==take_world(old,e),'append exact native world byte parity')
        before=owned.copy();stage(world,seen,owned)
        model.transition(e,world_shapes(world),before,owned)
    at,old_at=reader.at,old.at
    current=read_state(reader);previous=read_state(old)
    need(current==previous==owned and reader.raw[at:reader.at]==old.raw[old_at:old.at],
         'append exact canonical full-key committed image')
    block=len(raw)-24-OLD_EXTRA-EXTRA;old_block=len(baseline)-24-OLD_EXTRA
    need(reader.take(block-reader.at)==old.take(old_block-old.at),'append exact pre-backing numerical owner and seeded receipts')
    reader.magic(b'OPLCRB01');old.magic(b'OPLCRB01')
    b=list(reader.words(18));prior=list(old.words(18))
    need(b[14]==len(model.raw)==len(physical) and b[14]==b[9] and b[8]*RECORD==b[14],
         'append exact physical accumulated extent')
    b[14]=prior[14]
    need(b==prior,'append no work, numerical or lookup ledger changed')
    metrics=reader.words(4)
    need(metrics==old.words(4) and reader.words(11)==reservation() and old.words(11)==OLD_RESERVATION,
         'append unchanged working cache, explicit new cumulative file cap')
    reader.magic(b'OPLCRA01')
    live=len(model.offsets)*RECORD
    want=(prior[6],model.write_seeks,len(model.raw),live)
    need(reader.words(4)==want and 0<model.write_seeks<=5 and prior[8]==sum(e['writes'] for e in model.epochs),
         'append one actual write seek per nonempty epoch, unchanged reads, exact live bytes')
    reader.magic(b'OPLR9F06');old.magic(b'OPLR9F05')
    p,size=reader.words(2);pp,oldsize=old.words(2)
    need(p==pp+PARENT and size==len(raw)==len(baseline)+EXTRA and oldsize==len(baseline),'append exact parent and output byte ledger')
    reader.end();old.end()
    need(bytes(model.raw)==physical,'append full ordered physical bytes, including obsolete records')
    return {'forecast':forecast(),'reservation':reservation(),'native_sha256':digest(raw),'physical_sha256':digest(physical),
            'old_file_extent':prior[14],'append_file_extent':len(physical),'live_bytes':live,
            'stale_bytes':len(physical)-live,'old_write_seeks':prior[8],'append_write_seeks':model.write_seeks,
            'read_seeks':prior[6],'rows':len(current),'epochs':model.epochs,
            'canonical_state_sha256':baseline_result['canonical_state_sha256'],'quality_gate':False}

def control_files():
    def record(actor,holding,ordinal,source,avg):
        data=struct.pack('<5Q',actor,holding,ordinal,source,2)
        data+=bytes(48)+struct.pack('<2Q',avg,Q//2)
        data+=bytes(48)+struct.pack('<2Q',0,Q//2)
        return data+bytes(RECORD-len(data))
    a1=record(0,0,1,1,Q);a2=record(0,0,1,1,2*Q);b1=record(1,0,2,2,Q)
    return {'sequential.bin':a1+a2+b1,'empty-first.bin':a1,'wrong-projection.bin':a1+a2,
            'short-read.bin':a1[:-1],'malformed.bin':b''}

def controls(seed):
    reason='cold proof9 bounded lifetime and start'
    return (
        ('wrong-profile',request(seed,profile=0),reason),
        ('wrong-count',request(seed,count=32),reason),
        ('wrong-start',request(seed,start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'cold proof9 fixed study seed'),
        ('trailing',request(seed)+b'\0','role input trailing bytes'),
        ('wrong-magic',old_request(seed),'role input version magic'),
        ('existing-scratch',request(seed),'cold proof9 fresh scratch directory'),
    )

def sequence():
    for i in range(3):
        for pair in range(WARMUPS+PAIRS):
            yield {'seed_index':i,'pair':pair,'warmup':pair<WARMUPS,
                   'order':list(MODES if (i+pair)%2==0 else MODES[::-1])}

def summarize(rows):
    med=statistics.median
    pooled=[];seeds=[]
    for i in range(3):
        rs=[x for x in rows if x['seed_index']==i and not x['warmup']]
        need(len(rs)==PAIRS,'append fixed paired timing census')
        ratios=[x['append']['walk_ns']/x['baseline']['walk_ns'] for x in rs];pooled+=ratios
        seeds.append({'seed_index':i,'pairs':len(rs),'median_ratio':med(ratios),'faster_pairs':sum(x<1 for x in ratios),
                      'walk_medians_ns':{m:med(x[m]['walk_ns'] for x in rs) for m in MODES},
                      'export_medians_ns':{m:med(x[m]['export_ns'] for x in rs) for m in MODES}})
    gate=med(pooled)<=0.95 and sum(x['median_ratio']<=0.95 for x in seeds)>=2 and max(x['median_ratio'] for x in seeds)<=1.05
    return {'paired_median_ratio':med(pooled),'faster_pairs':sum(x<1 for x in pooled),'speed_gate':gate,
            'seeds':seeds,'pairs':len(pooled),'measured_native_calls':2*3*PAIRS,'warmup_native_calls':2*3*WARMUPS,
            'gate':{'pooled_max':0.95,'minimum_seed_medians_at_most_0_95':2,'each_seed_max':1.05},
            'measured_interval':'steady_clock inclusive write_seeded_worlds; separate final export; no phase observer'}
