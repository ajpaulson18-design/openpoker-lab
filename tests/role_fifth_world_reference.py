"""Independent Fraction continuation from a verified four-world image."""
from types import FunctionType, MappingProxyType
import struct

from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import allocate, uniform
from tests.role_checkpoint_continuous_reference import cells, take_world
from tests.role_checkpoint_split_reference import HANDS, PER_WORLD_BITS, Segment
from tests.role_seeded_checkpoint_reference import chance_reference
from tests.virtual_role_walk_reference import Context, D, INPUT, LIMITS, OUTPUT, Q, SAMPLE, SUMMARY, need, plan, scaled
from tests.virtual_role_walk_wire_reference import Reader, raw_work

MAX_START = (1<<64)-6
ROWS = 203
SLOTS = 546
TICKETS = 129
WORLD_BYTES = 432+48*ROWS+72*SLOTS+64*TICKETS+32
IMAGE_BYTES = 56+40*4*ROWS+64*4*SLOTS
FINAL_BYTES = 56+40*5*ROWS+64*5*SLOTS
MAX_SUFFIX_BYTES = WORLD_BYTES+FINAL_BYTES
IMPORT_WORK = 1024+32*1105+1152*4*ROWS+256*4*SLOTS
IMPORT_BITS = 1024+4096*4*ROWS+8*704*4*SLOTS
IMPORT_ENTRIES = 4096+4*4*SLOTS
SEED_WORK = 1024+(1+16+17)*2048+16*TICKETS


def resources(profile):
    base = plan(profile,((0,0),(0,0)),'first')['complete']
    difference = IMAGE_BYTES+MAX_SUFFIX_BYTES+72+SUMMARY-(OUTPUT+INPUT+SUMMARY)
    reserve = {
        'work':SAMPLE['work']+IMPORT_WORK,
        'entries':SAMPLE['entries']+IMPORT_ENTRIES,
        'created_bits':PER_WORLD_BITS+IMPORT_BITS,
        'integer_bits':4096,
    }
    complete = {
        'work':base['work']-SAMPLE['work']+reserve['work']+SEED_WORK+16*difference,
        'entries':base['entries']-SAMPLE['entries']+reserve['entries']+2*difference,
        'created_bits':base['created_bits']-SAMPLE['created_bits']+reserve['created_bits']+16*difference,
        'integer_bits':4096,
    }
    need(all(complete[key]<=LIMITS[key] for key in LIMITS), 'fifth reference unchanged complete caps')
    return {'complete':complete,'one_world_and_import':reserve,'import_work':IMPORT_WORK,'ticket_work':SEED_WORK}


def fourth_image(wire):
    reader = Reader(wire,404088)
    reader.magic(b'OPLRTE01')
    reader.words(24)
    for i in range(1,5):
        take_world(reader,i)
    before = reader.at
    cells(reader,4)
    return wire[before:reader.at]


