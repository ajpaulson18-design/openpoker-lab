"""Independent native expanded eleven-card T32 trace and refusal verification."""
import struct
from hashlib import sha256

from tests.role_proof11_sampled_reference import policy_image, RUNOUTS, SEEDS, EPOCHS
from tests.role_proof11_expanded_sampled_reference import TraceExpanded, AppendModel, NORMALIZER, record, select
from tests.role_proof9_budget32_reference import (forecast as narrow_forecast,ROWS,SLOTS,ENCOUNTERS,QUANTIZED,STAGE_ROWS,
    WORLD_ENCOUNTERS,WORLD_QUANTIZED,SPOOL_BYTES)
from tests.role_proof9_budget32_wire_reference import (header_for as old_header,state_image,raw_rows,typed_peak,
    CONTROL_QUOTAS,CONTROL_ERRORS)
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_five_worlds_wire_reference import tally
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_checkpoint_resume_reference import STAGE_SLOT
from tests.virtual_joint_two_epoch_forecast_reference import copy,row_map
from tests.virtual_role_walk_reference import need
from tests.virtual_role_walk_wire_reference import Reader

RECORD=296
# The small dimensions share the same one-word catalog bitmap reservation.
# Weighted chance setup adds two source rows; each ticket scans one more
# opponent. The bit-width charge for the own search stays two.
CHANCE_DELTA=2*16384+EPOCHS*64

def forecast():
    narrow=narrow_forecast()
    return {**narrow,'chance_work':narrow['chance_work']+CHANCE_DELTA,
            'work':narrow['work']+CHANCE_DELTA}

def request(seed,count=EPOCHS,profile=4,start=0):
    need(type(seed) is bytes and len(seed)==32,'expanded proof11 native exact seed extent')
    return b'OPLR9I09'+struct.pack('<4Q',1,profile,count,start)+seed

def digest(b):return sha256(b).hexdigest()

def header_for(*args):
    h=list(old_header(*args));h[1]=4;h[4]+=CHANCE_DELTA;h[11]+=CHANCE_DELTA;return tuple(h)

