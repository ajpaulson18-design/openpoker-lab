"""Independent exact native T32+16 full52 uniform suit-orbit continuation.

All numerical trajectories are computed by the literal Python oracle. The
binary generation candidate is authenticated against independently constructed
metadata and backing bytes; native output never establishes its own trust.
"""
from hashlib import blake2b,sha256
import struct

from tests.role_full52_durable_batch_reference import (
    block,encode as compact,uninterrupted,native_t32_parity,pinned_native,
)
from tests.role_full52_suit_orbit_sampled_reference import FixtureOrbit
from tests.role_full52_uniform_sampled_reference import SEEDS,NORMALIZER,RUNOUTS
from tests.role_full52_orbit_native_wire_reference import forecast as prior_forecast
from tests.role_cold_durable_batch_reference import forecast as cold_forecast,snapshot_digest
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_checkpoint_resume_reference import STAGE_SLOT
from tests.role_proof9_budget32_wire_reference import typed_peak
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_proof11_sampled_reference import policy_image
from tests.role_five_worlds_wire_reference import tally
from tests.virtual_joint_two_epoch_forecast_reference import copy,row_map
from tests.virtual_role_walk_reference import Q,need
from tests.virtual_role_walk_wire_reference import Reader


CAP_ROWS=1600
CAP_SLOTS=4200
STAGE_ROWS=203
STAGE_SLOTS=546
RECORD_WORK=16*296+512
FIXED_MANIFEST=232
OUTPUT_CAP=993184
GAME=b'OpenPoker fixed 1105 betting occurrences full52 all ordered uniform holdings v1'
PROFILE=b'OpenPoker full52 physical domain6 visible suit orbit profile7 Q52 R365 A52 durable v1'
QUOTAS={0:(1100,3000,1250,450),32:(400,1100,450,180)}
EMPTY=({}, {}, {}, b'')


def digest(raw):
    return sha256(raw).hexdigest()


def manifest(seed,epoch,snapshot):
    seen,rows,offsets,backing=snapshot
    entries=[(*desc,*((offsets[key][0],offsets[key][1],1) if key in rows else (0,0,0)))
             for key,desc in sorted(seen.items())]
    live=sum(e[6] for e in entries)
    cold=snapshot_digest(epoch,backing,entries)
    identity=blake2b(GAME).digest()[:32]+blake2b(PROFILE).digest()[:32]+seed
    raw=(b'OPLDBM01'+struct.pack('<Q',1)+identity+b'OPLDBS01'+
         struct.pack('<6Q',1,epoch,len(backing),live,len(rows),len(entries))+
         bytes.fromhex(cold)+b''.join(struct.pack('<8Q',*e) for e in entries))
    need(len(raw)==FIXED_MANIFEST+64*len(entries),'durable native exact manifest extent')
    return raw,blake2b(raw).digest(),live,cold


def request(seed,start,trust=None,count=None,profile=7,version=1):
    count=(32 if start==0 else 16) if count is None else count
    trust=bytes(64) if trust is None else trust
    need(len(seed)==32 and len(trust)==64,'durable native exact request extents')
    return b'OPLR9I15'+struct.pack('<4Q',version,profile,count,start)+seed+trust


def trajectory(index,fixture,archive):
    seed=SEEDS[index]
    journal,snapshots=uninterrupted(seed,fixture)
    parent=native_t32_parity(index,journal,snapshots[32],archive)
    snapshots[0]=EMPTY
    return {'seed':seed,'journal':journal,'snapshots':snapshots,'pinned_t32':parent}


def phase_work(indexed):
    return 4096+64*(FIXED_MANIFEST+64*indexed)


