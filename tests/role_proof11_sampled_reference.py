"""Independent sparse sampled role oracle for the explicit eleven-card physical domain.

Only the independent verifier enumerates concrete board worlds. The native
trainer must sample one jointly conditioned world and keep the same exact
four-street information history, reach, payoff and Q52 updates.
"""
from collections import Counter
from fractions import Fraction
from hashlib import blake2b,sha256
from itertools import combinations,permutations
from math import comb
from types import FunctionType,SimpleNamespace
import json
import struct

from scripts.matrix_free_certificate_budget import Budget
from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import PROOF9,card_name,proof_ranges
from tests.virtual_betting_template_reference import build_reference_template
from tests.virtual_frozen_update_reference import _template_case,scaled_proof9_ranges
from tests.virtual_dyadic_training_reference import World,Fixture
from tests.virtual_frozen_value_reference import _reveal_token
from tests.role_checkpoint_split_reference import PER_WORLD_BITS
from tests.role_proof9_quality_reference import Reference,SEEDS,TARGET
from tests.role_proof9_five_worlds_wire_reference import TraceReference
from tests.role_proof9_budget32_reference import forecast as budget_forecast
from tests.role_checkpoint_continuous_reference import stage
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_proof9_cold_append_reference import AppendModel
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_role_walk_reference import Q,D,need

DECK=tuple(sorted((*PROOF9,0,1)))
DOMAIN=3
EPOCHS=32
RUNOUTS=comb(7,3)*4*3
NORMALIZER=29
WORLDS=3*RUNOUTS
CHANCE_DENOMINATOR=NORMALIZER*RUNOUTS
OCCURRENCES=1105
QUALITY_BITS=832
DEPTH=15
ROWS=380172
SLOTS=892910
# A phase is one complete independent whole-game scalar calculation: profile,
# SB legal BR, or BB legal BR. It does not split the solver into street games.
BASE_SOURCE_WORK=43000000
RANK_CANDIDATES=2*WORLDS*comb(7,5)
SOURCE_WORK=BASE_SOURCE_WORK+2048*RANK_CANDIDATES+4096*WORLDS
SOURCE_BITS=1000000000+4096*RANK_CANDIDATES+4096*WORLDS
SOURCE_ENTRIES=600000+64*WORLDS

def digest(b):return sha256(b).hexdigest()

def block(seed,epoch,purpose,index):
    need(seed in SEEDS and 0<=epoch<EPOCHS and purpose in (0,1,2,3) and 0<=index<26,
         'proof11 independent seeded address')
    address=bytes((DOMAIN,purpose,0,0))+epoch.to_bytes(8,'little')+index.to_bytes(4,'little')
    return struct.unpack('<8Q',blake2b(address,key=seed,person=b'OPL-role-bits-v1').digest())

def ticket(seed,epoch,purpose,bound,observe):
    need((purpose,bound) in ((0,NORMALIZER),(1,RUNOUTS)),'proof11 independent chance ticket domain')
    width=(bound-1).bit_length()
    for index in range(8):
        observe()
        for word in block(seed,epoch,purpose,index):
            result=word%(1<<width)
            if result<bound:return result
    raise ValueError('proof11 independent chance ticket rejection exhausted')

def resource_forecast():
    # Literal verifier cost only. No production cache or stored dense policy.
    # Charge each best-five candidate and complete physical-world construction.
    # Each quality phase below visits each world/occurrence at most once,
    # with one extra allowance for leaf sums and sparse authenticated keys.
    visits=WORLDS*OCCURRENCES
    phase_work=64*visits+4*ROWS+4*SLOTS
    phase_bits=8*visits*QUALITY_BITS+12*ROWS*704
    # The sparse state is at most the epoch geometry, independent of the
    # eventual hard native quota. Do not use observed visits as admission.
    sparse_bound=EPOCHS*203
    sparse_entries=1024*(sparse_bound+1)
    train_work=EPOCHS*500000
    train_bits=EPOCHS*PER_WORLD_BITS
    seed_work=1024+EPOCHS*(33*2048+129*16)
    wire_cap=EPOCHS*(432+48*203+72*546+64*129+32)+1024*(sparse_bound+1)
    train={'work':SOURCE_WORK+train_work+seed_work+16*wire_cap,
           'created_bits':SOURCE_BITS+train_bits+8*wire_cap,
           'entries':SOURCE_ENTRIES+sparse_entries+131072}
    # Charge the complete input/source closure separately for each scalar
    # phase.  No three-phase composed reference cap is asserted.
    quality={'work':SOURCE_WORK+phase_work+16*1024*(sparse_bound+1),
             'created_bits':SOURCE_BITS+phase_bits+8*1024*(sparse_bound+1),
             'entries':SOURCE_ENTRIES+sparse_entries+131072,'world_occurrence_visits':visits,
             'integer_bits':QUALITY_BITS}
    caps={'work':500000000,'created_bits':16000000000,'entries':8000000}
    # Entry accounting uses sparse row descriptors and not a dense grid.
    need(all(train[k]<=v and quality[k]<=v for k,v in caps.items()),'proof11 independent unchanged reference phase caps')
    return {'source_work':SOURCE_WORK,'source_created_bits':SOURCE_BITS,'source_entries':SOURCE_ENTRIES,
            'rank_five_candidates':RANK_CANDIDATES,'training':train,'quality_per_scalar_phase':quality,
            'caps':caps,'quality_phases_per_policy':3,'quality_native_claim':False}