class FifthReference(Context):
    transcript = Segment.transcript

    def __init__(self,profile,seed,start):
        need(type(start) is int and 0<=start<=MAX_START and type(seed) is bytes and len(seed)==32 and
             type(profile) is int and profile in (0,1), 'fifth reference closed request domain')
        self.seed,self.start = seed,start+4
        admitted = resources(profile)
        selected,blocks = chance_reference(seed,profile,self.start)
        self.blocks,self.ticket_count = sum(blocks),0
        selectors = (selected,)
        literal = Context.__init__

        def preflight(p,s,rule,limits):
            need((p,s,rule,limits)==(profile,selectors,'first',None),'fifth reference exact initialization binding')
            return admitted

        environment = {**literal.__globals__,'plan':preflight,'SAMPLE':admitted['one_world_and_import']}
        FunctionType(literal.__code__,environment)(self,profile,selectors,'first',None)

    def load(self,image):
        need(not self.numeric and type(image) is bytes and len(image)<=IMAGE_BYTES,'fifth reference fresh bounded T4 image')
        self.meter.charge('frozen_root_parent_directory',1024+32*1105)
        parent = {i:(p,a) for (p,a),i in self.children.items()}
        reader = Reader(image,IMAGE_BYTES)
        imported = cells(reader,4)
        reader.end()
        for key,(meta,r,a,u) in imported.items():
            actor,holding,ordinal,source,k = meta
            self.meter.charge('frozen_fourth_image_visits',1152+256*k)
            self.meter._reserve((4096,*(704,)*8*k),'frozen fourth image typed values')
            path,visible = ordinal>>33,(ordinal>>30)&7
            need(actor<2 and holding<1326 and path<len(self.paths) and visible in (0,3,4,5) and
                 (ordinal&((1<<30)-1))>>(6*visible)==0,'fifth reference restored key extent')
            cards = tuple((ordinal>>(6*i))&63 for i in range(visible))
            node = self.nodes[self.paths[path]]
            need(all(x<52 for x in cards) and len(set(cards))==visible and tuple(sorted(cards[:3]))==cards[:3] and
                 not set(cards)&set(HANDS[holding]) and self.paths[path]==source and node.phase=='decision' and
                 node.state.player==actor and node.street==visible and len(node.edges)==k,
                 'fifth reference restored holding, visible cards, actor and complete menu')
            chain = []
            while path:
                need(path in parent and len(chain)<15,'fifth reference bounded ordered history')
                path,action = parent[path]
                chain.append((path,action))
            history, revealed = [],0
            for path,action in reversed(chain):
                current = self.nodes[self.paths[path]]
                if current.phase=='reveal':
                    stop = current.state.board_length
                    need((revealed,stop) in ((0,3),(3,4),(4,5)) and stop<=visible,
                         'fifth reference restored ordered public reveal')
                    history.append({3:'flop@',4:'turn@',5:'river@'}[stop]+''.join(map(card_name,cards[revealed:stop])))
                    revealed = stop
                else:
                    need(current.phase=='decision','fifth reference restored ordered betting action')
                    history.append(current.edges[action].token)
            identity = actor,holding,tuple(history)
            need(revealed==visible and identity not in self.numeric and
                 any(x!=0 for x in (*r,*a)) and all(abs(x)<=64*D for x in r) and
                 sum(a)%Q==0 and sum(a)<=4*Q and u==allocate(r),'fifth reference exact frozen compact policy')
            self.transport[key] = identity,source,k
            self.numeric[identity] = tuple(x<<260 for x in r),tuple(x<<312 for x in a)
            self.policy[identity] = u

    def advance(self):
        need(bool(self.numeric) and not self.records,'fifth reference single continuation from retained state')
        world = self.law.decode(*self.selectors[0])
        frozen = MappingProxyType(self.policy.copy())
        samples = tuple(self.transcript(world,target,frozen) for target in (0,1))
        observed, raw = {}, []
        for sample in samples:
            for key,entry in sample['observed'].items():
                need(key not in observed or observed[key]==entry,'fifth reference same frozen policy for both roles')
                observed[key] = entry
        for key,(metadata,units) in observed.items():
            actor = metadata[0]
            k = len(units)
            rr = tuple(scaled(x,D) for x in samples[actor]['regrets'].get(key,())) or (0,)*k
            aa = tuple(scaled(x,Q) for x in samples[1-actor]['averages'].get(key,())) or (0,)*k
            role = sum(1<<t for t in (0,1) if key in samples[t]['observed'])
            need(sum(u*r for u,r in zip(units,rr))==0 and (not any(aa) or aa==units),'fifth reference exact raw role update')
            raw.append((*metadata,role,units,rr,aa))
            r,a = self.numeric.get(key,((0,)*k,(0,)*k))
            self.meter.charge('fifth_state_and_allocator',64*k+64*k*k)
            self.meter._reserve((704,704,1408,1408,1408,1408,704,704)*4,'fifth state consolidation')
            r = tuple(x+(y<<260) for x,y in zip(r,rr))
            a = tuple(x+(y<<312) for x,y in zip(a,aa))
            need(all(abs(x)<=80*(1<<625) for x in r) and sum(a)<=5*(1<<364),'fifth reference signed and average domain')
            if any(r) or any(a):
                self.numeric[key] = r,a
            else:
                need(key not in self.numeric,'fifth reference nonzero state vanished')
            if any(rr):
                self.policy[key] = allocate(r)
        state = {}
        for key,(identity,source,k) in self.transport.items():
            if identity in self.numeric:
                r,a = self.numeric[identity]
                state[key] = (*key,source,k),tuple(x>>260 for x in r),tuple(x>>312 for x in a),self.policy.get(identity,uniform(k))
        need(len(state)<=5*ROWS and sum(x[0][4] for x in state.values())<=5*SLOTS and
             1024+(1+self.blocks)*2048+self.ticket_count*16<=SEED_WORK,'fifth reference cumulative state and seed allowance')
        self.records.append((world,samples,tuple(raw),state))
        return encode_world(world,samples,raw),encode_state(state)


def words(*values):
    return struct.pack('<'+'Q'*len(values),*values)


def encode_world(world,samples,raw):
    slots = sum(row[4] for row in raw)
    choices = tuple(x for s in samples for x in s['choices'])
    counts = tuple(zip(*(s['counts'] for s in samples)))
    need(all(sum(x)<=cap for x,cap in zip(counts,(367,327,41,127,204,76,129))) and
         len(raw)<=ROWS and slots<=SLOTS and len(choices)<=TICKETS,'fifth reference exact per-world geometry')
    cost = raw_work(counts,raw)
    first,second = world.holdings
    wire = bytearray(b'OPLRWO01'+words(5,world.private_ticket,world.board_rank,*world.holding_indices,*first,*second,
                      *world.board,world.showdown_sign+1,len(raw),slots,len(choices)))
    for sample in samples:
        wire.extend(sample['root'].to_bytes(56,'little',signed=True))
    wire.extend(words(*(value for pair in counts for value in pair),*cost,max(s['peak_bits'] for s in samples)))
    # The raw trace is ordered by first visit across the two target walks.
    # The final policy image has a separate canonical key order.
    for row in raw:
        wire.extend(words(*row[:6]))
        for u,r,a in zip(*row[6:]):
            wire.extend(words(u)+r.to_bytes(56,'little',signed=True)+words(a))
    for choice in choices:
        wire.extend(words(*choice))
    wire.extend(b'OPLREN01'+words(sum(cost),len(raw),slots))
    need(len(wire)<=WORLD_BYTES,'fifth reference complete raw suffix bytes')
    return bytes(wire)


def encode_state(state):
    wire = bytearray(b'OPLRCP03'+words(5,len(state),sum(x[0][4] for x in state.values()),365,52,Q))
    for m,r,a,u in (state[key] for key in sorted(state)):
        wire.extend(words(*m))
        for x,y,z in zip(r,a,u):
            wire.extend(x.to_bytes(48,'little',signed=True)+words(y,z))
    need(len(wire)<=FINAL_BYTES,'fifth reference complete canonical image bytes')
    return bytes(wire)
