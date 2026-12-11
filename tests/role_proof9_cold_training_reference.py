"""Independent exact sampled training, full-key image and physical cold-bank replay."""
import struct
from hashlib import sha256

from tests.role_proof9_direct_stage_reference import forecast as historical_forecast,request as prior_request,verify as prior_verify
from tests.role_proof9_leased_catalog_reference import LOOKUP
from tests.role_five_worlds_wire_reference import CATALOG_INIT,read_state
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_proof9_cold_rows_reference import FIELDS,RECORD,record
from tests.virtual_role_walk_reference import need
from tests.virtual_role_walk_wire_reference import Reader

EPOCHS=5
STAGE=203
ROWS=EPOCHS*STAGE
MAP=128+32*(ROWS+1).bit_length()
RECORD_WORK=16*RECORD+512
EXTRA=272
METADATA=160*ROWS+16*STAGE+4096
NUMERIC=8*RECORD+3*4096+512
FILE=2*ROWS*RECORD
CODEC=128*ROWS+2*ROWS*4096
MEMORY=METADATA+NUMERIC+512*STAGE+8192
WORK=(512+256*EPOCHS+ROWS*(MAP+128)+ROWS*(MAP+1024)+3*ROWS*RECORD_WORK+
      EPOCHS*(1024+128*STAGE)+256+128*ROWS)
RESERVATION=(WORK,METADATA,NUMERIC,FILE,ROWS,2*ROWS,ROWS,ROWS,1,CODEC,MEMORY)

def forecast():
    f=list(historical_forecast())
    f[0]+=WORK+CODEC+512+16*EXTRA
    f[1]+=(MEMORY+7)//8+EXTRA
    f[2]+=8*(MEMORY+EXTRA)
    f[3]+=EXTRA
    f[8]+=WORK+CODEC
    f[9]+=512
    return tuple(f)

def request(seed,count=5,profile=2,start=0):
    return b'OPLR9I05'+prior_request(seed,count,profile,start)[8:]

def world_shapes(raw):
    r=Reader(raw,505064)
    r.magic(b'OPLRWO01')
    header=r.words(18)
    r.take(280)
    shapes=[]
    for _ in range(header[15]):
        m=r.words(5);r.take(8+72*m[4]);shapes.append(m)
    r.take(64*header[17]);r.magic(b'OPLREN01');r.words(3);r.end()
    need(len({x[:3] for x in shapes})==len(shapes),'cold training independent ordered raw geometry')
    return shapes

def encoded(row,epoch):
    if row is None:return None
    m,r,a,p=row
    return record(m,(r,a),p,epoch)

def digest(data):
    return sha256(data).hexdigest()

class Banks:
    """Materialized independent model, never used by the trainer."""
    def __init__(self):
        self.directory={}
        self.file=bytearray()
        self.r={x:0 for x in FIELDS}
        self.r['work']=512
        self.cache_peak=self.present_peak=self.codec=0
        self.epochs=[]

    def read(self,key,image):
        slot,bank,shape,value=self.directory[key]
        offset=(2*slot+bank)*RECORD
        need(value==image and self.file[offset:offset+RECORD]==image,'cold training exact committed physical record')
        self.r['reads']+=1;self.r['read_bytes']+=RECORD;self.r['work']+=RECORD_WORK

    def transition(self,epoch,shapes,before,after):
        r=self.r
        r['work']+=256
        hits=0
        for shape in shapes:
            key=shape[:3]
            old=encoded(before.get(key),epoch-1)
            found=self.directory.get(key)
            need(found is None or found[2]==shape,'cold training immutable full key')
            need(old==(None if found is None else found[3]),'cold training frozen image')
            r['lookups']+=1;r['work']+=MAP+128
            if old is not None:
                hits+=1;self.read(key,old);r['hits']+=1
            else:r['misses']+=1
        # Native stage order is exactly raw transcript row order. Lookup does
        # not allocate persistent directory entries.
        writes=0
        for shape in shapes:
            key=shape[:3]
            next_value=encoded(after.get(key),epoch)
            if key not in self.directory:self.directory[key]=(len(self.directory),0,shape,None)
            slot,bank,original,old=self.directory[key]
            need(original==shape and (old is None or next_value is not None),'cold training retained row contract')
            bank=1-bank
            if next_value is not None:
                at=(2*slot+bank)*RECORD;end=at+RECORD
                if end>len(self.file):self.file.extend(bytes(end-len(self.file)))
                self.file[at:end]=next_value
                r['writes']+=1;r['write_bytes']+=RECORD;r['work']+=RECORD_WORK;writes+=1
            self.directory[key]=(slot,bank,shape,next_value)
            r['staged']+=1;r['work']+=MAP+1024
        r['work']+=1024+128*len(shapes)
        r['commits']+=1;r['flushes']+=1
        r['directory']=r['peak_directory']=len(self.directory)
        r['visible']=sum(v[3] is not None for v in self.directory.values())
        r['file_extent']=len(self.file)
        r['peak_pending']=max(r['peak_pending'],len(shapes))
        self.cache_peak=max(self.cache_peak,len(shapes))
        self.present_peak=max(self.present_peak,hits)
        self.codec+=128*len(shapes)+4096*(hits+writes)
        need({k:v[3] for k,v in self.directory.items() if v[3] is not None}==
             {k:encoded(v,epoch) for k,v in after.items()},'cold training every committed row agrees with independent integer stage')
        self.epochs.append({'epoch':epoch,'observed':len(shapes),'prior_hits':hits,'writes':writes,
                            'visible':r['visible'],'extent':r['file_extent']})

    def export(self):
        self.r['work']+=256+128*len(self.directory)
        for key,(_,_,_,value) in sorted(self.directory.items()):
            if value is None:continue
            self.read(key,value);self.r['export_rows']+=1
        self.r['exports']+=1
        return tuple(self.r[k] for k in FIELDS)

    def metrics(self):
        return self.cache_peak,self.present_peak,512*self.cache_peak,self.codec

