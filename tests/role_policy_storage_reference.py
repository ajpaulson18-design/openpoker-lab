"""Verify absent uniform Q52 vectors while preserving every exact native cell."""
import struct

from tests.opponent_role_epoch_reference import allocate, uniform
from tests.role_checkpoint_continuous_reference import CUMULATIVE_ROWS, EPOCHS, ROWS, cells, forecast, take_world
from tests.role_family_storage_reference import (EXTRA_WIRE, OBSERVED_OUTPUT, OBSERVER_WORK_MAX, STORE_SCAN_MAX,
    verify as verify_families)
from tests.virtual_role_walk_reference import Q, need
from tests.virtual_role_walk_wire_reference import Reader

EXTRA_POLICY_WIRE = 24
POLICY_OUTPUT = OBSERVED_OUTPUT+EXTRA_POLICY_WIRE
POLICY_OBSERVER_WORK = 32*CUMULATIVE_ROWS
POLICY_SCAN_MAX = EPOCHS*ROWS*(128+16*4)


def verify(raw,baseline,omit_uniform):
    r = Reader(raw,POLICY_OUTPUT)
    r.magic(b'OPLRTE01')
    header = r.words(20)
    r.take(32)
    previous = list(forecast())
    previous[0] += STORE_SCAN_MAX+OBSERVER_WORK_MAX+16*EXTRA_WIRE
    previous[1] += EXTRA_WIRE
    previous[2] += 8*EXTRA_WIRE
    previous[3] += EXTRA_WIRE
    previous[8] += STORE_SCAN_MAX
    previous[9] += OBSERVER_WORK_MAX
    now = previous.copy()
    scope = POLICY_SCAN_MAX if omit_uniform else 0
    now[0] += POLICY_OBSERVER_WORK+16*EXTRA_POLICY_WIRE+scope
    now[1] += EXTRA_POLICY_WIRE
    now[2] += 8*EXTRA_POLICY_WIRE
    now[3] += EXTRA_POLICY_WIRE
    now[8] += scope
    now[9] += POLICY_OBSERVER_WORK
    need(header[4:]==tuple(now) and now[0]<=500000000 and now[8]<=75000000,'native uniform policy complete bounded resource forecast')
    touched = menu_slots = 0
    for epoch in range(1,EPOCHS+1):
        world = take_world(r,epoch)
        nr,ns,_ = struct.unpack_from('<3Q',world,128)
        touched += nr
        menu_slots += ns
    final = cells(r,EPOCHS)
    r.magic(b'OPLRRC01')
    state_offset = r.at+9*8
    state_work = r.words(36)[9]
    observation_start = r.at
    r.magic(b'OPLRFS02')
    version,mode,count,rr,aa,rcap,acap,integer_bytes,cost = r.words(9)
    policy_count,policy_capacity,policy_cell_bytes = r.words(3)
    end = r.at
    expected = sum(m[4] for m,_,_,units in final.values() if not omit_uniform or units!=uniform(m[4]))
    need((version,mode,count,cost,policy_count,policy_capacity,policy_cell_bytes)==
         (2,2 if omit_uniform else 1,len(final),256+160*len(final),expected,expected,8),
         'native uniform policy exact retained policy allocation census')
    r.magic(b'OPLRSR02')
    r.words(18)
    r.magic(b'OPLRTF01')
    parent,size = r.words(2)
    r.end()
    stage_cost = 128*touched+16*menu_slots if omit_uniform else 0
    observation_cost = 32*count
    need(size==len(raw) and stage_cost<=scope and state_work>=stage_cost and parent>=observation_cost,
         'native uniform policy exact charged observation and typed stage loops')
    # Retain the earlier family record format to reuse its complete
    # independent comparison against the uninterrupted reference bytes.
    family = b'OPLRFS01'+struct.pack('<9Q',1,1,count,rr,aa,rcap,acap,integer_bytes,cost-observation_cost)
    earlier = bytearray(raw[:observation_start]+family+raw[end:])
    struct.pack_into('<16Q',earlier,40,*previous)
    struct.pack_into('<Q',earlier,state_offset,state_work-stage_cost)
    struct.pack_into('<2Q',earlier,len(earlier)-16,parent-observation_cost,len(earlier))
    result = verify_families(bytes(earlier),baseline,True)
    return {**result,'policy_slots':policy_count,'policy_vector_bytes':policy_capacity*policy_cell_bytes,
            'total_numeric_vector_bytes':result['allocated_vector_bytes']+policy_capacity*policy_cell_bytes,
            'extra_policy_stage_work':stage_cost,'extra_policy_observation_work':observation_cost}


def controls(raw):
    d = 1<<365
    table = {
        (1,0):((d,-d,0,0),(0,0,0,0)),
        (2,0):((d,)*4,(Q,0,0,0)),
        (2,1):((0,0,0,0),(Q//4,)*4),
        (3,0):((d,)*4,(5*Q//4,Q//4,Q//4,Q//4)),
        (3,1):((0,d,0,-d),(Q//4,)*4),
        (4,0):((2*d,0,d,d),(3*Q//2,Q//2,Q//2,Q//2)),
        (4,1):((0,d,0,-d),(Q//4,5*Q//4,Q//4,Q//4)),
    }
    lines = raw.decode('ascii').splitlines()
    need(len(lines)==15 and lines[-1]=='POLICY_PASS 14 168 2','native uniform policy complete synthetic receipt')
    checked = set()
    for line in lines[:-1]:
        rec,*values = line.split()
        mode,epoch,holding,*coords = map(int,values)
        key = mode,epoch,holding
        need(rec=='ROW' and len(coords)==18 and key not in checked and mode in (0,1) and (epoch,holding) in table,
             'native uniform policy unique observed control row')
        r,a = table[epoch,holding]
        units = allocate(r)
        rr,aa = 4*any(r),4*any(a)
        pp = 4 if mode==0 or units!=uniform(4) else 0
        need(tuple(coords)==(*[z for triple in zip(r,a,units) for z in triple],rr,aa,rr,aa,pp,pp),
             'native uniform policy exact removal, lookup, and later nonuniform allocation')
        checked.add(key)
    need(checked=={(mode,e,h) for mode in (0,1) for e,h in table},'native uniform policy controls complete')
    return {'published_rows':14,'numeric_coordinates':168,'refused_contracts':2}
