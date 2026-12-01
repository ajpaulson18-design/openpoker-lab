"""Independent full raw native T32 trace, physical log, quota and saved-policy proof."""
import json
import struct
from hashlib import sha256

from tests.role_proof9_budget32_reference import (forecast,cold_forecast,role_memory,catalog_words,EPOCHS,
    ROWS,SLOTS,ENCOUNTERS,QUANTIZED,STAGE_ROWS,STAGE_SLOTS,WORLD_ENCOUNTERS,WORLD_QUANTIZED,
    SPOOL_BYTES,INPUT,BUDGET_WIRE)
from tests.role_proof9_five_worlds_wire_reference import TraceReference
from tests.role_proof9_quality_reference import SEEDS,TARGET,integer_quality,ticket
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_five_worlds_wire_reference import sizes,tally,add
from tests.role_proof9_cold_training_reference import world_shapes,encoded
from tests.role_proof9_cold_append_reference import AppendModel
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.role_checkpoint_resume_reference import STAGE_SLOT
from tests.virtual_joint_two_epoch_forecast_reference import copy,row_map
from tests.virtual_role_walk_reference import D,Q,need
from tests.virtual_role_walk_wire_reference import Reader

RECORD=296
CONTROL_QUOTAS={'quota-rows':(203,812,ENCOUNTERS,203),
                'quota-slots':(ROWS,546,ENCOUNTERS,QUANTIZED),
                'quota-encounters':(ROWS,SLOTS,204,QUANTIZED),
                'quota-quantized':(ROWS,SLOTS,ENCOUNTERS,1)}
CONTROL_ERRORS={'quota-rows':'role lifetime row quota','quota-slots':'role lifetime observed slot quota',
                'quota-encounters':'role epoch role encounter bound',
                'quota-quantized':'sparse scheduled quantized row bound exceeded'}

def request(seed,count=EPOCHS,profile=2,start=0):
    need(type(seed) is bytes and len(seed)==32,'budget32 exact seed extent')
    return b'OPLR9I07'+struct.pack('<4Q',1,profile,count,start)+seed

def digest(data):
    return sha256(data).hexdigest()

def header_for(r=ROWS,s=SLOTS,e=ENCOUNTERS,q=QUANTIZED):
    """Independent same per-operation model also for intentionally reduced controls."""
    cold=cold_forecast(r);t=EPOCHS
    component=(2048+128*t+r*(160+32*4+2*row_map(r))+128*r+
        t*1024+r*(512+2*row_map(STAGE_ROWS)+2*row_map(r)+128+128+256)+s*(STAGE_SLOT+32+16)+
        t*2048+r*(256+row_map(r)+32*4+256+128)+r*(256+row_map(STAGE_ROWS))+
        128+256*r+s*(copy(649)+copy(382)+8)+q*12000+cold['codec_work']+cold['work']+
        512+t*(256+512+256+256+256)+e*(512+64*(STAGE_ROWS+1).bit_length())+r*(4096+128))
    lookup=512+256*4+32*(r+1).bit_length()+8+64
    catalog=1024+8*(r+388)+r*lookup
    history=4096*1105+1280+t*(48*327+80*41+16+8*367+8*204)+r*288+e*48
    chance=65536+16384*4+t*(12288+64*2+256*2)
    seed_work=1024+(1+t*43)*2048+t*204*16
    raw_work=forecast()['raw_per_world']
    parent=1044096+t*raw_work+512+128*r+64*s+seed_work+256+512+256+256
    output=200+t*(432+32)+48*r+72*s+64*129*t+56+40*r+64*s+296+104+(8+t*4*8+16)+272+40+BUDGET_WIRE+24
    work=43000000+catalog+history+chance+component+parent+16*(output+INPUT)+16*output
    proposed=forecast()
    old_entries,old_payload=role_memory(ROWS,SLOTS,proposed['cold']['backing_bytes'])
    new_entries,new_payload=role_memory(r,s,cold['backing_bytes'])
    entries=proposed['entries']-catalog_words(ROWS)-old_entries+catalog_words(r)+new_entries
    payload=proposed['payload_bits']-64*catalog_words(ROWS)-old_payload+64*catalog_words(r)+new_payload
    full=(work,entries,payload,output,INPUT,catalog,history,chance,component,parent,raw_work,0,STAGE_ROWS,STAGE_SLOTS,r,s)
    if (r,s,e,q)==(ROWS,SLOTS,ENCOUNTERS,QUANTIZED):
        need(full==(proposed['work'],proposed['entries'],proposed['payload_bits'],proposed['output_disk_bytes'],
            INPUT,proposed['catalog_work'],proposed['history_work'],proposed['chance_work'],proposed['component'],
            proposed['parent_work'],proposed['raw_per_world'],0,STAGE_ROWS,STAGE_SLOTS,ROWS,SLOTS),
            'budget32 full independently frozen forecast')
    return (1,2,0,EPOCHS,*full)

