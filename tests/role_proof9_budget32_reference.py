"""Independent proposed bounded-attempt envelope for 32 native proof9 role worlds.

This is a prospective lifetime contract, not an admitted native training run.
The current per-operation work charges and per-world producer bounds are
retained. The only new bound is an enforced cumulative visit/slot/quantizer/
encounter allowance; no completed trajectory is promised by the envelope.
"""
from tests.role_proof9_cold_append_reference import forecast as old_forecast
from tests.role_checkpoint_resume_reference import STAGE_SLOT
from tests.virtual_joint_two_epoch_forecast_reference import copy,row_map
from tests.virtual_role_walk_reference import need

EPOCHS=32
ROWS=1600
SLOTS=4200
ENCOUNTERS=1800
QUANTIZED=640
STAGE_ROWS=203
STAGE_SLOTS=546
WORLD_ENCOUNTERS=204
WORLD_QUANTIZED=76
RECORD=296
SPOOL_BYTES=12288
INPUT=4096
BUDGET_WIRE=104
WORK_CAP=500000000
COMPONENT_CAP=75000000
ENTRIES_CAP=2000000
PAYLOAD_CAP=1<<30

def cold_forecast(rows=ROWS):
    meta=160*rows+16*STAGE_ROWS+4096
    numeric=8*RECORD+3*4096+512
    # All lookups and writes may reach the lifetime row allowance;
    # each committed row may also be read once at final-only export.
    work=(512+256*EPOCHS+rows*(row_map(rows)+128)+rows*(row_map(rows)+1024)+
          3*rows*(16*RECORD+512)+1024*EPOCHS+128*rows+256+128*rows)
    return {'work':work,'metadata_bytes':meta,'numeric_bytes':numeric,'file_bytes':rows*RECORD,
            'lookups':rows,'reads':2*rows,'writes':rows,'export_rows':rows,'exports':1,
            'codec_work':128*rows+2*rows*4096,
            'backing_bytes':meta+numeric+512*STAGE_ROWS+8192}

def role_memory(rows,slots,backing_bytes,legacy=False):
    cache_entries=256+64*STAGE_ROWS
    entries=256+48*rows+16*slots+2048+(backing_bytes+7)//8+cache_entries
    # Keep the old conservative widths even for the new compact carrier.
    # In the budgeted contract the logical cumulative count may exceed
    # the prior resident-image slot ceiling; count the entire quota.
    bound=min(slots,2564) if legacy else slots
    payload=(2*bound*(649+382+64)+2*rows*2048+64*64000+8*backing_bytes+
             64*cache_entries+2*(4*630+4*365+425))
    return entries,payload

def catalog_words(rows):
    return 1024+33*rows+320*388

