"""Independent fixed leased-Catalog forecast and exact wire normalization."""
import struct
from scripts.run_role_proof9_scheduled_matrix import scheduled_forecast,scheduled_request,verify_scheduled
from tests.role_five_worlds_wire_reference import CATALOG_INIT,CATALOG_LOOKUP,ROWS_TOTAL,read_state
from tests.role_checkpoint_continuous_reference import stage,take_world
from tests.role_proof9_five_worlds_wire_reference import OUT
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need
from scripts.run_role_checkpoint_resume_matrix import sha

# Explicit 64-unit allowance for producing the combined immutable view.
LOOKUP=512+256*4+32*(ROWS_TOTAL+1).bit_length()+8+64
OLD_LOOKUP=CATALOG_LOOKUP-160
NEW_CATALOG=CATALOG_INIT+2*ROWS_TOTAL*LOOKUP


def forecast():
    previous=list(scheduled_forecast())
    previous[0]-=previous[5]-NEW_CATALOG
    previous[5]=NEW_CATALOG
    need(LOOKUP==1928 and NEW_CATALOG==3926088 and previous[0]==84858374,
         'leased exact independent complete forecast')
    return tuple(previous)


def request(seed,count=5,profile=2,start=0):
    return b'OPLR9I03'+scheduled_request(seed,count,profile,start)[8:]


def verify(raw,seed,scheduled_wire,old_wire,reference,policy):
    reader=Reader(raw,OUT)
    reader.magic(b'OPLR9E03')
    need(reader.words(20)==(1,2,0,5,*forecast()) and reader.take(32)==seed,
         'leased exact independently reduced admission')
    seen,owned={},{}
    rows=0
    for epoch in range(1,6):
        step=stage(take_world(reader,epoch),seen,owned)
        rows+=step[0]
    state=read_state(reader)
    need(state==owned,'leased exact staged final state')
    n=len(state)
    reader.magic(b'OPLRRC01')
    receipt_start=reader.at
    receipt=reader.words(36)
    new_lookups=rows+n
    old_lookups=3*rows+n
    new_work=CATALOG_INIT+new_lookups*LOOKUP
    old_work=CATALOG_INIT+old_lookups*OLD_LOOKUP
    need(receipt[24:26]==(new_work,new_lookups) and new_lookups<=2*ROWS_TOTAL and
         new_work<=NEW_CATALOG and raw[-24:-16]==b'OPLR9F03','leased exact reduced Catalog operations and footer')
    normalized=bytearray(raw)
    normalized[:8]=b'OPLR9E02'
    struct.pack_into('<16Q',normalized,40,*scheduled_forecast())
    struct.pack_into('<2Q',normalized,receipt_start+24*8,old_work,old_lookups)
    normalized[-24:-16]=b'OPLR9F02'
    need(bytes(normalized)==scheduled_wire,'leased complete exact scheduled historical wire except intended Catalog accounting')
    result,canonical=verify_scheduled(bytes(normalized),seed,old_wire,reference,policy)
    return {**result,'leased_normalized_sha256':sha(normalized),
            'catalog_lookups':new_lookups,'previous_catalog_lookups':old_lookups,
            'catalog_work':new_work,'previous_catalog_work':old_work},canonical