def state_image(reader):
    start=reader.at
    reader.magic(b'OPLRCP04')
    epochs,n,k,rr,aa,grid=reader.words(6)
    need((epochs,rr,aa,grid)==(EPOCHS,365,52,Q) and 0<n<=ROWS and 2*n<=k<=min(SLOTS,4*n),
         'budget32 exact final image geometry')
    state={}
    for _ in range(n):
        desc=reader.words(5)
        need(desc[:3] not in state and 2<=desc[4]<=4,'budget32 full key')
        values=[(reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in range(desc[4])]
        state[desc[:3]]=(desc,*map(tuple,zip(*values)))
    need(list(state)==sorted(state) and sum(v[0][4] for v in state.values())==k,
         'budget32 ordered complete committed slots')
    return state,reader.raw[start:reader.at]

def raw_rows(raw):
    reader=Reader(raw,forecast()['output_disk_bytes'])
    reader.magic(b'OPLRWO01');h=reader.words(18);reader.take(280)
    result=[]
    for _ in range(h[15]):
        desc=reader.words(6);k=desc[4]
        values=[(reader.words(1)[0],reader.integer(7),reader.words(1)[0]) for _ in range(k)]
        result.append((desc[:5],any(v[1] for v in values),any(v[2] for v in values)))
    reader.take(64*h[17]);reader.magic(b'OPLREN01');reader.words(3);reader.end()
    return result

def typed_peak(raw,before,after,peak):
    retained=tally(before);pending=growth=(0,0,0)
    for desc,changed,avg in raw_rows(raw):
        k=desc[4];prior=sizes(before.get(desc[:3]))
        request=(k*bool(prior[0] or changed),k*bool(prior[1] or avg),k*bool(prior[2] or changed))
        growth=add(growth,tuple(a-b for a,b in zip(request,prior)))
        live=add(retained,pending,request)
        need(all(x<=b for x,b in zip(growth,(198,352,198))) and all(x<=SLOTS for x in live),
             'budget32 per-world producer and logical cell quota')
        peak=tuple(map(max,zip(peak,live)))
        if desc[:3] in after:
            actual=sizes(after[desc[:3]])
            need(all(x<=y for x,y in zip(actual,request)),'budget32 row fits reserved logical cells')
            pending=add(pending,actual)
    return peak

def quality_from_state(fixture,state):
    grids=[{key:uniform(len(menu)) for key,menu in fixture.menus.items()} for _ in (0,1)]
    seen=set()
    for desc,r,a,units in state.values():
        actor,holding,ordinal,source,k=desc
        key=fixture.compact_key(ordinal,actor,holding)
        need(key not in seen and source==fixture.paths[ordinal>>33][0] and k==len(fixture.menus[key]) and
             tuple(units)==allocate(r) and all(abs(x)<=16*EPOCHS*D for x in r) and
             all(x>=0 for x in a) and sum(a)<=EPOCHS*Q,'budget32 independent compact policy identity and widths')
        seen.add(key);grids[0][key]=tuple(units);grids[1][key]=allocate(a)
    quality={}
    for label,grid in zip(('current','average'),grids):
        result,receipt=integer_quality(fixture,grid)
        value=result['exploitability']
        quality[label]={'exploitability':str(value),'exploitability_bb':float(value),'passed_target':value<=TARGET,
            'profile_sb':str(result['profile_sb']),'best_responses':[str(x) for x in result['best_responses']],
            'quality_receipt':receipt}
    return quality

def verify(raw,physical,spool,seed,reference_report,reference_policy,census):
    proposal=forecast();reader=Reader(raw,proposal['output_disk_bytes'])
    need(raw==spool,'budget32 complete private spool identical to published stream')
    reader.magic(b'OPLR9E07')
    need(reader.words(20)==header_for() and reader.take(32)==seed,'budget32 exact native composed preflight')
    ref=TraceReference(seed);seen={};owned={};append=AppendModel()
    peak=(0,0,0);steps=[];hit_counts=[]
    for epoch in range(1,EPOCHS+1):
        got=take_world(reader,epoch)
        expected,summary=ref.step_wire(epoch-1)
        need(got==expected and summary==reference_report['steps'][epoch-1],
             'budget32 entire independently reconstructed native raw world')
        before=owned.copy()
        steps.append(stage(got,seen,owned))
        shapes=world_shapes(got)
        hit_counts.append(sum(m[:3] in before for m in shapes))
        peak=typed_peak(got,before,owned,peak)
        append.transition(epoch,shapes,before,owned)
        obs=census['epochs'][epoch-1]
        nr,ns,counts,_,_,quant,_=steps[-1]
        need(obs=={'encounters':sum(counts[4]),'rows':nr,'slots':ns,'quantized':quant,
                   'writes':append.epochs[-1]['writes']},'budget32 independently frozen lifetime census')
    state,checkpoint=state_image(reader)
    need(state==owned==ref.final_state() and physical==bytes(append.raw),'budget32 complete exact policy and all immutable append bytes')
    policy_rows=[]
    for desc,r,a,units in state.values():
        policy_rows.append([list(desc[:3]),desc[3],list(r),list(a),list(units),list(allocate(a))])
    need(json.loads(reference_policy)=={'epoch':EPOCHS,'schema':'proof9-role-sparse-policy-v1',
         'implicit_default':'uniform-Q52','rows':policy_rows},'budget32 exact previously archived final policy')
    quality=quality_from_state(ref.fixture,state)
    snapshot=next(x for x in reference_report['snapshots'] if x['epoch']==EPOCHS)
    need(quality==snapshot['quality'] and quality['average']['passed_target'] is False,'budget32 independent final policy quality miss retained')
    n,k=len(state),sum(v[0][4] for v in state.values())
    rows=sum(x[0] for x in steps);slots=sum(x[1] for x in steps)
    encounters=sum(sum(x[2][4]) for x in steps)
    walk=sum(x[3] for x in steps);quantized=sum(x[5] for x in steps);qwork=sum(x[6] for x in steps)
    writes=sum(x['writes'] for x in append.epochs);hits=sum(hit_counts)
    read_records=hits+n
    codec=128*rows+4096*(hits+writes)
    m=row_map(ROWS);stage_map=row_map(STAGE_ROWS)
    store_work=(2048+128*EPOCHS+rows*(160+128+2*m+128)+EPOCHS*1024+
        rows*(512+2*stage_map+2*m+128+128+256)+slots*(STAGE_SLOT+32+16)+
        EPOCHS*2048+writes*(256+m+128+128+128)+128*rows+
        128+256*n+k*(copy(649)+copy(382)+8)+codec)
    facade_work=512+EPOCHS*1280+256+1024*encounters+4224*rows
    cold_work=512+256*EPOCHS+rows*(m+128)+rows*(m+1024)+(read_records+writes)*(16*RECORD+512)+\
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
         store_work+qwork+facade_work+cold_work<=proposal['component'],'budget32 independently recomputed owner accounting')
    reader.magic(b'OPLR32S1');used=tally(state)
    need(reader.words(12)==(SLOTS,SLOTS,SLOTS,SLOTS,SLOTS,SLOTS,*used,*peak),
         'budget32 exact logical committed and requested cells')
    reader.magic(b'OPLRSR04')
    chance_blocks=[]
    for epoch in range(EPOCHS):
        for purpose,bound in ((0,29),(1,20)):
            counted=[];ticket(seed,epoch,purpose,bound,lambda:counted.append(1));chance_blocks.append(len(counted))
    tickets=tuple(v for step in steps for v in step[2][6])
    action_blocks=tuple((v+7)//8 for v in tickets)
    seed_work=1024+2048*(1+sum(chance_blocks)+sum(action_blocks))+16*sum(tickets)
    need(seed_work<=proposal['seed_work'] and reader.words(4*EPOCHS+2)==(*chance_blocks,*action_blocks,sum(tickets),seed_work),
         'budget32 independently exact complete seed ledger')
    reader.magic(b'OPLCRB01')
    cold=(cold_work,EPOCHS,rows,rows,hits,rows-hits,read_records,read_records*RECORD,writes,writes*RECORD,
        EPOCHS,len(seen),n,peak_rows,len(physical),1,n,len(seen))
    need(reader.words(18)==cold and reader.words(4)==(peak_rows,max(hit_counts),512*peak_rows,codec),
         'budget32 independently exact cold storage and cache work')
    reserve=proposal['cold']
    need(reader.words(11)==tuple(reserve[x] for x in ('work','metadata_bytes','numeric_bytes','file_bytes','lookups',
        'reads','writes','export_rows','exports','codec_work','backing_bytes')),'budget32 exact cold reservation')
    reader.magic(b'OPLCRA01')
    need(reader.words(4)==(read_records,append.write_seeks,len(physical),n*RECORD),'budget32 exact sequential seek and extent ledger')
    reader.magic(b'OPLRB320')
    need(reader.words(12)==(ROWS,SLOTS,ENCOUNTERS,QUANTIZED,WORLD_ENCOUNTERS,WORLD_QUANTIZED,
        rows,slots,encounters,quantized,SPOOL_BYTES,len(raw)),'budget32 exact lifetime quotas and full streamed extent')
    reader.magic(b'OPLR9F07');parent,length=reader.words(2);reader.end()
    need(parent==1044096+walk+512+128*n+64*k+seed_work+256+512+256+256 and
         parent<=proposal['parent_work'] and length==len(raw),'budget32 complete parent and wire')
    return {'native_sha256':digest(raw),'physical_sha256':digest(physical),'canonical_state_sha256':digest(checkpoint),
        'training_epochs':EPOCHS,'rows':rows,'slots':slots,'encounters':encounters,'quantized':quantized,
        'final_rows':n,'final_slots':k,'typed_cells':used,'logical_peak_cells':peak,'append_file_bytes':len(physical),
        'append_write_seeks':append.write_seeks,'peak_cached_records':peak_rows,'peak_cached_present':max(hit_counts),
        'component_work':store_work+qwork+facade_work+cold_work,'store_work':store_work,'quantizer_work':qwork,
        'cold_work':cold_work,'codec_work':codec,'parent_work':parent,'output_bytes':length,
        'quality':quality,'quality_gate':False},checkpoint

def control_expected(label,seed):
    """Simulate exact first refusal against the independent role traversal order."""
    limits=CONTROL_QUOTAS[label]
    rmax,smax,emax,qmax=limits
    ref=TraceReference(seed);seen={};owned={};append=bytearray();wire=bytearray(b'OPLR9E07'+struct.pack('<20Q',*header_for(*limits))+seed)
    e=slots=quantized=staged=reads=0
    for epoch in range(1,EPOCHS+1):
        raw,_=ref.step_wire(epoch-1)
        current_keys=set();current_slots=0;why=None
        for sample in ref.latest_samples:
            for meta,_ in sample['observed'].values():
                if e==emax:why='quota-encounters';break
                key=meta[:3]
                if key not in current_keys:
                    if reads==rmax:why='quota-rows';break
                    if slots+current_slots+meta[4]>smax:why='quota-slots';break
                    current_keys.add(key);current_slots+=meta[4];reads+=1
                e+=1
            if why:break
        committed_extent=len(append)
        if not why:
            stage(raw,seen,owned)
            for meta,changed,_ in raw_rows(raw):
                if changed and quantized==qmax:why='quota-quantized';break
                if changed:quantized+=1
                staged+=1;slots+=meta[4]
                record=encoded(owned.get(meta[:3]),epoch)
                if record is not None:append.extend(record)
        if why:
            need(why==label,'budget32 reduced control reached expected first lifetime guard')
            complete=epoch-1
            receipt=(complete,e,reads,reads,staged,slots,quantized,complete,staged,reads,len(append)//RECORD,
                     committed_extent,len(append),len(wire))
            return receipt,bytes(wire),bytes(append),CONTROL_ERRORS[label]
        wire.extend(raw)
    raise ValueError('budget32 reduced quota failed to refuse')

def refusal(raw,err,physical,wire,label,seed):
    receipt,expect_wire,expect_file,diagnostic=control_expected(label,seed)
    lines=err.splitlines()
    need(not raw and lines==[b'BUDGET32_REFUSAL '+b' '.join(str(x).encode() for x in receipt),diagnostic.encode()] and
         physical==expect_file and wire==expect_wire,'budget32 independently exact rejected partial receipts and private bytes')
    return {'label':label,'receipt':receipt,'diagnostic':diagnostic,'spool_sha256':digest(wire),
            'physical_sha256':digest(physical),'native_stdout_bytes':0}

def frontdoor():
    from tests.role_proof9_cold_append_reference import request as old_request
    s=SEEDS[0];common='budget32 fixed proof9 version/profile/lifetime/start'
    return (('wrong-profile',request(s,profile=0),common),('wrong-count',request(s,count=5),common),
            ('wrong-start',request(s,start=1),common),('unknown-seed',request(bytes([1])*32),'budget32 fixed study seed'),
            ('trailing',request(s)+b'\0','role input trailing bytes'),('wrong-magic',old_request(s),'role input version magic'),
            ('existing-scratch',request(s),'budget32 fresh bounded scratch directory'))
