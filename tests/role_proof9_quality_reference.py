"""Independent seeded sampled-role quality on the existing nine-card game."""
from fractions import Fraction
from hashlib import blake2b
from types import FunctionType, MappingProxyType, SimpleNamespace
import struct

from scripts.matrix_free_certificate_budget import Budget
from tests.opponent_role_epoch_reference import allocate, uniform
from tests.role_checkpoint_split_reference import PER_WORLD_BITS
from tests.virtual_dyadic_training_reference import Fixture
from tests.virtual_role_walk_reference import Context, D, Q, need, scaled
from tests.virtual_frozen_value_reference import _reveal_token

# The same independently defined finite game and 0.1 BB threshold as Q32.
# Reserve exactly these milestones; record every case, including target misses.
CHECKPOINTS=(0,5,32)
SEEDS=(bytes(32),bytes(range(32)),bytes([255])*32)
TARGET=Fraction(1,10)
DOMAIN=2
WORLDS=60
OCCURRENCES=1105
ROWS=24420
SLOTS=58164
DEPTH=15
QUALITY_BITS=832


def forecast():
    # Every sample traverses the fixed public source. The complete quality
    # evaluator visits each of the 60 concrete worlds at most once per source
    # occurrence for the profile, plus once for each player's legal BR.
    # Both players' own-holding groups are disjoint; action recursion follows
    # distinct literal paths, and chance grouping partitions each world.
    per_visit_ops=64
    # Integer profile and BR traversal uses one common denominator 2*580*Q^15.
    # Path weights are unnormalized products of integer grid units. The
    # numerator and intermediate sums are below 832 bits even with 60 worlds.
    quality_visits=3*WORLDS*OCCURRENCES
    quality_work=quality_visits*per_visit_ops+4*SLOTS
    quality_bits=quality_visits*8*QUALITY_BITS+12*SLOTS*704
    training_work=CHECKPOINTS[-1]*500000
    training_bits=CHECKPOINTS[-1]*PER_WORLD_BITS
    # Each chance draw can use eight blocks; the two target streams consume
    # at most 129 words, or 17 blocks in total. Charge the seed source apart
    # from the literal Fraction arithmetic and retain its actual counts.
    seed_work=1024+CHECKPOINTS[-1]*(33*2048+129*16)
    # Compact JSON rows contain <=4 signed 374-bit regrets, <=4 58-bit
    # averages, 8 Q52 units and a fixed descriptor, bounded at 1,024 bytes.
    policy_wire=sum(1024*(epoch*203+1) for epoch in CHECKPOINTS)
    report_wire=1<<17
    wire_work=16*(policy_wire+report_wire)
    # A fresh owner per seed, with one finite-game oracle, reference transcript
    # and one dense quality expansion at each checkpoint. The counters below
    # are complete per-seed reservations and are checked before construction.
    result={
        'source_work':43000000,'source_created_bits':1000000000,
        'training_work':training_work,'training_created_bits':training_bits,
        'seed_work':seed_work,'policy_wire_bytes':policy_wire,'report_wire_bytes':report_wire,'wire_work':wire_work,
        'quality_visits_per_checkpoint':quality_visits,
        'quality_work_per_checkpoint':quality_work,'quality_created_bits_per_checkpoint':quality_bits,
        'complete_work':43000000+training_work+seed_work+2*len(CHECKPOINTS)*quality_work+wire_work,
        'complete_created_bits':1000000000+training_bits+2*len(CHECKPOINTS)*quality_bits+8*(policy_wire+report_wire),
        'logical_entries':600000+1024*(CHECKPOINTS[-1]*203+1)+report_wire,'integer_bits':4096,
    }
    need(result['complete_work']<=500000000 and result['complete_created_bits']<=16000000000 and
         result['logical_entries']<=8000000,'proof9 role complete unchanged reference ceilings')
    return result


def block(seed,epoch,purpose,index):
    need(type(seed) is bytes and len(seed)==32 and 0<=epoch<32 and purpose in (0,1,2,3) and 0<=index<26,
         'proof9 role seeded address')
    address=bytes((DOMAIN,purpose,0,0))+epoch.to_bytes(8,'little')+index.to_bytes(4,'little')
    return struct.unpack('<8Q',blake2b(address,key=seed,person=b'OPL-role-bits-v1').digest())


def ticket(seed,epoch,purpose,bound,observe):
    width=(bound-1).bit_length()
    for index in range(8):
        observe()
        for value in block(seed,epoch,purpose,index):
            result=value% (1<<width)
            if result<bound:
                return result
    raise ValueError('proof9 role seeded chance rejection exhausted')


