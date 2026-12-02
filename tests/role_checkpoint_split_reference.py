"""Independent one-shot versus serialized-checkpoint continuation for four worlds."""
from hashlib import blake2b
from itertools import combinations
import struct
from types import FunctionType, MappingProxyType

from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import allocate, uniform
from tests.role_checkpoint_image_reference import IMAGE_CAP, image_rows
from tests.role_seeded_checkpoint_reference import chance_reference
from tests.virtual_role_walk_reference import Context, D, Q, INPUT, OUTPUT, SAMPLE, SUMMARY, LIMITS, need, plan, scaled

MAX_START=(1<<64)-5
ROWS_PER_WORLD=203
SLOTS_PER_WORLD=546
PER_WORLD_BITS=20677265
OUTPUT_FOUR=404304
RESUME_DECODE_WORK=1024+256*408+128*1632
RESUME_BITS=1024+4096*408+8*704*1632
HANDS=tuple(combinations(range(52),2))


def resources(profile,count,loaded):
    need(type(loaded) is bool and count==(2 if loaded else 4),'split reference closed schedule')
    baseline=plan(profile,((0,0),(0,0)),'first')['complete']
    original_io=OUTPUT+INPUT+SUMMARY
    future_io=OUTPUT_FOUR+72+SUMMARY+(IMAGE_CAP if loaded else 0)
    # One eight-word block at a time per target. A per-world total of 129
    # ticket encounters gives at most 17 blocks across two targets.
    seeded_work=1024+(1+count*(16+17))*2048+count*129*16
    transcript={'work':(count//2)*SAMPLE['work'],'entries':SAMPLE['entries'],
                'created_bits':count*PER_WORLD_BITS,'integer_bits':4096}
    admission={
        'work':baseline['work']-SAMPLE['work']-16*original_io+transcript['work']+
               seeded_work+16*future_io+(RESUME_DECODE_WORK if loaded else 0),
        'entries':baseline['entries']-2*original_io+2*future_io+(4*1632+4096 if loaded else 4096),
        'created_bits':baseline['created_bits']-SAMPLE['created_bits']-16*original_io+
                       transcript['created_bits']+16*future_io+(RESUME_BITS if loaded else 0),
        'integer_bits':4096,
    }
    need(all(admission[key]<=LIMITS[key] for key in LIMITS),'split reference complete existing allowance')
    return {'complete':admission,'transcript':transcript,'seeded_work':seeded_work,
            'resume_stage_work':RESUME_DECODE_WORK if loaded else 0}


class Segment(Context):
    def __init__(self,profile,seed,start,*,loaded):
        need(type(loaded) is bool and type(seed) is bytes and len(seed)==32 and type(profile) is int and profile in (0,1) and
             type(start) is int and 0<=start<=(1<<64)-(3 if loaded else 5),'split reference full request domain')
        self.seed=seed
        self.start=start
        self.loaded=loaded
        self.restored=False
        count=2 if loaded else 4
        admission=resources(profile,count,loaded)
        draws=tuple(chance_reference(seed,profile,start+i) for i in range(count))
        selectors=tuple(x[0] for x in draws)
        self.blocks=sum(n for x in draws for n in x[1])
        self.ticket_count=0
        self.load_receipt=None
        # The maintained literal constructor initializes all physical and
        # public owners once. Bind the separate preflight before the first
        # construction and retain the original owner counters throughout.
        literal=Context.__init__
        def preflight(p,selected,rule,limits):
            need((p,selected,rule,limits)==(profile,selectors,'first',None),'split reference immutable preflight binding')
            return admission
        environment={**literal.__globals__,'plan':preflight,'SAMPLE':admission['transcript']}
        init=FunctionType(literal.__code__,environment)
        init(self,profile,selectors,'first',None)

    def transcript(self,world,target,frozen):
        literal=Context.transcript
        epoch=self.start+len(self.records)
        indexed=-1
        lanes=()

        def pull(rule,index):
            nonlocal indexed,lanes
            need(rule=='first' and 0<=index<129,'split reference bounded encounter')
            block,lane=divmod(index,8)
            if block!=indexed:
                need(block==indexed+1,'split reference consecutive block')
                address=bytes((self.profile,2+target,0,0))+epoch.to_bytes(8,'little')+block.to_bytes(4,'little')
                lanes=struct.unpack('<8Q',blake2b(address,key=self.seed,person=b'OPL-role-bits-v1').digest())
                indexed=block
                self.blocks+=1
            self.ticket_count+=1
            return lanes[lane]%Q

        return FunctionType(literal.__code__,{**literal.__globals__,'ticket':pull})(self,world,target,frozen)

    def restore(self,image):
        need(self.loaded and not self.restored and not self.records and not self.numeric,'split reference private fresh restore')
        rows,nr,ns=image_rows(image)
        need(0<nr<=406 and ns<=1092 and sum(len(cells) for _,cells,_ in rows)==ns,
             'split reference retained two-world source bound')
        self.meter.charge('split_literal_parent_directory',32*1105)
        parent={child:(p,a) for (p,a),child in self.children.items()}
        for metadata,coordinates,_ in rows:
            actor,holding,ordinal,source,k=metadata
            path,visible=ordinal>>33,(ordinal>>30)&7
            need(path<len(self.paths) and visible in (0,3,4,5) and (ordinal&((1<<30)-1))>>(6*visible)==0,
                 'split reference visible path extent')
            cards=tuple((ordinal>>(6*i))&63 for i in range(visible))
            need(all(c<52 for c in cards) and len(set(cards))==visible and tuple(sorted(cards[:3]))==cards[:3],
                 'split reference visible cards')
            node=self.nodes[self.paths[path]]
            need(self.paths[path]==source and node.phase=='decision' and node.street==visible and node.state.player==actor and
                 len(node.edges)==k and not set(cards)&set(HANDS[holding]), 'split reference full identity and blockers')
            chain=[]
            while path:
                need(path in parent and len(chain)<15,'split reference exact source path depth')
                p,action=parent[path]
                chain.append((p,action))
                path=p
            history=[]
            revealed=0
            for p,action in reversed(chain):
                current=self.nodes[self.paths[p]]
                if current.phase=='reveal':
                    length=current.state.board_length
                    need((revealed,length) in ((0,3),(3,4),(4,5)) and length<=visible,'split reference ordered reveal')
                    revealed=length
                    if length==3:
                        history.append('flop@'+''.join(card_name(c) for c in cards[:3]))
                    else:
                        history.append(('turn@' if length==4 else 'river@')+card_name(cards[length-1]))
                else:
                    need(current.phase=='decision' and action<len(current.edges),'split reference ordered action')
                    history.append(current.edges[action].token)
            need(revealed==visible,'split reference complete visible route')
            public=metadata[:3]
            key=(actor,holding,tuple(history))
            need(public not in self.transport and key not in self.numeric,'split reference duplicate image row')
            r,a,u=map(tuple,zip(*coordinates))
            need(all(abs(x)<=32*D for x in r) and all(0<=x<=2*Q for x in a) and sum(a) in (0,Q,2*Q) and
                 (any(r) or any(a)) and u==allocate(r),'split reference exact bounded image and recomputed policy')
            self.transport[public]=(key,source,k)
            self.numeric[key]=(tuple(x<<260 for x in r),tuple(x<<312 for x in a))
            self.policy[key]=u
        self.restored=True
        self.load_receipt={'rows':nr,'slots':ns,'work':1024+256*nr+128*ns,'bits':1024+4096*nr+8*704*ns}
        need(self.load_receipt['work']<=RESUME_DECODE_WORK and self.load_receipt['bits']<=RESUME_BITS,
             'split reference image work and bit limits')

    def run(self):
        need(not self.records and self.restored==self.loaded,'split reference established start state')
        for private,rank in self.selectors:
            world=self.law.decode(private,rank)
            frozen=MappingProxyType(dict(self.policy))
            samples=tuple(self.transcript(world,target,frozen) for target in (0,1))
            observed,regrets,averages={},{},{}
            for sample in samples:
                for key,data in sample['observed'].items():
                    need(key not in observed or observed[key]==data,'split reference dual frozen history')
                    observed[key]=data
                need(not set(regrets)&sample['regrets'].keys() and not set(averages)&sample['averages'].keys(),
                     'split reference disjoint seat update roles')
                regrets.update(sample['regrets'])
                averages.update(sample['averages'])
            raw=[]
            for key,(metadata,units) in observed.items():
                k=len(units)
                rr=tuple(scaled(x,D) for x in regrets[key]) if key in regrets else (0,)*k
                aa=tuple(scaled(x,Q) for x in averages[key]) if key in averages else (0,)*k
                roles=sum(1<<t for t in (0,1) if key in samples[t]['observed'])
                need(sum(u*x for u,x in zip(units,rr))==0 and (not any(aa) or aa==units),
                     'split reference exact role centering')
                raw.append((*metadata,roles,units,rr,aa))
                prior_r,prior_a=self.numeric.get(key,((0,)*k,(0,)*k))
                self.meter._reserve((704,704,1408,1408,1408,1408,704,704)*4,'direct state/allocator reservation')
                self.meter.charge('state_and_allocator',64*k+64*k*k)
                r=tuple(x+(y<<260) for x,y in zip(prior_r,rr))
                a=tuple(x+(y<<312) for x,y in zip(prior_a,aa))
                need(all(abs(x).bit_length()<=632 for x in r) and all(x.bit_length()<=367 for x in a),
                     'split reference bounded four-epoch carriers')
                if any(r) or any(a):
                    self.numeric[key]=(r,a)
                else:
                    need(key not in self.numeric,'split reference impossible retained cancellation')
                if any(rr):
                    self.policy[key]=allocate(r)
            counts=tuple(sum(x['counts'][i] for x in samples) for i in range(7))
            need(all(x<=cap for x,cap in zip(counts,(367,327,41,127,204,76,129))) and len(raw)<=ROWS_PER_WORLD and
                 sum(x[4] for x in raw)<=SLOTS_PER_WORLD,'split reference complete menu-weighted epoch geometry')
            self.records.append({'world':world,'samples':samples,'raw':tuple(raw),'counts':counts,
                'numeric':MappingProxyType(dict(self.numeric)),'policy':MappingProxyType(dict(self.policy)),
                'peak_bits':max(s['peak_bits'] for s in samples)})
        source_work=1024+(1+self.blocks)*2048+self.ticket_count*16
        need(source_work<=self.admission['seeded_work'] and len(self.numeric)<=812 and
             sum(len(r) for r,_ in self.numeric.values())<=2184,'split reference complete source and Store census')
        return self.records


def retained(record,transport):
    return {public:(*record['numeric'][key],record['policy'].get(key,uniform(k)))
            for public,(key,_,k) in transport.items() if key in record['numeric']}


def compare(profile,seed,start,image):
    need(type(start) is int and 0<=start<=MAX_START,'split reference four-epoch start domain')
    whole=Segment(profile,seed,start,loaded=False)
    whole.run()
    resumed=Segment(profile,seed,start+2,loaded=True)
    resumed.restore(image)
    baseline=retained(whole.records[1],whole.transport)
    retained_input={key:(*values,resumed.policy[identity]) for key,(identity,_,_k) in resumed.transport.items()
                    for values in (resumed.numeric[identity],)}
    need(baseline==retained_input,'split reference four-epoch prefix matches saved native image')
    resumed.run()
    coordinates=0
    policies=[]
    for direct,split in zip(whole.records[2:],resumed.records):
        for key in ('world','raw','counts','peak_bits','samples'):
            need(direct[key]==split[key],'split reference exact continued world, route and updates')
        numeric=retained(direct,whole.transport)
        need(numeric==retained(split,resumed.transport),'split reference exact split and one-shot saved policies')
        coordinates+=sum(3*x[4] for x in direct['raw'])+sum(3*len(x[0]) for x in numeric.values())+2
        world=direct['world']
        policies.append({'world':(world.private_ticket,world.board_rank),'roots':tuple(x['root'] for x in direct['samples']),
                         'raw_updates':direct['raw'],'decisions':tuple(x['choices'] for x in direct['samples']),
                         'image':tuple((key,values) for key,values in sorted(numeric.items()))})
    return {'whole_complete':whole.admission['complete'],'resumed_complete':resumed.admission['complete'],
            'whole_actual':whole.meter.receipt(),'resumed_actual':resumed.meter.receipt(),
            'load_receipt':resumed.load_receipt,'continued_numeric_coordinates':coordinates,
            'final_rows':len(whole.numeric),'final_slots':sum(len(r) for r,_ in whole.numeric.values()),
            'native_calls':0,'quality_gate':None},policies
