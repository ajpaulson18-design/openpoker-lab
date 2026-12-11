"""Verify the shared native role path on the exact nine-card quality fixture."""
import json
import struct

from tests.full_deck_public_chance_reference import proof_ranges
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_fifth_world_reference import encode_world,encode_state,words
from tests.role_five_worlds_wire_reference import (COUNT,OUT,ROWS_TOTAL,COMMITTED,RESIDENT,CATALOG_INIT,CATALOG_LOOKUP,
    CATALOG_WORDS,SEED_CAP,forecast as full_forecast,read_state,tally,typed_stage)
from tests.role_proof9_quality_reference import Reference,SEEDS,TARGET,integer_quality,ticket
from tests.virtual_joint_two_epoch_forecast_reference import copy
from tests.virtual_role_walk_reference import D,Q,need,scaled
from tests.virtual_role_walk_wire_reference import Reader


def request(seed,count=5,profile=2,start=0):
    need(type(seed) is bytes and len(seed)==32,'proof9 native 32-byte seed')
    return b'OPLR9I01'+words(1,profile,count,start)+seed


def forecast():
    result=list(full_forecast())
    words_removed=20*ROWS_TOTAL
    catalog=CATALOG_INIT+4*ROWS_TOTAL*(CATALOG_LOOKUP-160)
    chance=65536+16384*4+COUNT*(12288+64*2+256*2)
    result[0]+=catalog-result[5]+chance-result[7]
    result[1]-=words_removed
    result[2]-=64*words_removed
    result[5],result[7]=catalog,chance
    need(result[0]<=500000000 and result[1]<=2000000 and result[2]<=1<<30 and result[5]<=42000000 and
         result[7]<=110000000,'proof9 native full reduced-game forecast')
    return tuple(result)


class TraceReference(Reference):
    def sample(self,epoch):
        world=super().sample(epoch)
        ranges=proof_ranges()
        world.holdings=tuple(ranges[s][world.holding_indices[s]][0] for s in (0,1))
        self.latest_world=world
        self.latest_samples=[]
        return world

    def transcript(self,world,target,epoch,frozen):
        result=super().transcript(world,target,epoch,frozen)
        self.latest_samples.append(result)
        return result

    def step_wire(self,epoch):
        summary=self.step(epoch)
        samples=self.latest_samples
        observed={}
        for sample in samples:
            for key,value in sample['observed'].items():
                need(key not in observed or observed[key]==value,'proof9 native literal frozen identity')
                observed[key]=value
        raw=[]
        for key,(meta,units) in observed.items():
            actor=meta[0];k=meta[4]
            rr=tuple(scaled(x,D) for x in samples[actor]['regrets'].get(key,())) or (0,)*k
            aa=tuple(scaled(x,Q) for x in samples[1-actor]['averages'].get(key,())) or (0,)*k
            roles=sum(1<<t for t in (0,1) if key in samples[t]['observed'])
            raw.append((*meta,roles,units,rr,aa))
        wire=bytearray(encode_world(self.latest_world,samples,raw))
        struct.pack_into('<Q',wire,8,epoch+1)
        return bytes(wire),summary

    def final_state(self):
        result={}
        for public,(key,source,k) in self.transport.items():
            if key in self.numeric:
                r,a=self.numeric[key]
                result[public]=(*public,source,k),r,a,self.policy.get(key,uniform(k))
        need(len(result)==len(self.numeric),'proof9 complete independent native state')
        return result


def quality_from_state(fixture,state):
    grids=[{key:uniform(len(menu)) for key,menu in fixture.menus.items()} for _ in (0,1)]
    seen=set()
    for desc,r,a,units in state.values():
        actor,holding,ordinal,source,k=desc
        key=fixture.compact_key(ordinal,actor,holding)
        need(key not in seen and source==fixture.paths[ordinal>>33][0] and k==len(fixture.menus[key]) and
             tuple(units)==allocate(r) and all(x>=0 for x in a) and sum(a)<=COUNT*Q,
             'proof9 native saved row identity and exact current/average rematch')
        seen.add(key)
        grids[0][key]=tuple(units)
        grids[1][key]=allocate(a)
    quality={}
    for label,grid in zip(('current','average'),grids):
        result,receipt=integer_quality(fixture,grid)
        value=result['exploitability']
        quality[label]={'exploitability':str(value),'exploitability_bb':float(value),'passed_target':value<=TARGET,
            'profile_sb':str(result['profile_sb']),'best_responses':[str(x) for x in result['best_responses']],
            'quality_receipt':receipt}
    return quality