class Reference:
    def __init__(self,seed):
        need(seed in SEEDS,'proof9 role closed seed suite')
        self.forecast=forecast()
        self.seed=seed
        self.fixture=Fixture()
        f=self.fixture
        need(len(f.worlds)==WORLDS and len(f.paths)==OCCURRENCES and len(f.menus)==ROWS and
             sum(map(len,f.menus.values()))==SLOTS,'proof9 role independent physical and menu census')
        self.nodes=f.nodes
        self.paths=[item[0] for item in f.paths]
        self.children={(parent,action):i for i,(_,parent,_,_,action) in enumerate(f.paths) if parent is not None}
        self.stakes=f.stakes
        self.transport={}
        self.numeric={}
        self.policy={}
        self.rule='first'
        self.seed_blocks=0
        self.seed_action_words=0
        self.meter=Budget({'work':CHECKPOINTS[-1]*500000,'entries':600000,
                           'created_bits':CHECKPOINTS[-1]*PER_WORLD_BITS,'integer_bits':4096})
        # The fixture's concrete world table belongs to the literal oracle.
        # The candidate trains one world at a time and never uses this table.
        self.pairs=[]
        for offset in range(0,WORLDS,20):
            first=f.worlds[offset]
            mass=first.mass*580
            need(mass.denominator==1 and all(w.holdings==first.holdings and w.mass==first.mass
                 for w in f.worlds[offset:offset+20]),'proof9 role exact private ticket masses')
            self.pairs.append((int(mass),offset))
        need(tuple(m for m,_ in self.pairs)==(3,8,18),'proof9 role compatible weighted pair law')

    def sample(self,epoch):
        private=ticket(self.seed,epoch,0,29,self.observe_seed_block)
        board=ticket(self.seed,epoch,1,20,self.observe_seed_block)
        remaining=private
        for mass,offset in self.pairs:
            if remaining<mass:
                selected=self.fixture.worlds[offset+board]
                return SimpleNamespace(private_ticket=private,board_rank=board,
                    holding_indices=selected.holdings,board=selected.board,showdown_sign=selected.sign)
            remaining-=mass
        raise ValueError('proof9 role private ticket outside support')

    def observe_seed_block(self):
        self.seed_blocks+=1
        need(self.seed_blocks<=33*CHECKPOINTS[-1],'proof9 role bounded seed blocks')

    def transcript(self,world,target,epoch,frozen):
        literal=Context.transcript
        latest=-1
        lanes=()
        def next_ticket(rule,index):
            nonlocal latest,lanes
            need(rule=='first' and 0<=index<129,'proof9 role bounded opponent draws')
            requested=index//8
            if requested!=latest:
                need(requested==latest+1,'proof9 role consecutive seeded block')
                latest=requested
                self.observe_seed_block()
                lanes=block(self.seed,epoch,2+target,requested)
            self.seed_action_words+=1
            return lanes[index%8]%Q
        return FunctionType(literal.__code__,{**literal.__globals__,'ticket':next_ticket})(self,world,target,frozen)

    def step(self,epoch):
        initial_blocks,initial_words=self.seed_blocks,self.seed_action_words
        world=self.sample(epoch)
        frozen=MappingProxyType(self.policy.copy())
        samples=tuple(self.transcript(world,t,epoch,frozen) for t in (0,1))
        observed={}
        for sample in samples:
            for key,value in sample['observed'].items():
                need(key not in observed or observed[key]==value,'proof9 role same frozen row in both traversals')
                observed[key]=value
        raw=[]
        for key,(meta,units) in observed.items():
            target=meta[0]; k=meta[4]
            rr=tuple(scaled(x,D) for x in samples[target]['regrets'].get(key,())) or (0,)*k
            aa=tuple(scaled(x,Q) for x in samples[1-target]['averages'].get(key,())) or (0,)*k
            need(sum(x*u for x,u in zip(rr,units))==0 and (not any(aa) or aa==units),
                 'proof9 role exact centered raw updates and frozen average')
            r,a=self.numeric.get(key,((0,)*k,(0,)*k))
            self.meter.charge('proof9_role_state',64*k+64*k*k)
            self.meter._reserve((704,704,1408,1408,1408,1408,704,704)*4,'proof9 role state consolidation')
            r=tuple(x+y for x,y in zip(r,rr));a=tuple(x+y for x,y in zip(a,aa))
            need(all(abs(x)<=(epoch+1)*16*D for x in r) and sum(a)<=(epoch+1)*Q,
                 'proof9 role exact cumulative numeric width')
            if any(r) or any(a):
                self.numeric[key]=r,a
            else:
                need(key not in self.numeric,'proof9 role nonzero state cancellation')
            if any(rr):
                self.policy[key]=allocate(r)
            raw.append((meta,units,rr,aa))
        need(len(raw)<=203 and sum(x[0][4] for x in raw)<=546 and len(self.numeric)<=ROWS,
             'proof9 role fixed source and sparse retained census')
        need(self.seed_blocks-initial_blocks<=33 and self.seed_action_words-initial_words<=129,
             'proof9 role per-world seed receipt')
        return {'epoch':epoch+1,'private_ticket':world.private_ticket,'board_rank':world.board_rank,
                'roots':[s['root'] for s in samples],'rows':len(raw),'slots':sum(x[0][4] for x in raw),
                'seed_blocks':self.seed_blocks-initial_blocks,'action_words':self.seed_action_words-initial_words}

    def grid(self,average):
        f=self.fixture
        result={}
        for key,menu in f.menus.items():
            k=len(menu)
            if average:
                result[key]=allocate(self.numeric.get(key,((0,)*k,(0,)*k))[1])
            else:
                result[key]=self.policy.get(key,uniform(k))
        return result

    def snapshot(self,epoch):
        # The existing fixture's independent exact response chooses by own
        # holding and visible history after summing indistinguishable worlds.
        # Its two grids include every legal row, using exact uniform defaults.
        reports={}
        for label,average in (('current',False),('average',True)):
            grid=self.grid(average)
            quality,receipt=integer_quality(self.fixture,grid)
            exploitability=quality['exploitability']
            reports[label]={'exploitability':str(exploitability),'exploitability_bb':float(exploitability),
                'passed_target':exploitability<=TARGET,'profile_sb':str(quality['profile_sb']),
                'best_responses':[str(x) for x in quality['best_responses']],'quality_receipt':receipt}
        return {'epoch':epoch,'retained_rows':len(self.numeric),'retained_slots':sum(len(v[0]) for v in self.numeric.values()),
             'regret_family_slots':sum(len(r) for r,a in self.numeric.values() if any(r)),
             'average_family_slots':sum(len(a) for r,a in self.numeric.values() if any(a)),
             'quality':reports}


