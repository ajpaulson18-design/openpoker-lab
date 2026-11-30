"""Independent exact proof9 cold-row storage input and physical two-bank image oracle."""
import json
import struct
from pathlib import Path
from hashlib import sha256

from scripts import joint_evidence_archive as archive,replay_role_proof9_quality as historical
from scripts import replay_role_proof9_row_residency as residency
from scripts.run_role_proof9_scheduled_matrix import retained
from scripts.forecast_role_proof9_row_residency import ObservedReference,saved_policy
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.role_proof9_quality_reference import SEEDS,CHECKPOINTS
from tests.virtual_role_walk_reference import D,Q,need

T=32
STAGE=203
DIRECTORY=T*STAGE
RECORD=296
REQUEST_CAP=32+T*(24+STAGE*(56+2*RECORD))
EXPORT_ROWS=sum(CHECKPOINTS)*STAGE
OUTPUT_CAP=8+12*8+T*(24+8+18*8)+2*24+RECORD*EXPORT_ROWS
LOOKUPS=2*T*STAGE
READS=LOOKUPS+EXPORT_ROWS
WRITES=T*STAGE
MAP=128+32*(DIRECTORY+1).bit_length()
RECORD_WORK=16*RECORD+512
WORK=512+256*T+LOOKUPS*(MAP+128)+WRITES*(MAP+1024)+(READS+WRITES)*RECORD_WORK+T*(1024+128*STAGE)+2*256+128*EXPORT_ROWS
METADATA=160*DIRECTORY+16*STAGE+4096
NUMERIC=8*RECORD+3*4096+512
FILE=2*DIRECTORY*RECORD
RESERVATION=(WORK,METADATA,NUMERIC,FILE,LOOKUPS,READS,WRITES,EXPORT_ROWS)
FIELDS=('work','commits','staged','lookups','hits','misses','reads','read_bytes','writes','write_bytes',
        'flushes','directory','visible','peak_pending','file_extent','exports','export_rows','peak_directory')


def words(*numbers):
    need(all(type(n) is int and 0<=n<1<<64 for n in numbers),'cold reference unsigned wire words')
    return struct.pack('<'+'Q'*len(numbers),*numbers)


def record(shape,values,units,epoch):
    actor,holding,ordinal,source,k=shape
    need(actor in (0,1) and holding in (0,1) and ordinal>>33<1105 and source<388 and 2<=k<=4 and
         len(values[0])==len(values[1])==len(units)==k and 1<=epoch<=T,'cold reference legal row shape')
    r,a=values
    need((any(r) or any(a)) and all(type(x) is int and abs(x)<=16*epoch*D for x in r) and
         all(type(x) is int and x>=0 for x in a) and sum(a)<=epoch*Q and
         tuple(units)==allocate(r) and sum(units)==Q,'cold reference exact signed values and Q52 policy')
    raw=words(*shape)+b''.join(x.to_bytes(48,'little',signed=True)+words(y,p) for x,y,p in zip(r,a,units))
    return raw+bytes(RECORD-len(raw))


def row_from(number,policies,key,shape,epoch):
    if key not in number:return None
    r,a=number[key];k=shape[4]
    return record(shape,(r,a),policies.get(key,uniform(k)),epoch)


