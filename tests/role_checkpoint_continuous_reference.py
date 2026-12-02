"""Compare all uninterrupted native epochs with independently verified split evidence."""
import struct

from tests.opponent_role_epoch_reference import allocate, forecast as role_forecast, uniform
from tests.role_checkpoint_image_reference import extract
from tests.role_checkpoint_resume_reference import (CATALOG_ACCESS, CATALOG_SETUP, CATALOG_WORDS,
    CUMULATIVE_ROWS, CUMULATIVE_SLOTS, INPUT as RESUME_INPUT, OUTPUT as RESUME_OUTPUT, ROWS, SLOTS, STAGE_SLOT, TICKETS)
from tests.role_checkpoint_split_reference import MAX_START
from tests.role_seeded_checkpoint_reference import chance_reference
from tests.virtual_joint_two_epoch_forecast_reference import copy, row_map
from tests.virtual_role_walk_reference import Q, need, resources
from tests.virtual_role_walk_wire_reference import Reader, quantizer_work

OUTPUT = 404088
INPUT = 4096
EPOCHS = 4
CHANCE_TICKET = 12288+64*1326+256*(1326).bit_length()
SOURCE_LIMIT = 1024+2048*(1+EPOCHS*43)+EPOCHS*204*16


def request(profile, seed, start):
    need(profile in (0,1) and type(seed) is bytes and len(seed)==32 and 0<=start<1<<64,
         'uninterrupted role request domain')
    return b'OPLRTI01'+struct.pack('<4Q',1,profile,EPOCHS,start)+seed


def forecast():
    old = resources()
    before = role_forecast()
    role = role_forecast(ROWS,SLOTS,204,CUMULATIVE_ROWS)
    n, k = CUMULATIVE_ROWS, CUMULATIVE_SLOTS
    history = (old['history_work']-before[1]-before[10]+2*role[1]+2*role[10]
               +2*(48*327+80*41+16+8*367+8*204))
    cat = CATALOG_SETUP+4*n*CATALOG_ACCESS
    chance = old['chance_work']+2*CHANCE_TICKET
    read = n*(160+128+2*row_map(n)+128)
    stage = EPOCHS*(1024+ROWS*(512+2*row_map(ROWS)+2*row_map(n)+4*STAGE_SLOT))
    commit = EPOCHS*(2048+ROWS*(256+row_map(n)+128+256))
    enumeration = n*(256+row_map(ROWS))
    export = 512+10*ROWS*(256+4*(copy(649)+copy(382)+8))
    component = 2048+512+read+stage+commit+enumeration+export+12000*n+512+2*(role[0]-512)
    parent = 1044096+EPOCHS*sum(old['raw'])+512+128*n+64*k+SOURCE_LIMIT
    total = 43000000+cat+history+chance+component+parent+16*(INPUT+OUTPUT)
    entries = (old['entries']-old['catalog_words']-before[5]-old['output']+CATALOG_WORDS
               +256+48*n+16*k+2048+role[3]+OUTPUT)
    payload = (old['payload']-64*old['catalog_words']-before[6]-8*old['output']+64*CATALOG_WORDS
               +2*k*(649+382+64)+2*n*2048+64*64000+role[4]+8*OUTPUT)
    need(total<=500000000 and entries<=2000000 and payload<=1<<30 and cat<=42000000 and
         history<=42000000 and chance<=110000000 and component<=75000000 and parent<=115000000,
         'uninterrupted role retains complete caps')
    return (total,entries,payload,OUTPUT,INPUT,cat,history,chance,component,parent,
            sum(old['raw']),0,ROWS,SLOTS,n,k)


def take_world(reader, epoch):
    start = reader.at
    reader.magic(b'OPLRWO01')
    header = reader.words(18)
    rows, slots, choices = header[15:]
    need(header[0]==epoch and 0<rows<=ROWS and 2*rows<=slots<=min(SLOTS,4*rows) and choices<=TICKETS,
         'uninterrupted role complete stage geometry')
    reader.take(280+48*rows+72*slots+64*choices)
    reader.magic(b'OPLREN01')
    footer = reader.words(3)
    need(footer[1:]==(rows,slots),'uninterrupted role raw footer geometry')
    return reader.raw[start:reader.at]


