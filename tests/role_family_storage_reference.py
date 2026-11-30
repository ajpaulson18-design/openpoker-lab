"""Exact independent checks for the native optional numeric-family layout."""
import struct

from tests.opponent_role_epoch_reference import allocate
from tests.role_checkpoint_continuous_reference import OUTPUT, CUMULATIVE_ROWS, EPOCHS, ROWS, cells, forecast, take_world
from tests.virtual_role_walk_reference import Q, need
from tests.virtual_role_walk_wire_reference import Reader

EXTRA_WIRE = 80
OBSERVED_OUTPUT = OUTPUT+EXTRA_WIRE
STORE_SCAN_MAX = EPOCHS*ROWS*(128+32*4)
OBSERVER_WORK_MAX = 256+128*CUMULATIVE_ROWS


def verify(raw, baseline, omit):
    reader = Reader(raw,OBSERVED_OUTPUT)
    reader.magic(b'OPLRTE01')
    full = reader.words(20)
    reader.take(32)
    reserved = list(forecast())
    component = STORE_SCAN_MAX if omit else 0
    observed = reserved.copy()
    observed[0] += component+OBSERVER_WORK_MAX+16*EXTRA_WIRE
    observed[1] += EXTRA_WIRE
    observed[2] += 8*EXTRA_WIRE
    observed[3] += EXTRA_WIRE
    observed[8] += component
    observed[9] += OBSERVER_WORK_MAX
    need(full[4:]==tuple(observed) and observed[0]<=500000000 and observed[8]<=75000000,
         'native family complete forecast and unchanged ceilings')
    visits = slots = 0
    for epoch in range(1,EPOCHS+1):
        world = take_world(reader,epoch)
        rows, actions, _ = struct.unpack_from('<3Q',world,128)
        visits += rows
        slots += actions
    final = cells(reader,EPOCHS)
    reader.magic(b'OPLRRC01')
    state_offset = reader.at+9*8
    receipt = reader.words(36)
    marker = reader.at
    reader.magic(b'OPLRFS01')
    version,mode,rows,rr,aa,rcap,acap,element_bytes,cost = reader.words(9)
    width = reader.at-marker
    after = reader.at
    expected_r = sum(m[4] for m,r,_,_ in final.values() if not omit or any(r))
    expected_a = sum(m[4] for m,_,a,_ in final.values() if not omit or any(a))
    need((version,mode,rows,rr,aa,rcap,acap,cost,width)==
         (1,int(omit),len(final),expected_r,expected_a,expected_r,expected_a,256+128*len(final),EXTRA_WIRE) and
         8<=element_bytes<=128 and element_bytes%8==0, 'native family exact retained allocations and capacity census')
    reader.magic(b'OPLRSR02')
    reader.words(18)
    reader.magic(b'OPLRTF01')
    parent,size = reader.words(2)
    reader.end()
    increment = 128*visits+32*slots if omit else 0
    need(size==len(raw) and parent>=cost and receipt[9]>=increment and
         increment<=component and cost<=OBSERVER_WORK_MAX,'native family exact scoped observer and Store charges')
    # Remove only the declared measurement record and accounting extension.
    # All native roots, rows, choices, retained policies and legacy receipts
    # must then match the independently verified uninterrupted baseline bytes.
    normalized = bytearray(raw[:marker]+raw[after:])
    struct.pack_into('<16Q',normalized,40,*reserved)
    struct.pack_into('<Q',normalized,state_offset,receipt[9]-increment)
    struct.pack_into('<2Q',normalized,len(normalized)-16,parent-cost,len(normalized))
    need(normalized==baseline,'native family exact uninterrupted strategy and raw trace bytes')
    return {'allocated_vector_bytes':(rcap+acap)*element_bytes,'integer_object_bytes':element_bytes,
            'regret_slots':rr,'average_slots':aa,'rows':rows,'extra_stage_work':increment,
            'observation_work':cost}


def controls(raw):
    d = 1<<365
    table = {
        (1,0):((d,-d,0,0),(0,0,0,0)),
        (2,0):((d,-d,0,0),(Q,0,0,0)),
        (2,1):((0,0,0,0),(Q//4,)*4),
        (3,0):((d,-d,0,0),(Q,0,0,0)),
        (3,1):((0,d,0,-d),(Q//4,)*4),
        (4,0):((d,0,0,0),(2*Q,0,0,0)),
        (4,1):((0,d,0,-d),(Q//4,5*Q//4,Q//4,Q//4)),
    }
    lines = raw.decode('ascii').splitlines()
    need(len(lines)==15 and lines[-1]=='PASS 14 168 1','native family synthetic execution receipt')
    actual = {}
    for line in lines[:-1]:
        rec,*values = line.split()
        mode,epoch,holding,*coords = map(int,values)
        need(rec=='ROW' and len(coords)==16 and (mode,epoch,holding) not in actual and mode in (0,1) and
             (epoch,holding) in table,'native family complete unique control row')
        r,a = table[epoch,holding]
        units = allocate(r)
        rr = 4 if mode==0 or any(r) else 0
        aa = 4 if mode==0 or any(a) else 0
        need(tuple(coords)==(*[z for x in zip(r,a,units) for z in x],rr,aa,rr,aa),
             'native family exact empty, regrown and retained sibling family controls')
        actual[mode,epoch,holding] = tuple(coords[:12])
    need(set(actual)=={(mode,e,h) for mode in (0,1) for e,h in table},'native family repeated row control inventory')
    return {'published_rows':14,'numeric_coordinates':168,'legacy_mode_guards':1}