def forecast():
    old=old_forecast()
    r,s,e,t=ROWS,SLOTS,ENCOUNTERS,EPOCHS
    cold=cold_forecast()
    costs={
        'constructor':2048,
        'lease':t*128,
        'read':r*(160+32*4+2*row_map(r))+128*r,
        'stage':t*1024+r*(512+2*row_map(STAGE_ROWS)+2*row_map(r)+128+128+256)+s*(STAGE_SLOT+32+16),
        'commit':t*2048+r*(256+row_map(r)+32*4+256+128),
        'enumeration':r*(256+row_map(STAGE_ROWS)),
        'export':128+256*r+s*(copy(649)+copy(382)+8),
        'quantizer':QUANTIZED*12000,
        'codec':cold['codec_work'],
        'backing':cold['work'],
        'role':512+t*(256+512+256+256+256)+e*(512+64*(STAGE_ROWS+1).bit_length())+r*(4096+128),
    }
    component=sum(costs.values())
    lookup=512+256*4+32*(r+1).bit_length()+8+64
    borrowed_catalog=r*lookup
    borrowed_history=r*(32+24+16*4+48+32+24+16*4)
    role_extra_history=48*e
    role_combined=component+borrowed_catalog+borrowed_history+role_extra_history
    catalog=1024+8*(r+388)+borrowed_catalog
    history=4096*1105+1280+t*(48*327+80*41+16+8*367+8*204)+borrowed_history+role_extra_history
    chance=65536+16384*4+t*(12288+64*2+256*2)
    seeded=1024+(1+t*43)*2048+t*204*16
    parent=1044096+t*old[10]+512+128*r+64*s+seeded+256+512+256+256
    output=(200+t*(432+32)+48*r+72*s+64*129*t+56+40*r+64*s+
            296+104+(8+t*4*8+16)+272+40+BUDGET_WIRE+24)
    # Charge the existing complete wire work, plus one entire extra spool
    # pass. The stream owns at most 12 KiB, not the whole wire vector.
    work=43000000+catalog+history+chance+component+parent+16*(output+INPUT)+16*output
    old_entries,old_payload=role_memory(1015,2730,297040,legacy=True)
    new_entries,new_payload=role_memory(r,s,cold['backing_bytes'])
    base_entries=old[1]-catalog_words(1015)-old_entries-old[3]
    base_payload=old[2]-64*catalog_words(1015)-old_payload-8*old[3]
    entries=base_entries+catalog_words(r)+new_entries+SPOOL_BYTES
    payload=base_payload+64*catalog_words(r)+new_payload+8*SPOOL_BYTES
    need(STAGE_SLOT==442 and component==71046768 and role_combined==74729968 and
         work==188693776 and entries==613264 and payload==60755876 and output==993184 and
         role_combined<=COMPONENT_CAP and component<=COMPONENT_CAP and catalog<=42000000 and
         history<=42000000 and chance<=110000000 and parent<=115000000 and work<=WORK_CAP and
         entries<=ENTRIES_CAP and payload<=PAYLOAD_CAP,'proposed complete unchanged resource envelope')
    return {'epochs':t,'quotas':{'encounters':e,'rows':r,'slots':s,'quantized':QUANTIZED},
        'per_epoch':{'encounters':WORLD_ENCOUNTERS,'rows':STAGE_ROWS,'slots':STAGE_SLOTS,'quantized':WORLD_QUANTIZED},
        'component_costs':costs,'component':component,'role_combined':role_combined,
        'borrowed_catalog':borrowed_catalog,'borrowed_history':borrowed_history,'role_extra_history':role_extra_history,
        'catalog_work':catalog,'catalog_entries':catalog_words(r),'history_work':history,
        'chance_work':chance,'parent_work':parent,'raw_per_world':old[10],'seed_work':seeded,
        'cold':cold,'output_disk_bytes':output,'spool_buffer_bytes':SPOOL_BYTES,'spool_extra_work':16*output,
        'work':work,'entries':entries,'payload_bits':payload,'input_bytes':INPUT,
        'role_headroom':COMPONENT_CAP-role_combined,
        'caps':{'work':WORK_CAP,'component':COMPONENT_CAP,'entries':ENTRIES_CAP,'payload_bits':PAYLOAD_CAP,
                'catalog':42000000,'history':42000000,'chance':110000000,'parent':115000000}}

def census():
    # Import inside the function to keep the forecast a pure integer ledger.
    import json
    from tests.role_proof9_cold_rows_reference import historical_inputs
    from scripts.forecast_role_proof9_row_residency import ObservedReference,saved_policy,SEEDS
    saved,old,_=historical_inputs()
    results=[]
    quotas=forecast()['quotas']
    for i,seed in enumerate(SEEDS):
        ref=ObservedReference(seed)
        prefix=f'attempt2/{i}/normal';paired=prefix.replace('/normal','/optimized')
        previous=json.loads(saved[prefix+'/result.json'])
        visits={'encounters':0,'rows':0,'slots':0,'quantized':0,'writes':0}
        peaks={k:0 for k in visits}
        epochs=[]
        need(saved_policy(ref,0)==saved[prefix+'/policy-0.json']==saved[paired+'/policy-0.json'],
             'budget32 exact earlier starting policy')
        for epoch in range(EPOCHS):
            step,observed,row=ref.measured_step(epoch)
            earlier=old['results'][i]['epochs'][epoch]
            need(step==previous['steps'][epoch] and all(earlier[k]==v for k,v in row.items()),
                 'budget32 exact retained independent transition census')
            encounters=sum(len(s['observed']) for s in ref.observed_samples)
            current={'encounters':encounters,'rows':len(observed),'slots':row['observed_slots'],
                     'quantized':row['nonzero_regret_rows'],'writes':row['retained_stage_rows']}
            need(len(observed)<=encounters<=min(2*len(observed),WORLD_ENCOUNTERS) and
                 current['rows']<=STAGE_ROWS and current['slots']<=STAGE_SLOTS and
                 current['quantized']<=WORLD_QUANTIZED,'budget32 per-world geometry')
            for k,v in current.items():
                visits[k]+=v;peaks[k]=max(peaks[k],v)
            epochs.append(current)
        need(saved_policy(ref,EPOCHS)==saved[prefix+'/policy-32.json']==saved[paired+'/policy-32.json'] and
             all(visits[k]<=v for k,v in quotas.items()) and visits['writes']<=ROWS,
             'budget32 exact retained final policy and measured allowance headroom')
        results.append({'seed_index':i,'visits':visits,'peaks':peaks,'epochs':epochs,
                        'quota_headroom':{k:v-visits[k] for k,v in quotas.items()},
                        'retained_rows':old['results'][i]['final_retained_rows'],'quality_gate':False})
    return results
