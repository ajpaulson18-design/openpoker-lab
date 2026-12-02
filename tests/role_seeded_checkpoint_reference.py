"""Independent seed routing, final checkpoint framing and exact literal math."""
from hashlib import blake2b
import struct
from types import FunctionType

from scripts.role_ticket_stream import RoleTicketStream
from tests.compact_role_storage_reference import native_resources
from tests.opponent_role_epoch_reference import forecast, uniform
from tests.virtual_joint_two_epoch_forecast_reference import add, copy, multiply, row_map
from tests.virtual_role_walk_reference import Context, Q, need, resources
from tests.virtual_role_walk_wire_reference import Reader, compare, header, parse, quantizer_work

MAX_START = (1 << 64)-3
INPUT = 72
PREFIX = 88
SOURCE_RECEIPT = 88
OUTPUT = 285776
SOURCE_WORK = 185728


def request(profile, seed, start):
    need(type(profile) is int and profile in (0,1) and type(seed) is bytes and len(seed)==32 and
         type(start) is int and 0<=start<=MAX_START, 'seeded checkpoint closed request domain')
    return b'OPLRSI01'+struct.pack('<4Q',1,profile,2,start)+seed


def chance_reference(seed, profile, epoch):
    """Full-block Python reference and exact count, independently of the stream adapter."""
    result, counts = [], []
    for purpose, bound in enumerate(((1624350,25908876)[profile],34246080)):
        width = (bound-1).bit_length()
        for block in range(8):
            address = bytes((profile,purpose,0,0))+epoch.to_bytes(8,'little')+block.to_bytes(4,'little')
            digest = blake2b(address,key=seed,person=b'OPL-role-bits-v1').digest()
            words = struct.unpack('<8Q',digest)
            candidates = tuple(word % (1 << width) for word in words)
            supported = tuple(x for x in candidates if x<bound)
            if supported:
                result.append(supported[0]); counts.append(block+1); break
        else:
            raise ValueError('independent seeded chance rejection exhausted')
    return tuple(result), tuple(counts)


class SeededContext(Context):
    def __init__(self, profile, seed, start):
        self.seeded_request=request(profile,seed,start)
        self.stream=RoleTicketStream(seed,profile); self.start=start
        draws=tuple(chance_reference(seed,profile,start+i) for i in range(2))
        selectors=tuple(draw[0] for draw in draws)
        self.selector_blocks=tuple(n for draw in draws for n in draw[1])
        need(selectors==tuple(self.stream.world(start+i) for i in range(2)), 'seeded independent chance routing identity')
        super().__init__(profile,selectors,'first')

    def transcript(self, world, target, frozen):
        # Reuse the maintained rational/literal function with a fresh globals
        # dictionary per target. Only its ticket lookup is replaced. This
        # leaves all already pinned oracles and their module globals intact.
        literal=Context.transcript
        epoch=self.start+len(self.records)
        def next_ticket(rule,index):
            need(rule=='first','seeded independent literal ticket adapter')
            return self.stream.action(epoch,target,index)
        environment={**literal.__globals__,'ticket':next_ticket}
        invoke=FunctionType(literal.__code__,environment)
        return invoke(self,world,target,frozen)


def _snapshot_wire(snapshot, metadata, epoch):
    value=bytearray(b'OPLRSN01'+struct.pack('<3Q',epoch,len(snapshot),sum(len(row[0]) for row in snapshot.values())))
    for key,(rr,aa,units) in snapshot.items():
        value.extend(struct.pack('<5Q',*metadata[key]))
        for r,a,u in zip(rr,aa,units):
            value.extend(r.to_bytes(88,'little',signed=True)+a.to_bytes(48,'little')+struct.pack('<Q',u))
    return bytes(value)