class Fixture11:
    terminal=Fixture.terminal
    def __init__(self):
        resource_forecast()
        self.deck=DECK
        self.template=build_reference_template(_template_case());self.nodes=self.template.nodes
        need(len(self.nodes)==388 and len(self.deck)==11,'proof11 exact shared source/deck')
        self.paths=[(self.template.root,None,None,0,None)]
        for pos,(node_id,_,_,street,_) in enumerate(self.paths):
            node=self.nodes[node_id];need(node.street==street,'proof11 literal street')
            for a,edge in enumerate(node.edges):
                need(len(self.paths)<OCCURRENCES,'proof11 exact occurrence cap')
                self.paths.append((edge.child,pos,edge.token,node.state.board_length if node.phase=='reveal' else street,a))
        need(len(self.paths)==OCCURRENCES,'proof11 exact occurrence census')
        self.stakes={i:min(Fraction.from_float(float(x)) for x in n.state.state.committed)
            for i,n in enumerate(self.nodes) if n.phase in ('fold','showdown')}
        ranges=scaled_proof9_ranges()
        self.holdings=tuple(tuple(h for h,_ in side) for side in ranges)
        pairs=[(i,j,h0,h1,w0*w1) for i,(h0,w0) in enumerate(ranges[0])
               for j,(h1,w1) in enumerate(ranges[1]) if set(h0).isdisjoint(h1)]
        normal=sum(x[-1] for x in pairs)
        self.pairs=[];worlds=[];rank_census=Counter();prefixes={}
        for i,j,h0,h1,w in pairs:
            weight=Fraction(w,normal)*NORMALIZER
            need(weight.denominator==1,'proof11 exact private ticket mass')
            left=tuple(c for c in self.deck if c not in (*h0,*h1))
            need(len(left)==7,'proof11 four private blockers')
            offset=len(worlds);self.pairs.append((int(weight),offset,(i,j)))
            for flop in combinations(left,3):
                for turn,river in permutations((c for c in left if c not in flop),2):
                    board=(*flop,turn,river)
                    ranks=[independent_rank(tuple(card_name(c) for c in (*h,*board))) for h in (h0,h1)]
                    sign=(ranks[0]>ranks[1])-(ranks[0]<ranks[1])
                    worlds.append(World((i,j),board,Fraction(int(weight),CHANCE_DENOMINATOR),sign))
                    rank_census[sign]+=1
                    for actor,hold in ((0,i),(1,j)):
                        for street in (0,3,4,5):prefixes.setdefault((actor,hold,street),set()).add(board[:street])
            need(len(worlds)-offset==RUNOUTS,'proof11 complete ordered board rank')
        self.worlds=tuple(worlds)
        need(tuple(w for w,_,_ in self.pairs)==(3,8,18) and len(worlds)==WORLDS and
             sum(w.mass for w in worlds)==1 and set(rank_census)=={-1,0,1},'proof11 exact weighted physical support')
        self.support=prefixes
        rows=slots=0
        source=Counter()
        for node_id,_,_,street,_ in self.paths:
            node=self.nodes[node_id]
            if node.phase=='decision':
                actor=node.state.player;k=len(node.edges)
                count=sum(len(prefixes[actor,h,street]) for h in (0,1))
                rows+=count;slots+=count*k;source[street,actor,k]+=1
        need((rows,slots)==(ROWS,SLOTS),'proof11 independent full information row/slot census')
        self.census={'deck':list(DECK),'runouts_per_compatible_pair':RUNOUTS,'joint_worlds':WORLDS,'normalizer':NORMALIZER,
            'chance_denominator':CHANCE_DENOMINATOR,'private_pairs':[[w,list(h)] for w,_,h in self.pairs],
            'showdown_counts':{str(k):v for k,v in sorted(rank_census.items())},
            'prefix_support':[[*k,len(v)] for k,v in sorted(prefixes.items())],
            'source_menu_occurrences':[[*k,v] for k,v in sorted(source.items())],
            'full_information_rows':rows,'full_action_slots':slots}
    def compact_key(self,ordinal,actor,holding):
        need(type(ordinal) is int and 0<=ordinal<1<<64 and actor in (0,1) and holding in (0,1),
             'proof11 full key scalar')
        occurrence,length=ordinal>>33,(ordinal>>30)&7
        need(occurrence<len(self.paths) and length in (0,3,4,5) and
             ordinal&(((1<<30)-1)^((1<<(6*length))-1))==0,'proof11 exact visible ordinal')
        board=tuple((ordinal>>(6*i))&63 for i in range(length))
        node_id,_,_,street,_=self.paths[occurrence];node=self.nodes[node_id]
        need(street==length and node.phase=='decision' and node.state.player==actor and
             board in self.support[actor,holding,length],'proof11 legal visible physical key')
        tokens=[]
        while occurrence:
            _,parent,token,visible,_=self.paths[occurrence]
            tokens.append(token if token is not None else _reveal_token(board,visible));occurrence=parent
        return (actor,holding,tuple(reversed(tokens))),node_id,len(node.edges)