def verify(raw,physical,seed,direct,leased,scheduled,older,reference,policy):
    reader=Reader(raw,forecast()[3]);old=Reader(direct,historical_forecast()[3])
    reader.magic(b'OPLR9E05');old.magic(b'OPLR9E04')
    need(reader.words(20)==(1,2,0,5,*forecast()) and old.words(20)==(1,2,0,5,*historical_forecast()) and
         reader.take(32)==old.take(32)==seed,'cold training independently composed preflight')
    bank=Banks();seen={};owned={}
    for epoch in range(1,EPOCHS+1):
        world=take_world(reader,epoch)
        need(world==take_world(old,epoch),'cold training full native world byte parity')
        before=owned.copy()
        stage(world,seen,owned)
        bank.transition(epoch,world_shapes(world),before,owned)
    current=read_state(reader);previous=read_state(old)
    need(current==previous==owned and list(current)==sorted(current),'cold training canonical full-key committed checkpoint')
    reader.magic(b'OPLRRC01');old.magic(b'OPLRRC01')
    ledger=list(reader.words(36));original=old.words(36)
    expected=bank.export();metrics=bank.metrics()
    need(ledger[9]==original[9]+metrics[3] and
         tuple(ledger[24:26])==(CATALOG_INIT+LOOKUP*expected[2],expected[2]),
         'cold training exact added codec and removed checkpoint Catalog work')
    ledger[9]-=metrics[3]
    ledger[24]+=LOOKUP*len(current);ledger[25]+=len(current)
    need(tuple(ledger)==original,'cold training all other numerical/owner ledgers unchanged')
    block_at=len(raw)-24-EXTRA
    need(reader.take(block_at-reader.at)==old.take(len(direct)-24-old.at),'cold training exact typed and seeded receipts')
    reader.magic(b'OPLCRB01')
    need(reader.words(18)==expected and reader.words(4)==metrics and reader.words(11)==RESERVATION,
         'cold training independently measured file work, byte and cache ledgers')
    reader.magic(b'OPLR9F05');old.magic(b'OPLR9F04')
    parent,size=reader.words(2);prior_parent,prior_size=old.words(2)
    need(parent==prior_parent+512 and size==len(raw) and prior_size==len(direct),'cold training exact parent/output ledger')
    reader.end();old.end()
    need(physical==bytes(bank.file),'cold training full physical two-bank bytes including untouched holes')
    result,canonical=prior_verify(direct,seed,leased,scheduled,older,reference,policy)
    return {'prior_result':result,'forecast':forecast(),'reservation':RESERVATION,
            'backing_receipt':dict(zip(FIELDS,expected)),'cache_metrics':metrics,
            'epochs':bank.epochs,'native_sha256':digest(raw),'physical_sha256':digest(physical),
            'canonical_state_sha256':digest(canonical),'quality_gate':False},canonical