def cells(reader, epoch):
    reader.magic(b'OPLRCP01' if epoch==2 else b'OPLRCP02')
    step, nr, ns, dr, da, q = reader.words(6)
    need((step,dr,da,q)==(epoch,365,52,Q) and 0<nr<=epoch*ROWS and
         2*nr<=ns<=min(4*nr,epoch*SLOTS),'uninterrupted role checkpoint bounds')
    by_key = {}
    for _ in range(nr):
        m = reader.words(5)
        need(m[:3] not in by_key and 2<=m[4]<=4,'uninterrupted role complete row identity')
        items = [(reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in range(m[4])]
        by_key[m[:3]] = (m,*map(tuple,zip(*items)))
    need(sum(x[0][4] for x in by_key.values())==ns,'uninterrupted role complete image extent')
    return by_key


def stage(raw, seen, owned):
    reader = Reader(raw,OUTPUT)
    reader.magic(b'OPLRWO01')
    ma = reader.words(18)
    nr, ns, nc = ma[15:]
    reader.take(112)  # Two raw roots, already compared byte for byte.
    counts = tuple(reader.words(2) for _ in range(7))
    costs = reader.words(6)
    reader.words(1)
    pending = quantized = qwork = 0
    keys = set()
    for _ in range(nr):
        m = reader.words(5)
        reader.words(1)  # Role mask is part of the independently checked transcript.
        key, k = m[:3], m[4]
        need(key not in keys and seen.get(key,m)==m and 2<=k<=4,'uninterrupted role complete visited identity')
        keys.add(key)
        seen[key] = m
        old_r, old_a, policy = owned.get(key,(m,(0,)*k,(0,)*k,uniform(k)))[1:]
        units, rr, aa = map(tuple,zip(*[(reader.words(1)[0],reader.integer(7),reader.words(1)[0]) for _ in range(k)]))
        need(units==policy,'uninterrupted role staged frozen policy at each epoch')
        r = tuple(x+y for x,y in zip(old_r,rr))
        a = tuple(x+y for x,y in zip(old_a,aa))
        if any(rr):
            quantized += 1
            qwork += quantizer_work(r)
            policy = allocate(r)
        if any(r) or any(a):
            pending += 1
            owned[key] = (m,r,a,policy)
        else:
            need(key not in owned,'uninterrupted role impossible retained cancellation')
    reader.take(64*nc)
    reader.magic(b'OPLREN01')
    need(reader.words(3)==(sum(costs),nr,ns) and sum(seen[key][4] for key in keys)==ns,
         'uninterrupted role complete staged receipt')
    reader.end()
    work = (128+nr*(160+128+2*row_map(CUMULATIVE_ROWS)+128)+1024+
            nr*(512+2*row_map(ROWS)+2*row_map(CUMULATIVE_ROWS))+STAGE_SLOT*ns+
            2048+pending*(256+row_map(CUMULATIVE_ROWS)+128+128)+nr*128)
    return nr,ns,counts,sum(costs),work,quantized,qwork


def verify(raw,profile,seed,start,prior,resumed):
    need(0<=start<=MAX_START,'uninterrupted role absolute successor')
    model = forecast()
    native = Reader(raw,OUTPUT)
    native.magic(b'OPLRTE01')
    need(native.words(20)==(1,profile,start,start+4,*model) and native.take(32)==seed,
         'uninterrupted role exact forecast and seed')
    early = Reader(prior,285776)
    early.take(88+328)  # Seeded and final-checkpoint envelope from the historical run.
    late = Reader(resumed,RESUME_OUTPUT)
    late.take(200)      # Source-bound continuation envelope.
    seen, owned = {}, {}
    charge = []
    for epoch in range(1,EPOCHS+1):
        current = take_world(native,epoch)
        previous = take_world(early if epoch<=2 else late,epoch)
        need(current==previous,'uninterrupted role exact entire world, roots, choices and updates')
        charge.append(stage(current,seen,owned))
        if epoch==2:
            need(owned==cells(Reader(extract(prior),RESUME_INPUT),2),'uninterrupted role derived exact T2 state')
    measured = cells(native,4)
    need(measured==owned==cells(late,4),'uninterrupted role complete exact cumulative R/A/policy')
    n, k = len(measured), sum(x[0][4] for x in measured.values())
    rows, slots = sum(x[0] for x in charge), sum(x[1] for x in charge)
    encounters = sum(sum(x[2][4]) for x in charge)
    raw_work, store_work, quantized, qwork = (sum(x[i] for x in charge) for i in range(3,7))
    store_work += 2048+128+256*n+k*(copy(649)+copy(382)+8)
    facade_work = 512+4*1280+256+1024*encounters+4224*rows
    lookups = 3*rows+n
    blocks = {(m[0],m[2]) for m in seen.values()}
    menus = {m[3] for m in seen.values()}
    native.magic(b'OPLRRC01')
    receipt = native.words(36)
    facade = (facade_work,encounters,rows,encounters-rows,rows,slots,4,max(x[0] for x in charge),max(x[1] for x in charge))
    store = (store_work,rows,rows,slots,4,qwork,quantized,1,n,k,n,0,k,0)
    catalog = (CATALOG_SETUP+lookups*CATALOG_ACCESS,lookups,len(blocks),len(seen),sum(m[4] for m in seen.values()),
               len(menus),CATALOG_WORDS,64*CATALOG_WORDS)
    need(receipt[:23]==facade+store and receipt[24:32]==catalog and receipt[33:]==(model[7],8,4) and
         receipt[23]<=model[2] and receipt[32]<=model[6] and store_work+qwork+facade_work<=model[8],
         'uninterrupted role independent complete owner work')
    native.magic(b'OPLRSR02')
    tickets = tuple(count for x in charge for count in x[2][6])
    blocks = tuple(n for i in range(EPOCHS) for n in chance_reference(seed,profile,start+i)[1])
    action_blocks = tuple((n+7)//8 for n in tickets)
    source = 1024+2048*(1+sum(blocks)+sum(action_blocks))+16*sum(tickets)
    need(native.words(18)==(*blocks,*action_blocks,sum(tickets),source) and source<=SOURCE_LIMIT,
         'uninterrupted role complete exact ticket source receipt')
    native.magic(b'OPLRTF01')
    parent,size = native.words(2)
    native.end()
    need(size==len(raw) and parent==1044096+raw_work+512+128*n+64*k+source and parent<=model[9],
         'uninterrupted role exact complete parent work')
    return {'wire_bytes':size,'coordinates':3*(slots+k)+2*EPOCHS,'final_rows':n,'final_slots':k,'raw_work':raw_work,
            'store_work':store_work,'quantizer_work':qwork,'parent_work':parent,'catalog_work':receipt[24],
            'history_work':receipt[32],'chance_work':receipt[33],'source_work':source}