def model(start,previous):
    """Independent integer composition of local work and persistent storage."""
    t=32 if start==0 else 16
    terminal=int(start!=0)
    r,s,e,q=QUOTAS[start]
    indexed,live=len(previous[0]),len(previous[1])
    prior_slots=sum(row[0][4] for row in previous[1].values())
    extent=len(previous[3])
    index_upper=min(CAP_ROWS,indexed+r)
    live_upper=min(index_upper,live+r)
    slots_upper=min(CAP_SLOTS,prior_slots+s)
    cold=cold_forecast(CAP_ROWS,t,r,extent,indexed,live,terminal=bool(terminal),
                       fresh=not start,stage_rows=STAGE_ROWS)
    cold['work']+=2048*live+128*indexed
    cold['numeric_bytes']=8*296+3*4096+512+8192
    cold['codec_work']=128*r+2*r*4096
    cold['backing_bytes']=cold['metadata_bytes']+cold['numeric_bytes']+512*STAGE_ROWS+8192
    m,sm=row_map(r),row_map(STAGE_ROWS)
    cost={
        'constructor':2048,'lease':128*t,
        'read':r*(160+128+2*m)+128*r,
        'stage':t*1024+r*(512+2*sm+2*m+128+128+256)+s*(STAGE_SLOT+32+16),
        'commit':t*2048+r*(256+m+128+256+128),
        'enumeration':r*(256+sm),
        'export':terminal*(128+256*live_upper+slots_upper*(copy(649)+copy(382)+8)),
        'quantizer':q*12000,'codec':cold['codec_work'],'backing':cold['work'],
        'role':512+1536*t+1024*e+4224*r+8*4096*t+64*e+4608*indexed,
    }
    component=sum(cost.values())
    catalog_access=512+256*4+32*(r+1).bit_length()+8*21+64
    catalog_work=1024+8*(r+388)+r*catalog_access
    catalog_entries=1024+53*r+320*388
    history=4096*1105+1280+t*(48*327+80*41+16+8*367+8*204)+576*r+48*e+2048*indexed
    chance=65536+16384*2652+t*(12288+64*1326+256*(1326).bit_length())
    old=prior_forecast()
    raw=old['raw_per_world']
    seed_work=1024+(1+t*43)*2048+t*204*16
    parent=(1044096+t*raw+512+128*r+64*s+seed_work+256+512+256+256+
            512+128*2652+phase_work(index_upper)+(phase_work(indexed) if start else 0)+4096+
            terminal*(128*live_upper+64*slots_upper))
    old_manifest=FIXED_MANIFEST+64*indexed if start else 0
    new_manifest=FIXED_MANIFEST+64*index_upper
    manifest_buffers=4096+old_manifest+new_manifest
    entries=(old['entries']-old['catalog_entries']+catalog_entries-
             (old['cold']['backing_bytes']+7)//8+(cold['backing_bytes']+7)//8+manifest_buffers)
    payload=(old['payload_bits']-64*old['catalog_entries']+64*catalog_entries-
             8*old['cold']['backing_bytes']+8*cold['backing_bytes']+64*manifest_buffers)
    out=(200+4096+t*(432+32)+48*r+72*s+64*129*t+
         terminal*(56+40*live_upper+64*slots_upper)+296+104+(8+t*4*8+16)+272+40+104+24)
    work=43000000+catalog_work+history+chance+component+parent+16*(out+4096)+16*out
    role_combined=component+r*catalog_access+history-(4096*1105+1280+t*(48*327+80*41+16+8*367+8*204))
    need(work<=500000000 and entries<=2000000 and payload<=1<<30 and
         catalog_work<=42000000 and history<=42000000 and chance<=110000000 and
         component<=75000000 and role_combined<=75000000 and parent<=115000000 and out<=OUTPUT_CAP,
         'durable native independently composed unchanged caps')
    header=(1,7,start,start+t,work,entries,payload,out,4096,catalog_work,history,chance,component,parent,
            raw,0,STAGE_ROWS,STAGE_SLOTS,r,s)
    return {'header':header,'cold':cold,'component_costs':cost,'catalog_access':catalog_access,
            'catalog_entries':catalog_entries,'seed_work':seed_work,'role_combined':role_combined}


def chance_blocks(seed,epoch,purpose,bound):
    mask=(1<<(bound-1).bit_length())-1
    for count in range(1,9):
        if any((word&mask)<bound for word in block(seed,epoch,purpose,count-1)):
            return count
    raise ValueError('durable native exact bounded chance address')


def image(reader,epoch,expected_rows):
    at=reader.at
    reader.magic(b'OPLRCP05')
    step,n,s,dr,da,grid=reader.words(6)
    need((step,n,s,dr,da,grid)==(epoch,len(expected_rows),sum(v[0][4] for v in expected_rows.values()),
                                365,52,Q),'durable native checkpoint exact complete geometry')
    rows={}
    for _ in range(n):
        desc=reader.words(5)
        need(desc[:3] not in rows and 2<=desc[4]<=4,'durable native complete checkpoint descriptor')
        cells=[(reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in range(desc[4])]
        rows[desc[:3]]=(desc,*map(tuple,zip(*cells)))
    need(list(rows)==sorted(rows) and rows==expected_rows,'durable native independent exact complete persistent rows')
    return digest(reader.raw[at:reader.at]),digest(policy_image(rows))


def verify_training(raw,physical,spool,candidate,seed_data,start,fixture):
    seed=seed_data['seed']; t=32 if start==0 else 16; last=start+t
    terminal=int(start!=0)
    previous=seed_data['snapshots'][start]; target=seed_data['snapshots'][last]
    proposed=model(start,previous)
    need(raw==spool and physical==target[3] and physical.startswith(previous[3]),
         'durable native exact complete private output spool and immutable physical prefix')
    exp_manifest,candidate_hash,live_bytes,cold_hash=manifest(seed,last,target)
    need(candidate==exp_manifest,'durable native exact complete canonical snapshot including absent descriptors')
    trusted=manifest(seed,start,previous)[1] if start else bytes(64)
    rmax,smax,emax,qmax=QUOTAS[start]
    prior_indexed,prior_live=len(previous[0]),len(previous[1])
    prior_slots=sum(row[0][4] for row in previous[1].values())
    prior_extent=len(previous[3])
    reader=Reader(raw,proposed['header'][7])
    reader.magic(b'OPLR9E15')
    need(reader.words(20)==proposed['header'] and reader.take(32)==seed,
         'durable native exact independent composed reservation and seed')
    reader.magic(b'OPLRDP01')
    need(reader.words(13)==(t,start,terminal,rmax,smax,emax,qmax,CAP_ROWS,CAP_SLOTS,
                            prior_indexed,prior_live,prior_slots,prior_extent) and reader.take(64)==trusted,
         'durable native exact local quotas, persistent ceiling and trusted input generation')
    seen,owned,offsets=map(dict,previous[:3])
    running=bytearray(previous[3]); local_seen={}; steps=[]; hits_by_epoch=[]; write_seeks=0
    read_bytes=writes=carriers=0
    peak=tally(owned)
    journal=seed_data['journal'][start:last]
    for epoch,saved in zip(range(start+1,last+1),journal):
        world=take_world(reader,epoch)
        need(digest(world)==saved['raw_sha256'],'durable native exact independent physical-ticket and staged transcript')
        before=owned.copy(); shapes=world_shapes(world)
        hits=sum(shape[:3] in before for shape in shapes)
        read_bytes+=sum(offsets[shape[:3]][1] for shape in shapes if shape[:3] in before)
        used=stage(world,seen,owned)
        steps.append(used);hits_by_epoch.append(hits)
        peak=typed_peak(world,before,owned,peak)
        carriers+=len({(desc[0],(desc[2]>>30)&7) for desc in shapes})
        for desc in shapes:
            need(local_seen.setdefault(desc[:3],desc)==desc,'durable native local catalog shape identity')
        written=0
        for desc in shapes:
            key=desc[:3]
            if key in owned:
                frame=compact(owned[key],epoch,fixture)
                offsets[key]=(len(running),len(frame),digest(frame))
                running.extend(frame);written+=1
            else:
                offsets[key]=(-1,0,'')
        writes+=written;write_seeks+=bool(written)
        need(saved['used']==dict(rows=used[0],slots=used[1],encounters=sum(used[2][4]),quantized=used[5])
             and (hits,written)==(saved['hits'],saved['writes']),
             'durable native local per-world exact independent operation census')
    need((seen,owned,offsets,bytes(running))==target,'durable native exact integer Stage and complete append trajectory')
    checkpoint_hash=policy_hash=None
    if terminal:
        checkpoint_hash,policy_hash=image(reader,last,owned)
    rows,slots,encounters,quantized=(sum(x[0] for x in steps),sum(x[1] for x in steps),
                                    sum(sum(x[2][4]) for x in steps),sum(x[5] for x in steps))
    need(all(a<=b for a,b in zip((rows,slots,encounters,quantized),QUOTAS[start])),
         'durable native independently bounded local visits')
    n,k=len(owned),sum(row[0][4] for row in owned.values())
    indexed=len(seen);hits=sum(hits_by_epoch);reads=hits+terminal*n
    peak_rows=max(x[0] for x in steps);peak_slots=max(x[1] for x in steps)
    need(indexed<=CAP_ROWS and n<=CAP_ROWS and k<=CAP_SLOTS and hits+n<=rows+prior_live,
         'durable native persistent occupancy and shared credit')
    codec=128*rows+4096*(hits+writes)
    m,sm=row_map(rmax),row_map(STAGE_ROWS)
    export=terminal*(128+256*n+k*(copy(649)+copy(382)+8))
    store_work=(2048+128*t+rows*(160+128+2*m+128)+t*1024+
        rows*(512+2*sm+2*m+128+128+256)+slots*(STAGE_SLOT+32+16)+t*2048+
        writes*(256+m+128+128+128)+128*rows+export+codec)
    facade_work=(512+1280*t+terminal*256+1024*encounters+4224*rows+
                 64*encounters+4096*carriers+4608*prior_indexed)
    qwork=sum(x[6] for x in steps)
    reader.magic(b'OPLRDR01')
    receipt=reader.words(36)
    facade=(facade_work,encounters,rows,encounters-rows,rows,slots,t,peak_rows,peak_slots)
    storage=(store_work,rows,rows,slots,t,qwork,quantized,terminal,terminal*n,terminal*k,n,0,k,0)
    cat_entries=proposed['catalog_entries']
    catalog=(1024+8*(rmax+388)+rows*proposed['catalog_access'],rows,
             len({(desc[0],desc[2]) for desc in local_seen.values()}),len(local_seen),
             sum(desc[4] for desc in local_seen.values()),len({desc[3] for desc in local_seen.values()}),
             cat_entries,64*cat_entries)
    need(receipt[:23]==facade+storage and receipt[24:32]==catalog and receipt[33:]==(proposed['header'][11],2*t,t)
         and receipt[23]<=proposed['header'][6] and receipt[32]<=proposed['header'][10],
         'durable native exact role, Store, Catalog and chance ledgers within History/payload bounds')
    reader.magic(b'OPLR32S1')
    need(reader.words(12)==(CAP_SLOTS,)*6+tuple(tally(owned))+tuple(peak),'durable native exact logical cells including predecessor')
    reader.magic(b'OPLRSR16' if terminal else b'OPLRSR04')
    chances=tuple(chance_blocks(seed,epoch,purpose,bound) for epoch in range(start,last)
                  for purpose,bound in ((0,NORMALIZER),(1,RUNOUTS)))
    tickets=tuple(v for step in steps for v in step[2][6])
    action_blocks=tuple((v+7)//8 for v in tickets)
    seed_work=1024+2048*(1+sum(chances)+sum(action_blocks))+16*sum(tickets)
    need(reader.words(4*t+2)==(*chances,*action_blocks,sum(tickets),seed_work)
         and seed_work<=proposed['seed_work'],'durable native exact absolute seeded address ledger')
    reader.magic(b'OPLCRB01')
    cmap=row_map(CAP_ROWS)
    cold_work=(512+1280*t+rows*(cmap+128)+rows*(cmap+1024+128)+
               (reads+writes)*RECORD_WORK+terminal*(256+128*indexed)+
               16*len(physical)+640*indexed+1024)
    if start:
        cold_work+=16*prior_extent+prior_indexed*(512+cmap+128+128)+1024+prior_live*(RECORD_WORK+2048)
    cold=(cold_work,t,rows,rows,hits,rows-hits,reads,read_bytes+terminal*live_bytes,writes,len(physical)-prior_extent,
          t,indexed,n,peak_rows,len(physical),terminal,terminal*n,indexed)
    need(reader.words(18)==cold and reader.words(4)==(peak_rows,max(hits_by_epoch),512*peak_rows,codec),
         'durable native exact cold operations, byte movement, work and cache')
    reserve=proposed['cold']
    need(reader.words(11)==tuple(reserve[x] for x in ('work','metadata_bytes','numeric_bytes','file_bytes',
         'lookup_calls','read_records','write_records','export_rows','export_calls','codec_work','backing_bytes')),
         'durable native exact independent cold batch reservation')
    reader.magic(b'OPLCRA01')
    need(reader.words(4)==(reads,write_seeks,len(physical),live_bytes),
         'durable native exact append seek, extent and live bytes')
    reader.magic(b'OPLRDB01')
    batch=(prior_extent,prior_indexed,len(physical),indexed,prior_indexed,prior_live,
           2048*prior_live,prior_indexed,last,len(physical),live_bytes,n,indexed,len(candidate))
    need(reader.words(14)==batch and reader.take(64)==candidate_hash,
         'durable native exact reopen/census/descriptor/hash costs and new snapshot receipt')
    reader.magic(b'OPLR9F15')
    parent,length=reader.words(2);reader.end()
    expected_parent=(1044096+512+128*2652+sum(x[3] for x in steps)+
                     (phase_work(prior_indexed) if start else 0)+
                     terminal*(512+128*n+64*k)+256+seed_work+phase_work(indexed)+4096)
    need(parent==expected_parent and parent<=proposed['header'][13] and length==len(raw) and
         cold_work<=reserve['work'] and codec<=reserve['codec_work'] and
         store_work+qwork+facade_work+cold_work<=proposed['header'][12],
         'durable native exact parent and component execution receipts')
    return {'start':start,'end':last,'quota':QUOTAS[start],'model':proposed,
            'actual_visits':(rows,slots,encounters,quantized),'indexed':indexed,'live':n,'live_slots':k,
            'physical_sha256':digest(physical),'wire_sha256':digest(raw),'manifest_digest':candidate_hash.hex(),
            'cold_digest':cold_hash,'checkpoint_sha256':checkpoint_hash,'policy_sha256':policy_hash,
            'raw_sequence_sha256':digest(bytes.fromhex(''.join(e['raw_sha256'] for e in journal))),
            'component_work':store_work+qwork+facade_work+cold_work,'parent_work':parent,
            'history_work':receipt[32],'cold_receipt':cold,'batch_receipt':batch,
            'typed_cells':tally(owned),'peak_cells':peak,'output_bytes':length}


def refusal_cases(seed_data,first_files,last_files):
    seed=seed_data['seed']
    trusted=manifest(seed,32,seed_data['snapshots'][32])[1]
    final_trust=manifest(seed,48,seed_data['snapshots'][48])[1]
    malformed=bytearray(first_files['manifest32.bin'])
    malformed[FIXED_MANIFEST+56]=2
    malformed=bytes(malformed)
    corrupt=first_files['rows.bin'];corrupt=bytes([corrupt[0]^1])+corrupt[1:]
    return (
        ('wrong-digest',request(seed,32),first_files,'durable manifest trusted digest or extent'),
        ('wrong-seed',request(SEEDS[1],32,trusted),first_files,'durable manifest game profile seed identity'),
        ('authentic-malformed',request(seed,32,blake2b(malformed).digest()),
         {**first_files,'manifest32.bin':malformed},'durable snapshot boolean canonical form'),
        ('unknown-suffix',request(seed,32,trusted),
         {**first_files,'rows.bin':first_files['rows.bin']+b'\x01'},'cold batch exact input extent'),
        ('corrupt-backing',request(seed,32,trusted),
         {**first_files,'rows.bin':corrupt},'cold batch trusted digest mismatch'),
        ('stale-generation',request(seed,32,final_trust),first_files,'durable manifest trusted digest or extent'),
        ('existing-candidate',request(seed,32,trusted),last_files,'durable trainer existing prior and fresh candidate'),
    )


def verify_refusal(name,stdout,stderr,before,after,code,expected,reason):
    need(code==2 and not stdout and before==expected==after and
         stderr.splitlines()==[reason.encode('ascii')],
         'durable native exact external refusal and unchanged predecessor '+name)
    return {'name':name,'exit':code,'diagnostic':reason,'before':inventory(before),'after':inventory(after)}


def inventory(files):
    return {key:{'bytes':len(v),'sha256':digest(v)} for key,v in sorted(files.items())}



def matrix(observe):
    """Independently check six complete native training calls and seven refusals.

    The observer owns only the execution and retention of original bytes. Both
    calls for each seed must point to the same private storage directory. Every
    refusal receives its own independently checked copied generation.
    """
    fixture=FixtureOrbit()
    archive=pinned_native()
    successful=[]
    refusals=[]
    for index in range(len(SEEDS)):
        data=trajectory(index,fixture,archive)
        seed=data['seed']
        scratch=f'seed{index}-storage'
        raw,err,first_files,code=observe(f'seed{index}-fresh',request(seed,0),scratch,{},0)
        need(code==0 and not err and set(first_files)=={'rows.bin','wire32.bin','manifest32.bin'},
             'durable native exact fresh output inventory')
        fresh=verify_training(raw,first_files['rows.bin'],first_files['wire32.bin'],
                              first_files['manifest32.bin'],data,0,fixture)
        trusted=manifest(seed,32,data['snapshots'][32])[1]
        raw,err,last_files,code=observe(f'seed{index}-resume',request(seed,32,trusted),scratch,first_files,0)
        need(code==0 and not err and set(last_files)==set(first_files)|{'wire48.bin','manifest48.bin'}
             and last_files['wire32.bin']==first_files['wire32.bin']
             and last_files['manifest32.bin']==first_files['manifest32.bin'],
             'durable native exact continuation output inventory and prior generation identity')
        resumed=verify_training(raw,last_files['rows.bin'],last_files['wire48.bin'],
                                last_files['manifest48.bin'],data,32,fixture)
        successful.append({'seed':seed.hex(),'pinned_t32':data['pinned_t32'],
                           'fresh':fresh,'resumed':resumed,
                           'first_artifacts':inventory(first_files),'last_artifacts':inventory(last_files)})
        if index==0:
            for name,given,before,reason in refusal_cases(data,first_files,last_files):
                raw,err,after,code=observe(name,given,name+'-storage',before,2)
                refusals.append(verify_refusal(name,raw,err,before,after,code,before,reason))
    need(len(successful)==3 and len(refusals)==7,'durable native complete matrix geometry')
    return {'training':successful,'refusals':refusals,
            'scope':'bounded full52 uniform suit-orbit T32+16 independent exact trajectory; no atomic generation publication or equilibrium-quality claim'}
