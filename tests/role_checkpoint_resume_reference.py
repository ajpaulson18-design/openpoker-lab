"""Verify a native T2 continuation against the independent exact transcript."""
from hashlib import blake2b
import json
import struct

from tests.opponent_role_epoch_reference import forecast as role_forecast
from tests.role_checkpoint_image_reference import image_rows
from tests.role_checkpoint_split_reference import MAX_START, Segment, retained
from tests.role_seeded_checkpoint_reference import SOURCE_WORK, chance_reference
from tests.virtual_joint_two_epoch_forecast_reference import add, copy, multiply, row_map
from tests.virtual_role_walk_reference import Q, need, resources
from tests.virtual_role_walk_wire_reference import Reader, quantizer_work, raw_work

INPUT = 86256
OUTPUT = 288504
ROWS, SLOTS, TICKETS = 203, 546, 129
CUMULATIVE_ROWS, CUMULATIVE_SLOTS = 4*ROWS, 4*SLOTS
STAGE_SLOT = (48+copy(649)+add(649)+multiply(383,317)+add(382)+64+multiply(648,53)
              +add(703)+2*multiply(383,53)+add(383)+2*copy(436)+32)
CATALOG_ACCESS = 512+256*20+32*(CUMULATIVE_ROWS+1).bit_length()+8*21
CATALOG_SETUP = 1024+8*CUMULATIVE_ROWS+8*388
CATALOG_WORDS = 1024+(32+21)*CUMULATIVE_ROWS+320*388
CATALOG_LOOKUPS = 14*ROWS


def digest(raw):
    return blake2b(raw, digest_size=32).hexdigest()


def request(profile, seed, start, image):
    need(type(profile) is int and profile in (0,1) and type(seed) is bytes and len(seed)==32 and
         type(start) is int and 0<=start<1<<64 and type(image) is bytes and len(image)<=INPUT-72,
         'role resume bounded request fields')
    return b'OPLRRI01'+struct.pack('<4Q',1,profile,start,len(image))+seed+image


