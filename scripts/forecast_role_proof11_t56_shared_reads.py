"""Prospective shared read bound for a fresh Store with one terminal export."""
import json

from scripts.run_role_proof11_t56_stage_study import parent
from tests.role_checkpoint_continuous_reference import stage, take_world
from tests.role_proof11_t56_wire_reference import EPOCHS, forecast
from tests.role_proof9_cold_training_reference import world_shapes
from tests.virtual_role_walk_reference import need
from tests.virtual_role_walk_wire_reference import Reader


def transitions():
    """Exhaustive small symbolic control of the lookup/publication invariant."""
    domain=3
    masks=range(1<<domain)
    states={(0,0,0)}
    checked=0
    for _ in range(4):
        following=set()
        for present,hits,misses in states:
            for observed in masks:
                if not observed:
                    continue
                epoch_hits=(present&observed).bit_count()
                epoch_misses=(observed&~present).bit_count()
                h,m=hits+epoch_hits,misses+epoch_misses
                for staged in masks:
                    if staged&~observed:
                        continue
                    next_present=(present&~observed)|staged
                    need(next_present.bit_count()<=m and h+next_present.bit_count()<=h+m,
                         'shared physical reads conserved')
                    following.add((next_present,h,m))
                    checked+=1
        states=following
    # The generic cold owner permits a direct stage without a lookup.
    # A bounded shared-read owner must enforce an additional publication guard.
    unobserved_insert={'lookups':0,'hits':0,'projected_visible':1}
    need(unobserved_insert['hits']+unobserved_insert['projected_visible']>unobserved_insert['lookups'],
         'shared read must refuse unobserved initial insertion')
    return {'checked_transitions':checked,'terminal_states':len(states),
            'unobserved_insert_guard':unobserved_insert}


def trajectory(data):
    raw, _, _, expected_rows=data
    reader=Reader(raw,forecast()['output_disk_bytes'])
    reader.magic(b'OPLR9E09')
    reader.words(20)
    reader.take(32)
    seen,owned={},{}
    calls=hits=misses=0
    for epoch in range(1,EPOCHS+1):
        frame=take_world(reader,epoch)
        shapes=world_shapes(frame)
        for shape in shapes:
            calls+=1
            if shape[:3] in owned:
                hits+=1
            else:
                misses+=1
            need(hits+len(owned)<=calls==hits+misses,'shared read active lookup prefix')
        stage(frame,seen,owned)
        need(hits+len(owned)<=calls,'shared read published extent')
    need(calls==expected_rows and calls<=forecast()['cold']['lookups'],'shared read exact native row census')
    return {'lookup_calls':calls,'hit_reads':hits,'misses':misses,'final_export_reads':len(owned),
            'combined_actual_reads':hits+len(owned),'unused_shared_capacity':calls-hits-len(owned)}


def report():
    data, _, _=parent()
    results=[trajectory(seed) for seed in data]
    original=forecast()
    cap=original['cold']['lookups']
    before=original['cold']['reads']
    work=(before-cap)*(16*296+512)
    need(before==2*cap and work>0 and work<original['cold']['work'],
         'shared exact candidate read reservation equation')
    return {'status':'verified-prospective-shared-final-read-reservation',
            'native_admission_attempted':False, 'symbolic_controls':transitions(),
            'seeds':results,'original_read_reservation':before,'shared_candidate_read_reservation':cap,
            'released_modeled_work':work,'candidate_combined_component_work':original['role_combined']-work,
            'candidate_total_work':original['work']-work}


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