def verify_training(raw,physical,spool,seed,reference,expected_policy,fixture):
    proposal=forecast();reader=Reader(raw,proposal['output_disk_bytes'])
    need(raw==spool,'expanded proof11 identical complete streamed native output')
    reader.magic(b'OPLR9E09')
    need(reader.words(20)==header_for() and reader.take(32)==seed,'expanded proof11 exact admitted native domain and header')
    ref=TraceExpanded(seed,fixture);seen={};owned={};append=AppendModel()
    peak=(0,0,0);steps=[];hit_counts=[]
    for epoch in range(1,EPOCHS+1):
        got=take_world(reader,epoch)
        expected,summary=ref.step_wire(epoch-1)
        saved=reference['epochs'][epoch-1]
        need(got==expected and digest(got)==saved['raw_sha256'] and summary['private_ticket']==saved['private_ticket'] and summary['board_rank']==saved['board_rank'],
             'expanded proof11 complete independent raw world and exact retained reference')
        before=owned.copy();steps.append(stage(got,seen,owned));shapes=world_shapes(got)
        hit_counts.append(sum(m[:3] in before for m in shapes))
        peak=typed_peak(got,before,owned,peak);writes=append.transition(epoch,shapes,before,owned)
        nr,ns,counts,_,_,quant,_=steps[-1]
        need(saved['visits']==dict(encounters=sum(counts[4]),rows=nr,slots=ns,quantized=quant) and
             saved['writes']==writes,'expanded proof11 exact independently retained visit census')
    state,checkpoint=state_image(reader)
    need(state==owned==ref.final_state() and physical==bytes(append.raw) and digest(physical)==reference['append_sha256'],
         'expanded proof11 independently exact whole immutable physical append and final state')
    policy=policy_image(state)
    need(policy==expected_policy and digest(policy)==reference['policy_sha256'],'expanded proof11 exact final sparse saved-policy input')
    for desc,rr,aa,units in state.values():
        key,source,k=fixture.compact_key(desc[2],desc[0],desc[1])
        need(source==desc[3] and k==desc[4] and key in ref.numeric,'expanded proof11 valid independent physical saved key')
    n,k=len(state),sum(v[0][4] for v in state.values())
    rows=sum(x[0] for x in steps);slots=sum(x[1] for x in steps)
    encounters=sum(sum(x[2][4]) for x in steps)
    walk=sum(x[3] for x in steps);quantized=sum(x[5] for x in steps);qwork=sum(x[6] for x in steps)
    need(reference['totals']==dict(encounters=encounters,rows=rows,slots=slots,quantized=quantized) and
         reference['first_quota_excess'] is None and n==reference['final_rows'] and k==reference['final_slots'],
         'expanded proof11 exact predeclared native cumulative allowances')
    writes=len(physical)//RECORD;hits=sum(hit_counts);reads=hits+n
    codec=128*rows+4096*(hits+writes);m=row_map(ROWS);sm=row_map(STAGE_ROWS)
    store_work=(2048+128*EPOCHS+rows*(160+128+2*m+128)+EPOCHS*1024+
        rows*(512+2*sm+2*m+128+128+256)+slots*(STAGE_SLOT+32+16)+
        EPOCHS*2048+writes*(256+m+128+128+128)+128*rows+
        128+256*n+k*(copy(649)+copy(382)+8)+codec)
    facade_work=512+EPOCHS*1280+256+1024*encounters+4224*rows
    cold_work=512+256*EPOCHS+rows*(m+128)+rows*(m+1024)+(reads+writes)*(16*RECORD+512)+\
        1024*EPOCHS+128*rows+256+128*len(seen)
    peak_rows=max(x[0] for x in steps);peak_slots=max(x[1] for x in steps)
    facade=(facade_work,encounters,rows,encounters-rows,rows,slots,EPOCHS,peak_rows,peak_slots)
    store=(store_work,rows,rows,slots,EPOCHS,qwork,quantized,1,n,k,n,0,k,0)
    cat_entries=proposal['catalog_entries'];lookup=proposal['borrowed_catalog']//ROWS
    catalog=(1024+8*(ROWS+388)+rows*lookup,rows,len({(m[0],m[2]) for m in seen.values()}),len(seen),
             sum(m[4] for m in seen.values()),len({m[3] for m in seen.values()}),cat_entries,64*cat_entries)
    reader.magic(b'OPLRRC01');receipt=reader.words(36)
    need(receipt[:23]==facade+store and receipt[24:32]==catalog and receipt[33:]==(proposal['chance_work'],2*EPOCHS,EPOCHS) and
         receipt[23]<=proposal['payload_bits'] and receipt[32]<=proposal['history_work'] and
         store_work+qwork+facade_work+cold_work<=proposal['component'],'expanded proof11 independent complete owner ledger')
    reader.magic(b'OPLR32S1');used=tally(state)
    need(reader.words(12)==(SLOTS,SLOTS,SLOTS,SLOTS,SLOTS,SLOTS,*used,*peak),'expanded proof11 exact logical cells')
    reader.magic(b'OPLRSR04');chance_blocks=[]
    for epoch in range(EPOCHS):
        for purpose,bound in ((0,NORMALIZER),(1,RUNOUTS)):
            counted=[];select(seed,epoch,purpose,bound,lambda:counted.append(1));chance_blocks.append(len(counted))
    tickets=tuple(v for step in steps for v in step[2][6]);action_blocks=tuple((v+7)//8 for v in tickets)
    seed_work=1024+2048*(1+sum(chance_blocks)+sum(action_blocks))+16*sum(tickets)
    need(seed_work<=proposal['seed_work'] and reader.words(4*EPOCHS+2)==(*chance_blocks,*action_blocks,sum(tickets),seed_work),
         'expanded proof11 independently exact new seeded chance/address ledger')
    reader.magic(b'OPLCRB01')
    cold=(cold_work,EPOCHS,rows,rows,hits,rows-hits,reads,reads*RECORD,writes,writes*RECORD,
        EPOCHS,len(seen),n,peak_rows,len(physical),1,n,len(seen))
    need(reader.words(18)==cold and reader.words(4)==(peak_rows,max(hit_counts),512*peak_rows,codec),
         'expanded proof11 exact cold numerical storage and cache ledger')
    reserve=proposal['cold']
    need(reader.words(11)==tuple(reserve[x] for x in ('work','metadata_bytes','numeric_bytes','file_bytes','lookups',
        'reads','writes','export_rows','exports','codec_work','backing_bytes')),'expanded proof11 exact cold reservation')
    reader.magic(b'OPLCRA01')
    need(reader.words(4)==(reads,append.write_seeks,len(physical),n*RECORD),'expanded proof11 exact sequential append seek/extent')
    reader.magic(b'OPLRB320')
    need(reader.words(12)==(ROWS,SLOTS,ENCOUNTERS,QUANTIZED,WORLD_ENCOUNTERS,WORLD_QUANTIZED,
        rows,slots,encounters,quantized,SPOOL_BYTES,len(raw)),'expanded proof11 exact quota and streamed extent')
    reader.magic(b'OPLR9F09');parent,length=reader.words(2);reader.end()
    need(parent==1044096+walk+512+128*n+64*k+seed_work+256+512+256+256 and
         parent<=proposal['parent_work'] and length==len(raw),'expanded proof11 complete parent/stream')
    return {'native_sha256':digest(raw),'physical_sha256':digest(physical),'canonical_state_sha256':digest(checkpoint),
        'policy_sha256':digest(policy),'epochs':EPOCHS,'rows':rows,'slots':slots,'encounters':encounters,'quantized':quantized,
        'final_rows':n,'final_slots':k,'typed_cells':used,'logical_peak_cells':peak,'append_file_bytes':len(physical),
        'append_write_seeks':append.write_seeks,'peak_cached_records':peak_rows,'peak_cached_present':max(hit_counts),
        'component_work':store_work+qwork+facade_work+cold_work,'store_work':store_work,'quantizer_work':qwork,
        'cold_work':cold_work,'codec_work':codec,'parent_work':parent,'output_bytes':length,
        'quality_evaluated':False,'quality_gate':None},checkpoint,policy

def control_expected(label,seed,fixture):
    rmax,smax,emax,qmax=limits=CONTROL_QUOTAS[label]
    ref=TraceExpanded(seed,fixture);seen={};owned={};append=bytearray()
    wire=bytearray(b'OPLR9E09'+struct.pack('<20Q',*header_for(*limits))+seed)
    e=slots=quantized=staged=reads=0
    for epoch in range(1,EPOCHS+1):
        raw,_=ref.step_wire(epoch-1);keys=set();current_slots=0;why=None
        for sample in ref.latest_samples:
            for meta,_ in sample['observed'].values():
                if e==emax:why='quota-encounters';break
                if meta[:3] not in keys:
                    if reads==rmax:why='quota-rows';break
                    if slots+current_slots+meta[4]>smax:why='quota-slots';break
                    keys.add(meta[:3]);current_slots+=meta[4];reads+=1
                e+=1
            if why:break
        committed_extent=len(append)
        if not why:
            stage(raw,seen,owned)
            for meta,changed,_ in raw_rows(raw):
                if changed and quantized==qmax:why='quota-quantized';break
                if changed:quantized+=1
                staged+=1;slots+=meta[4]
                rec=record(owned[meta[:3]],epoch) if meta[:3] in owned else None
                if rec is not None:append.extend(rec)
        if why:
            need(why==label,'expanded proof11 reduced control reaches expected first guard')
            complete=epoch-1
            receipt=(complete,e,reads,reads,staged,slots,quantized,complete,staged,reads,len(append)//RECORD,
                     committed_extent,len(append),len(wire))
            return receipt,bytes(wire),bytes(append),CONTROL_ERRORS[label]
        wire.extend(raw)
    raise ValueError('expanded proof11 reduced quota control did not refuse')

def refusal(raw,err,physical,wire,label,seed,fixture):
    receipt,expected_wire,expected_file,reason=control_expected(label,seed,fixture)
    need(not raw and err.splitlines()==[b'BUDGET32_REFUSAL '+b' '.join(str(x).encode() for x in receipt),reason.encode()] and
         physical==expected_file and wire==expected_wire,'expanded proof11 independently exact failed quota partial bytes and receipt')
    return {'label':label,'receipt':receipt,'diagnostic':reason,'physical_sha256':digest(physical),
            'spool_sha256':digest(wire),'native_stdout_bytes':0}

def frontdoor():
    from tests.role_proof11_budget32_wire_reference import request as old_request
    s=SEEDS[0];common='budget32 fixed expanded proof11 version/profile/lifetime/start'
    return (('wrong-profile',request(s,profile=3),common),('wrong-count',request(s,count=5),common),
            ('wrong-start',request(s,start=1),common),('unknown-seed',request(bytes([1])*32),'budget32 fixed study seed'),
            ('trailing',request(s)+b'\0','role input trailing bytes'),('wrong-magic',old_request(s),'role input version magic'),
            ('existing-scratch',request(s),'budget32 fresh bounded scratch directory'))