def integer_quality(fixture,grid):
    """Exact, fixed-denominator profile and visible-information best responses."""
    need(grid.keys()==fixture.menus.keys(),'proof9 role complete independent grid')
    for key,units in grid.items():
        need(len(units)==len(fixture.menus[key]) and all(type(x) is int and 0<=x<=Q for x in units) and
             sum(units)==Q,'proof9 role quality policy partition')
    denominator=2*580*(Q**DEPTH)
    values=[(w,int(w.mass*580)) for w in fixture.worlds]
    need(sum(m for _,m in values)==580 and all(Fraction(m,580)==w.mass for w,m in values),
         'proof9 role quality exact physical chance mass')
    bound=3*WORLDS*OCCURRENCES
    visits=0
    max_bits=0

    def checked(value):
        nonlocal max_bits
        max_bits=max(max_bits,abs(value).bit_length())
        need(max_bits<=QUALITY_BITS,'proof9 role integer quality width')
        return value

    def visit(node_id,history,group,target,used):
        nonlocal visits
        visits+=len(group)
        need(visits<=bound and used<=DEPTH,'proof9 role quality complete path and visit bound')
        if not group:return 0
        node=fixture.nodes[node_id]
        if node.phase in ('fold','showdown'):
            total=0
            for world,mass in group:
                payoff=2*fixture.terminal(node_id,world)*(1 if target!=1 else -1)
                need(payoff.denominator==1 and abs(payoff)<=16,'proof9 role quality whole-hand payoff')
                total=checked(total+checked(mass*int(payoff)))
            return checked(total<<(52*(DEPTH-used)))
        if node.phase=='reveal':
            groups={}
            for world,mass in group:
                key=_reveal_token(world.board,node.state.board_length)
                groups.setdefault(key,[]).append((world,mass))
            return checked(sum(visit(node.edges[0].child,(*history,token),part,target,used)
                               for token,part in groups.items()))
        actor=node.state.player
        if actor==target:
            # Target own holding is fixed from the root. Grouped worlds
            # differ only in hidden information at this visible decision.
            return max(visit(edge.child,(*history,edge.token),group,target,used) for edge in node.edges)
        need(used<DEPTH,'proof9 role quality grid factor depth')
        total=0
        for i,edge in enumerate(node.edges):
            part=[]
            for world,mass in group:
                units=grid[actor,world.holdings[actor],history][i]
                if units:
                    part.append((world,checked(mass*units)))
            total=checked(total+visit(edge.child,(*history,edge.token),part,target,used+1))
        return total

    sb=Fraction(visit(fixture.template.root,(),values,None,0),denominator)
    br=tuple(Fraction(sum(visit(fixture.template.root,(),[(w,m) for w,m in values if w.holdings[t]==h],t,0)
                          for h in (0,1)),denominator) for t in (0,1))
    gains=br[0]-sb,br[1]+sb
    need(min(gains)>=0,'proof9 role nonnegative legal best-response gain')
    return {'profile_sb':sb,'profile_bb':-sb,'best_responses':br,'gains':gains,'exploitability':sum(gains)/2}, {
        'world_occurrence_visits':visits,'visit_bound':bound,'largest_integer_bits':max_bits,'integer_bits_bound':QUALITY_BITS}