def hash_work(size):
    return 1024+8*size+2048*((size+127)//128)


def restore_work(size, rows, slots):
    return 1024+8*size+rows*(256+512+row_map(2*ROWS))+512*slots


def forecast():
    old = resources()
    before = role_forecast()
    role = role_forecast(ROWS,SLOTS,204,CUMULATIVE_ROWS)
    n, k = CUMULATIVE_ROWS, CUMULATIVE_SLOTS
    install = restore_work(INPUT-72,2*ROWS,2*SLOTS)
    read = 2*ROWS*(160+32*4+2*row_map(n)+128)
    stage = 2*(1024+ROWS*(512+2*row_map(ROWS)+2*row_map(n)+4*STAGE_SLOT))
    commit = 2*(2048+ROWS*(256+row_map(n)+128+256))
    enumeration = 2*ROWS*(256+row_map(ROWS))
    export = 256+7*ROWS*(256+4*(copy(649)+copy(382)+8))
    component = 2048+256+read+stage+commit+enumeration+export+install+12000*n+role[0]
    history = old['history_work']-before[10]+role[10]+1800*2*ROWS
    cat = CATALOG_SETUP+CATALOG_LOOKUPS*CATALOG_ACCESS
    parent = 1044096+2*sum(old['raw'])+512+128*n+64*k+SOURCE_WORK+hash_work(INPUT)
    work = 43000000+cat+history+old['chance_work']+component+parent+16*(OUTPUT+INPUT)
    entries = (old['entries']-old['catalog_words']-before[5]-old['input']-old['output']+CATALOG_WORDS
               +256+48*n+16*k+2048+role[3]+INPUT+1024+OUTPUT)
    payload = (old['payload']-64*old['catalog_words']-before[6]-64*old['input']-8*old['output']+64*CATALOG_WORDS
               +2*k*(649+382+64)+2*n*2048+64*64000+role[4]+64*(INPUT+1024)+8*OUTPUT)
    need(work<=500000000 and entries<=2000000 and payload<=1<<30 and cat<=42000000 and
         history<=42000000 and component<=75000000 and parent<=115000000,
         'role resume independently derived unchanged caps')
    return (work,entries,payload,OUTPUT,INPUT,cat,history,old['chance_work'],component,parent,
            sum(old['raw']),install,ROWS,SLOTS,n,k)


def verify(raw, profile, seed, start, image, independently_retained):
    need(0<=start<=MAX_START, 'role resume independently bounded lifetime')
    oracle = Segment(profile,seed,start+2,loaded=True)
    oracle.restore(image)
    oracle.run()
    req = request(profile,seed,start,image)
    model = forecast()
    reader = Reader(raw,OUTPUT)
    reader.magic(b'OPLRRE01')
    need(reader.words(20)==(1,profile,start,start+4,*model) and
         reader.take(32)==bytes.fromhex(digest(req)), 'role resume exact envelope and trusted identity')
    imported, nr, ns = image_rows(image)
    install = restore_work(len(image),nr,ns)
    seen = {m[:3]:m for m,_,_ in imported}
    quantized = nr
    qwork = sum(quantizer_work(tuple(x[0] for x in cells)) for _,cells,_ in imported)
    state_work = 2048+install
    walked_rows = walked_slots = encounters = max_rows = max_slots = raw_total = 0
    action_counts = []
    coordinates = 0
    for i, record in enumerate(oracle.records):
        world, samples = record['world'], record['samples']
        expected_image = retained(record,oracle.transport)
        reference = independently_retained[i]
        expected_roots = tuple(sample['root'] for sample in samples)
        expected_choices = tuple(tuple(sample['choices']) for sample in samples)
        independently_replayed = {
            'world':(world.private_ticket,world.board_rank),'roots':expected_roots,
            'raw_updates':record['raw'],'decisions':expected_choices,'image':tuple(sorted(expected_image.items())),
        }
        # The immutable comparison also ran a separate, uninterrupted T4.
        need(json.loads(json.dumps(independently_replayed))==reference,
             'role resume current oracle agrees with saved uninterrupted trajectory')
        reader.magic(b'OPLRWO01')
        h = reader.words(18)
        need(h[:15]==(i+3,world.private_ticket,world.board_rank,*world.holding_indices,*world.holdings[0],
                      *world.holdings[1],*world.board,world.showdown_sign+1),
             'role resume independently decoded physical world and seat order')
        count, slots, choices = h[15:]
        need(0<count<=ROWS and 2*count<=slots<=min(SLOTS,4*count) and choices<=TICKETS,
             'role resume bounded raw world geometry')
        need(tuple(reader.integer(7) for _ in range(2))==expected_roots,'role resume both exact continued roots')
        counts = tuple(reader.words(2) for _ in range(7))
        costs = reader.words(6)
        peak, = reader.words(1)
        need(counts==tuple(zip(*(x['counts'] for x in samples))) and peak==record['peak_bits'],
             'role resume exact per-target visits and arithmetic extent')
        actual = {}
        for _ in range(count):
            m = reader.words(6)
            key = m[:3]
            need(key not in actual and 2<=m[4]<=4 and seen.get(key,m[:5])==m[:5],
                 'role resume unique full row and closed menu')
            seen[key] = m[:5]
            cells = [(reader.words(1)[0],reader.integer(7),reader.words(1)[0]) for _ in range(m[4])]
            row = (*m,*map(tuple,zip(*cells)))
            actual[key] = row
            if any(row[7]):
                quantized += 1
                qwork += quantizer_work(tuple(x >> 260 for x in expected_image[key][0]))
        need(actual=={row[:3]:row for row in record['raw']} and sum(row[4] for row in actual.values())==slots,
             'role resume exact frozen policy, signed regret and average update at every row')
        events = tuple(event for target in expected_choices for event in target)
        need(choices==len(events) and tuple(reader.words(8) for _ in range(choices))==events,
             'role resume exact indexed action draws and CDF intervals in source order')
        need(costs==raw_work(counts,actual.values()),'role resume independent actual walk work')
        reader.magic(b'OPLREN01')
        need(reader.words(3)==(sum(costs),count,slots),'role resume completed world receipt')
        action_counts.extend(counts[6])
        raw_total += sum(costs)
        walked_rows += count
        walked_slots += slots
        encounters += sum(counts[4])
        max_rows, max_slots = max(max_rows,count), max(max_slots,slots)
        pending = sum(key in expected_image for key in actual)
        state_work += (128+count*(160+128+2*row_map(CUMULATIVE_ROWS)+128)+1024+
                       count*(512+2*row_map(ROWS)+2*row_map(CUMULATIVE_ROWS))+STAGE_SLOT*slots+
                       2048+pending*(256+row_map(CUMULATIVE_ROWS)+128+128)+count*128)
        coordinates += 3*slots+2
    reader.magic(b'OPLRCP02')
    step, count, slots, dr, da, grid = reader.words(6)
    need((step,dr,da,grid)==(4,365,52,Q) and 0<count<=CUMULATIVE_ROWS and
         2*count<=slots<=min(CUMULATIVE_SLOTS,4*count),'role resume cumulative state header and width')
    final = {}
    for _ in range(count):
        m = reader.words(5)
        need(m[:3] not in final and seen.get(m[:3])==m,'role resume exact final row identity and menu')
        cells = [(reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in range(m[4])]
        final[m[:3]] = tuple(map(tuple,zip(*((r<<260,a<<312,u) for r,a,u in cells))))
    need(final==expected_image and sum(len(row[0]) for row in final.values())==slots,
         'role resume complete final signed regrets, averages and effective policy')
    coordinates += 3*slots
    reader.magic(b'OPLRRC01')
    actual = reader.words(36)
    facade_work = 3328+1024*encounters+4224*walked_rows
    state_work += 128+256*count+slots*(copy(649)+copy(382)+8)
    lookups = 2*nr+3*walked_rows+count
    blocks = {(m[0],m[2]) for m in seen.values()}
    menus = {m[3] for m in seen.values()}
    facade = (facade_work,encounters,walked_rows,encounters-walked_rows,walked_rows,walked_slots,2,max_rows,max_slots)
    store = (state_work,walked_rows,walked_rows,walked_slots,2,qwork,quantized,1,count,slots,count,0,slots,0)
    catalog = (CATALOG_SETUP+lookups*CATALOG_ACCESS,lookups,len(blocks),len(seen),
               sum(m[4] for m in seen.values()),len(menus),CATALOG_WORDS,64*CATALOG_WORDS)
    need(actual[:23]==facade+store and actual[24:32]==catalog and actual[33:]==(model[7],4,2) and
         actual[23]<=model[2] and actual[32]<=model[6] and facade_work+state_work+qwork<=model[8],
         'role resume exact Store, Quantizer, Catalog and chance receipts')
    reader.magic(b'OPLRRS01')
    need(reader.words(3)==(nr,ns,install) and install<=model[11], 'role resume exact import work')
    reader.magic(b'OPLRSR01')
    chance_blocks = tuple(n for i in range(2) for n in chance_reference(seed,profile,start+2+i)[1])
    action_blocks = tuple((n+7)//8 for n in action_counts)
    source = 1024+2048*(1+sum(chance_blocks)+sum(action_blocks))+16*sum(action_counts)
    need(source<=SOURCE_WORK and reader.words(10)==(*chance_blocks,*action_blocks,sum(action_counts),source),
         'role resume exact source compression and draws')
    reader.magic(b'OPLRRF01')
    parent, size = reader.words(2)
    reader.end()
    need(size==len(raw) and parent==1044096+hash_work(len(req))+raw_total+512+128*count+64*slots+source
         and parent<=model[9], 'role resume complete parent work and byte extent')
    return {'coordinates':coordinates,'final_rows':count,'final_slots':slots,'wire_bytes':size,
            'restored_rows':nr,'restored_slots':ns,'restore_work':install,'store_work':state_work,
            'quantizer_work':qwork,'parent_work':parent,'request_digest':digest(req)}