def _receipt(records, actual):
    model=resources(); role_budget=forecast()
    stage=(48+copy(649)+add(649)+multiply(383,317)+add(382)+64+multiply(648,53)+add(703)+
           2*multiply(383,53)+add(383)+2*copy(436)+32)
    work=2048; qwork=quantized=rows=slots=encounters=max_rows=max_slots=0
    seen={}; blocks=set(); menus=set()
    for record in records:
        raw=record['raw']; snap=record['snapshot']; nr=len(raw); ns=sum(row[4] for row in raw)
        rows+=nr; slots+=ns; encounters+=sum(record['counts'][4])
        max_rows=max(max_rows,nr); max_slots=max(max_slots,ns)
        for row in raw:
            key=row[:3]; seen[key]=row; blocks.add((row[0],row[2])); menus.add(row[3])
            if any(row[7]):
                quantized+=1; qwork+=quantizer_work(tuple(x >> 260 for x in snap[key][0]))
        pending=sum(row[:3] in snap for row in raw)
        work+=128+nr*(160+128+2*row_map(408))+nr*128+1024+nr*(512+2*row_map(204)+2*row_map(408))+stage*ns
        work+=2048+pending*(256+row_map(408)+128+128)+nr*128
    final_rows=len(snap); final_slots=sum(len(x[0]) for x in snap.values())
    work+=128+final_rows*256+final_slots*(copy(649)+copy(382)+8)
    facade=(512+2*1536-256+1024*encounters+4224*rows,encounters,rows,encounters-rows,
            rows,slots,2,max_rows,max_slots)
    store=(work,rows,rows,slots,2,qwork,quantized,1,final_rows,final_slots,final_rows,0,final_slots,0)
    lookups=3*rows+final_rows
    catalog=(1024+16*408+lookups*(512+256*20+32*(409).bit_length()+8*21),lookups,len(blocks),len(seen),
             sum(x[4] for x in seen.values()),len(menus),model['catalog_words'],64*model['catalog_words'])
    need(actual[:23]==facade+store and actual[24:32]==catalog and actual[33:]==(model['chance_work'],4,2),
         'seeded checkpoint independently derived owner/quantizer/Catalog/chance receipt')
    need(actual[23]<=role_budget[13] and actual[32]<=model['history_work'] and
         facade[0]+work+qwork<=model['component_work'], 'seeded checkpoint bounded Store payload and History work')