class Model:
    """Independent materialized oracle; never the native owner under test."""
    def __init__(self):
        self.directory={}
        self.pending={}
        self.banks=bytearray()
        self.receipt={n:0 for n in FIELDS}
        self.receipt['work']=512

    def charge(self,n):
        self.receipt['work']+=n
        need(self.receipt['work']<=WORK,'cold reference bounded model work')

    def begin(self):
        need(not self.pending and self.receipt['commits']<T,'cold reference transaction begin')
        self.charge(256)

    def lookup(self,shape,expected):
        self.receipt['lookups']+=1;self.charge(MAP+128)
        row=self.directory.get(shape[:3])
        if row is not None:need(row['shape']==shape,'cold reference immutable descriptor')
        value=None if row is None else row['current']
        need(value==expected,'cold reference exact before and pending frozen image')
        if value is None:self.receipt['misses']+=1
        else:
            self.receipt['hits']+=1
            self.read(row,value)

    def read(self,row,value):
        offset=(2*row['slot']+row['bank'])*RECORD
        need(self.banks[offset:offset+RECORD]==value,'cold reference exact committed physical bank')
        self.receipt['reads']+=1;self.receipt['read_bytes']+=RECORD;self.charge(RECORD_WORK)

    def stage(self,shape,after):
        self.charge(MAP+1024)
        key=shape[:3]
        if key not in self.directory:
            need(len(self.directory)<DIRECTORY,'cold reference bounded directory')
            self.directory[key]={'shape':shape,'slot':len(self.directory),'bank':0,'current':None}
        row=self.directory[key]
        need(row['shape']==shape and key not in self.pending and len(self.pending)<STAGE,'cold reference exact pending identity')
        bank=1-row['bank']
        if after is not None:
            offset=(2*row['slot']+bank)*RECORD
            end=offset+RECORD
            need(end<=FILE and len(after)==RECORD,'cold reference exact pending physical bank')
            if end>len(self.banks):self.banks.extend(bytes(end-len(self.banks)))
            self.banks[offset:end]=after
            self.receipt['writes']+=1;self.receipt['write_bytes']+=RECORD;self.charge(RECORD_WORK)
        self.pending[key]=(bank,after)
        self.receipt['staged']+=1
        self.receipt['directory']=len(self.directory)
        self.receipt['peak_directory']=max(self.receipt['peak_directory'],len(self.directory))
        self.receipt['peak_pending']=max(self.receipt['peak_pending'],len(self.pending))
        self.receipt['file_extent']=len(self.banks)

    def commit(self):
        need(self.pending,'cold reference complete nonempty transaction')
        self.charge(1024+128*len(self.pending));self.receipt['flushes']+=1
        for key,(bank,after) in self.pending.items():self.directory[key].update(bank=bank,current=after)
        self.pending.clear()
        self.receipt['visible']=sum(r['current'] is not None for r in self.directory.values())
        self.receipt['commits']+=1

    def export(self,epoch):
        need(epoch in (5,32) and epoch==self.receipt['commits'],'cold reference explicit export schedule')
        self.charge(256+128*len(self.directory))
        rows=[]
        for key,row in sorted(self.directory.items()):
            if row['current'] is None:continue
            self.read(row,row['current']);rows.append(row['current'])
        self.receipt['export_rows']+=len(rows);self.receipt['exports']+=1
        need(len(rows)==self.receipt['visible'],'cold reference exact complete ordered image')
        return b'OPLCRI01'+words(epoch,len(rows))+b''.join(rows)

    def verify_owner(self,ref,epoch):
        expected={}
        for public,(key,source,k) in ref.transport.items():
            shape=(*public,source,k)
            raw=row_from(ref.numeric,ref.policy,key,shape,epoch) if epoch else None
            if raw is not None:expected[public]=raw
        current={key:r['current'] for key,r in self.directory.items() if r['current'] is not None}
        need(len(expected)==len(ref.numeric) and current==expected,'cold reference every complete committed image matches literal exact state')


def historical_inputs():
    saved,pins=retained(historical,'role-proof9-quality','package_role_proof9_quality2.py.txt')
    p=residency.PACKET
    manifest=archive.read(p/'manifest.json')
    need((len(manifest),sha256(manifest).hexdigest())==residency.PIN,'cold reference retained residency manifest')
    raw=archive.read(p/'role-proof9-row-residency-normal1.stdout')
    need(sha256(raw).hexdigest()==residency.REPORT and raw==archive.read(p/'role-proof9-row-residency-optimized1.stdout'),
         'cold reference retained residency exact report')
    return saved,json.loads(raw),(pins,residency.PIN)