class Trace11(TraceReference):
    def __init__(self,seed,fixture):
        need(seed in SEEDS,'proof11 closed seed suite')
        self.seed=seed;self.fixture=fixture
        self.nodes=fixture.nodes;self.paths=[x[0] for x in fixture.paths]
        self.children={(parent,action):i for i,(_,parent,_,_,action) in enumerate(fixture.paths) if parent is not None}
        self.stakes=fixture.stakes;self.transport={};self.numeric={};self.policy={};self.rule='first'
        self.seed_blocks=0;self.seed_action_words=0
        self.meter=Budget({'work':EPOCHS*500000,'entries':600000,'created_bits':EPOCHS*PER_WORLD_BITS,'integer_bits':4096})
    def sample(self,epoch):
        private=ticket(self.seed,epoch,0,NORMALIZER,self.observe_seed_block)
        board=ticket(self.seed,epoch,1,RUNOUTS,self.observe_seed_block)
        remaining=private
        for mass,offset,indices in self.fixture.pairs:
            if remaining<mass:
                chosen=self.fixture.worlds[offset+board]
                need(chosen.holdings==indices,'proof11 independent selected pair identity')
                self.latest_world=SimpleNamespace(private_ticket=private,board_rank=board,holding_indices=chosen.holdings,
                    holdings=tuple(self.fixture.holdings[s][h] for s,h in enumerate(chosen.holdings)),
                    board=chosen.board,showdown_sign=chosen.sign)
                self.latest_samples=[];return self.latest_world
            remaining-=mass
        raise ValueError('proof11 independent private ticket outside support')
    def transcript(self,world,target,epoch,frozen):
        # Same literal Fraction route and update; supply the disjoint address
        # namespace, not a production ticket generator.
        literal=Reference.transcript
        result=FunctionType(literal.__code__,{**literal.__globals__,'block':block})(self,world,target,epoch,frozen)
        self.latest_samples.append(result);return result

def policy_image(state):
    rows=[]
    for key,(desc,r,a,units) in sorted(state.items()):
        need(key==desc[:3] and tuple(units)==allocate(r),'proof11 independent exact final Q52 matching')
        rows.append([list(key),desc[3],list(r),list(a),list(units),list(allocate(a))])
    return (json.dumps({'epoch':EPOCHS,'schema':'proof11-role-sparse-policy-v1','implicit_default':'uniform-Q52','rows':rows},
                       separators=(',',':'))+'\n').encode()

def trajectory(seed,fixture):
    ref=Trace11(seed,fixture);seen={};owned={};append=AppendModel();records=[]
    totals=dict(encounters=0,rows=0,slots=0,quantized=0);first_over=None
    quota=budget_forecast()['quotas']
    for i in range(EPOCHS):
        raw,summary=ref.step_wire(i);before=owned.copy()
        nr,ns,counts,_,_,quantized,_=stage(raw,seen,owned)
        append.transition(i+1,world_shapes(raw),before,owned)
        visit=dict(encounters=sum(counts[4]),rows=nr,slots=ns,quantized=quantized)
        for k,v in visit.items():totals[k]+=v
        excess=[k for k,v in totals.items() if v>quota[k]]
        if first_over is None and excess:first_over={'epoch':i+1,'excess':excess,'totals':totals.copy()}
        records.append({'summary':summary,'visits':visit,'raw_sha256':digest(raw),'writes':append.epochs[-1]['writes']})
    need(owned==ref.final_state(),'proof11 exact independent literal/integer stage state')
    for desc,r,a,units in owned.values():
        key,source,k=fixture.compact_key(desc[2],desc[0],desc[1])
        need(source==desc[3] and k==desc[4] and key in ref.numeric and all(abs(x)<=16*EPOCHS*D for x in r) and
             sum(a)<=EPOCHS*Q,'proof11 independently legal complete retained state')
    policy=policy_image(owned)
    return {'totals':totals,'first_quota_excess':first_over,'native_quota_fits':first_over is None,
            'epochs':records,'final_rows':len(owned),'final_slots':sum(x[0][4] for x in owned.values()),
            'policy_sha256':digest(policy),'append_sha256':digest(bytes(append.raw)),
            'append_bytes':len(append.raw)},policy