def verify(raw, ctx, *, seeded):
    need(type(seeded) is bool and type(raw) is bytes and len(raw)<=OUTPUT, 'seeded checkpoint bounded wire')
    r=Reader(raw,OUTPUT)
    if seeded:
        r.magic(b'OPLRSE01')
        expected=(1,ctx.profile,2,ctx.start,ctx.start+2,*struct.unpack('<4Q',ctx.seeded_request[-32:]),SOURCE_WORK)
        need(r.words(10)==expected,'seeded checkpoint seed/epoch/resource prefix')
    start=r.at
    r.magic(b'OPLRFC01')
    model=native_resources(1); expected=list(header(ctx.profile))
    expected[0],expected[13],expected[22]=3,model['work'],model['parent_work']
    need(r.words(34)==tuple(expected) and r.words(6)==(1,2,365,52,371,54),'seeded checkpoint unchanged core reservation')
    worlds=[]
    for epoch in (1,2):
        at=r.at;r.magic(b'OPLRWO01');world=r.words(18);nr,ns,nc=world[15:]
        need(world[0]==epoch and 0<nr<=204 and 2*nr<=ns<=4*nr and nc<=204,'seeded checkpoint bounded raw geometry')
        r.take(280+48*nr+72*ns+64*nc);r.magic(b'OPLREN01');r.words(3);worlds.append(raw[at:r.at])
    retained_metadata={row[:3]: row[:5] for record in ctx.records for row in record['raw']}
    first,final=({key:(*record['numeric'][identity],record['policy'].get(identity,uniform(k)))
                   for key,(identity,_,k) in ctx.transport.items() if identity in record['numeric']} for record in ctx.records)
    r.magic(b'OPLRCP01');step,nr,ns,dr,da,q=r.words(6)
    need((step,dr,da,q)==(2,365,52,Q) and nr<=408 and 2*nr<=ns<=4*nr and ns<=1632,
         'seeded checkpoint closed final extent and scales')
    actual_snapshot={}
    for _ in range(nr):
        descriptor=r.words(5);key=descriptor[:3];k=descriptor[4]
        need(retained_metadata.get(key)==descriptor and key not in actual_snapshot,'seeded complete unique final row metadata')
        rr,aa,units=[],[],[]
        for _ in range(k):
            x,y,u=r.integer(6),r.integer(1,False),r.words(1)[0]
            need(abs(x).bit_length()<=371 and y.bit_length()<=54 and u<=Q,'seeded final compact coordinate width')
            rr.append(x<<260);aa.append(y<<312);units.append(u)
        actual_snapshot[key]=(tuple(rr),tuple(aa),tuple(units))
    need(sum(len(row[0]) for row in actual_snapshot.values())==ns and actual_snapshot==final,
         'seeded independent exact final cumulative state and policy')
    r.magic(b'OPLRRC01');actual=r.words(36);core_end=r.at
    action_counts=tuple(len(sample['tickets']) for rec in ctx.records for sample in rec['samples'])
    action_blocks=tuple((n+7)//8 for n in action_counts)
    source_work=0
    if seeded:
        r.magic(b'OPLRSR01')
        source_work=1024+(1+sum(ctx.selector_blocks)+sum(action_blocks))*2048+sum(action_counts)*16
        need(source_work<=SOURCE_WORK and r.words(10)==(*ctx.selector_blocks,*action_blocks,sum(action_counts),source_work),
             'seeded independently derived source work and complete block census')
    r.magic(b'OPLRCF01');parent,size=r.words(2);r.end()
    # The intermediate state is derived solely from the maintained reference.
    # Only the final compact state and the raw records come from the candidate.
    canonical=bytearray(b'OPLROW01'+struct.pack('<34Q',*header(ctx.profile)))
    for epoch,(raw_world,snapshot) in enumerate(zip(worlds,(first,actual_snapshot)),1):
        canonical.extend(raw_world)
        canonical.extend(_snapshot_wire(snapshot,retained_metadata,epoch))
        canonical.extend(b'OPLRRC01'+bytes(36*8))  # Old parser leaves receipts to its caller.
    raw_work=sum(struct.unpack_from('<Q',world,len(world)-24)[0] for world in worlds)
    baseline=1044096+raw_work
    canonical.extend(b'OPLRFN01'+struct.pack('<2Q',baseline,len(canonical)+24))
    tapes=tuple(sample['tickets'] for record in ctx.records for sample in record['samples'])
    records=parse(bytes(canonical),ctx.profile,ctx.selectors,tapes)
    exact=compare(records,ctx.request(),ctx,ctx.admission,len(canonical))
    _receipt(records,actual)
    need(parent==baseline+512+128*nr+64*ns+source_work and parent<=model['parent_work'] and size==len(raw),
         'seeded checkpoint exact complete parent work and byte length')
    core=raw[start:core_end]+b'OPLRCF01'+struct.pack('<2Q',parent-source_work,core_end-start+24)
    return {'seeded_wire_bytes':len(raw),'tape_wire_bytes':len(core),'tape_request_bytes':len(ctx.request()),
            'seeded_request_bytes':len(ctx.seeded_request),'all_numeric_coordinates':exact['all_numeric_coordinates'],
            'exported_numeric_coordinates':sum(3*row[4] for record in records for row in record['raw'])+3*ns+4,
            'source_work':source_work,'chance_blocks':ctx.selector_blocks,'action_blocks':action_blocks,
            'action_tickets':sum(action_counts),'final_rows':nr,'final_slots':ns},core