def verify(raw,seed,reference_report,reference_policy):
    need(seed in SEEDS,'proof9 native fixed seed suite')
    model=forecast()
    reader=Reader(raw,OUT)
    reader.magic(b'OPLR9E01')
    need(reader.words(20)==(1,2,0,COUNT,*model) and reader.take(32)==seed,'proof9 native exact independent header')
    ref=TraceReference(seed)
    seen,owned={},{}
    steps=[]
    peak=(0,0,0)
    pending_counts=[]
    for epoch in range(1,COUNT+1):
        got=take_world(reader,epoch)
        expected,summary=ref.step_wire(epoch-1)
        need(got==expected and summary==reference_report['steps'][epoch-1],
             'proof9 native exact raw world, actions, regrets and averages')
        previous=owned.copy()
        steps.append(stage(got,seen,owned))
        peak,num=typed_stage(got,previous,owned,peak)
        pending_counts.append(num)
    state=read_state(reader)
    need(state==owned==ref.final_state(),'proof9 native exact complete T5 strategy')
    canonical_state=encode_state(state)
    saved=json.loads(reference_policy)
    rows=[]
    for _,(desc,r,a,units) in sorted(state.items()):
        rows.append([list(desc[:3]),desc[3],list(r),list(a),list(units),list(allocate(a))])
    need(saved=={'epoch':5,'schema':'proof9-role-sparse-policy-v1','implicit_default':'uniform-Q52','rows':rows},
         'proof9 native matches the previously archived independent sparse policy')
    quality=quality_from_state(ref.fixture,state)
    snapshot=next(s for s in reference_report['snapshots'] if s['epoch']==5)
    need(quality==snapshot['quality'],'proof9 exact independently evaluated native saved policy')
    n,k=len(state),sum(row[0][4] for row in state.values())
    rows,slots=sum(x[0] for x in steps),sum(x[1] for x in steps)
    encounters=sum(sum(x[2][4]) for x in steps)
    walk,store_work,quantized,qwork=(sum(x[i] for x in steps) for i in range(3,7))
    store_work+=2048+128+256*n+k*(copy(649)+copy(382)+8)+512*rows+48*slots+128*sum(pending_counts)
    facade_work=512+COUNT*1280+256+1024*encounters+4224*rows
    lookups=3*rows+n
    blocks=len({(m[0],m[2]) for m in seen.values()})
    menus=len({m[3] for m in seen.values()})
    reader.magic(b'OPLRRC01')
    receipt=reader.words(36)
    facade=(facade_work,encounters,rows,encounters-rows,rows,slots,COUNT,max(x[0] for x in steps),max(x[1] for x in steps))
    store=(store_work,rows,rows,slots,COUNT,qwork,quantized,1,n,k,n,0,k,0)
    words_count=CATALOG_WORDS-20*ROWS_TOTAL
    catalog=(CATALOG_INIT+lookups*(CATALOG_LOOKUP-160),lookups,blocks,len(seen),sum(m[4] for m in seen.values()),
             menus,words_count,64*words_count)
    need(receipt[:23]==facade+store and receipt[24:32]==catalog and receipt[33:]==(model[7],COUNT*2,COUNT) and
         receipt[23]<=model[2] and receipt[32]<=model[6] and facade_work+store_work+qwork<=model[8],
         'proof9 native complete owner accounting')
    reader.magic(b'OPLR5S01')
    used=tally(state)
    need(reader.words(12)==(*COMMITTED,*RESIDENT,*used,*peak),'proof9 native exact current and requested typed cells')
    reader.magic(b'OPLRSR03')
    chance_blocks=[]
    for epoch in range(COUNT):
        for purpose,bound in ((0,29),(1,20)):
            counted=[]
            ticket(seed,epoch,purpose,bound,lambda:counted.append(1))
            chance_blocks.append(len(counted))
    tickets=tuple(v for step in steps for v in step[2][6])
    action_blocks=tuple((v+7)//8 for v in tickets)
    seed_work=1024+2048*(1+sum(chance_blocks)+sum(action_blocks))+16*sum(tickets)
    need(seed_work<=SEED_CAP and reader.words(22)==(*chance_blocks,*action_blocks,sum(tickets),seed_work),
         'proof9 native exact separate domain and seed receipt')
    reader.magic(b'OPLR9F01')
    parent,length=reader.words(2)
    reader.end()
    need(parent==1044096+walk+512+128*n+64*k+seed_work+256 and length==len(raw) and parent<=model[9],
         'proof9 native complete parent and frame')
    result={'coordinates':3*(slots+k)+2*COUNT,'final_rows':n,'final_slots':k,'staged_rows':rows,'staged_slots':slots,
            'typed_cells':used,'requested_peak_cells':peak,'quality':quality,'quality_gate':quality['average']['passed_target'],
            'store_work':store_work,'parent_work':parent,'output_bytes':length}
    return result,canonical_state