def case(seed_index,saved,census):
    need(0<=seed_index<3 and RESERVATION==(162441984,1046704,15168,3845632,12992,20503,6496,7511) and
         REQUEST_CAP==4210208 and OUTPUT_CAP==2229040,'cold reference complete fixed independent reservation')
    seed=SEEDS[seed_index];prefix=f'attempt2/{seed_index}/normal';paired=prefix.replace('/normal','/optimized')
    raw=saved[prefix+'/result.json']
    need(sha256(raw).hexdigest()==historical.REPORTS[seed_index] and raw==saved[paired+'/result.json'],
         'cold reference exact prior seeded trajectory report')
    previous=json.loads(raw)
    oracle=ObservedReference(seed)
    model=Model()
    inp=bytearray(b'OPLCRI01'+words(1,seed_index,T))
    out=bytearray(b'OPLCRS01'+words(1,seed_index,T,RECORD,*RESERVATION))
    old_image=saved_policy(oracle,0)
    need(old_image==saved[prefix+'/policy-0.json']==saved[paired+'/policy-0.json'],'cold reference exact initial policy')
    epochs=[]
    for e in range(1,T+1):
        before_numeric=oracle.numeric.copy();before_policy=oracle.policy.copy()
        step,observed,row=oracle.measured_step(e-1)
        need(step==previous['steps'][e-1] and len(observed)==step['rows']<=STAGE,'cold reference exact every retained sampled step')
        expected=census['results'][seed_index]['epochs'][e-1]
        need(all(expected[k]==row[k] for k in row),'cold reference exact prior independent residency census')
        inp+=b'OPLCRE01'+words(e,len(observed));model.begin()
        for key,(meta,_units) in observed.items():
            shape=tuple(meta)
            need(len(shape)==5 and oracle.transport[shape[:3]]==(key,shape[3],shape[4]),'cold reference exact full key transport')
            before=row_from(before_numeric,before_policy,key,shape,e-1)
            after=row_from(oracle.numeric,oracle.policy,key,shape,e)
            inp+=words(*shape,int(before is not None),int(after is not None))+(before or b'')+(after or b'')
            model.lookup(shape,before);model.stage(shape,after);model.lookup(shape,before)
        model.commit();model.verify_owner(oracle,e)
        need(model.receipt['visible']==expected['retained_rows'] and model.receipt['directory']==expected['distinct_ever_observed_rows'],
             'cold reference exact committed and observed directory census')
        out+=b'OPLCRP01'+words(e,len(observed))
        if e in (5,32):
            body=saved_policy(oracle,e)
            need(body==saved[prefix+f'/policy-{e}.json']==saved[paired+f'/policy-{e}.json'],
                 'cold reference original exact saved checkpoint')
            out+=model.export(e)
        out+=b'OPLCRR01'+words(*(model.receipt[k] for k in FIELDS))
        epochs.append({'epoch':e,'observed_rows':len(observed),'receipt':model.receipt.copy()})
    need(len(inp)<=REQUEST_CAP and len(out)<=OUTPUT_CAP and len(model.banks)<=FILE and
         model.receipt['reads']<=READS and model.receipt['writes']<=WRITES and model.receipt['lookups']<=LOOKUPS,
         'cold reference complete bounded wire and storage')
    final=model.receipt
    stdout=('COLD_ROWS_PASS '+' '.join(map(str,(seed_index,final['commits'],final['directory'],final['visible'],
        final['writes'],final['reads'],final['file_extent'],final['work'])))+'\n').encode()
    return {'seed_index':seed_index,'epochs':epochs,'final_receipt':final,
        'input_bytes':len(inp),'output_bytes':len(out),'physical_file_bytes':len(model.banks),
        'input_sha256':sha256(inp).hexdigest(),'output_sha256':sha256(out).hexdigest(),
        'physical_file_sha256':sha256(model.banks).hexdigest(),
        'resident_numeric_buffer_bytes':NUMERIC,'quality_gate':False,'storage_only':True},bytes(inp),bytes(out),bytes(model.banks),stdout


def control_files():
    shape=(0,0,0,0,4)
    def avg(times):
        return record(shape,((0,)*4,(times*(Q//4),)*4),uniform(4),times)
    first,fourth=avg(1),avg(3)
    one=bytes(RECORD)+first
    return {'transaction.bin':fourth+first,'duplicate.bin':one,'shape.bin':one,'directory.bin':one,'partition.bin':b'',
            'regret.bin':b'','export.bin':one,'negative.bin':b'','padding.bin':b'','short-read.bin':bytes(RECORD)}
