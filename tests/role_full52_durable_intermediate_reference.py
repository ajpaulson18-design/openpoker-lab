"""Independently remove only terminal export from the exact full52 T16 witness.

The pinned I15 terminal continuation is revalidated with the literal Python
trajectory. I16's expected bytes keep every world and persistent generation,
changing only the wire identity and analytically removed export and framing
costs. The absent terminal image is integral to the expected complete wire.
"""
from copy import deepcopy
from hashlib import blake2b
import struct

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_full52_durable_training_native as parent
from tests.role_checkpoint_continuous_reference import take_world
from tests.role_full52_durable_native_reference import (
    CAP_ROWS,CAP_SLOTS,OUTPUT_CAP,QUOTAS,RECORD_WORK,
    digest,image,inventory,manifest,model,request,trajectory,verify_training,
)
from tests.role_full52_durable_batch_reference import pinned_native
from tests.role_full52_durable_phase_reference import timing
from tests.role_full52_suit_orbit_sampled_reference import FixtureOrbit
from tests.virtual_joint_two_epoch_forecast_reference import copy
from tests.virtual_role_walk_reference import need
from tests.virtual_role_walk_wire_reference import Reader


SLOT_COPY=copy(649)+copy(382)+8


def words(values):
    return struct.pack('<'+'Q'*len(values),*values)


def intermediate_model(previous):
    terminal=model(32,previous)
    result=deepcopy(terminal)
    r,s,_,_=QUOTAS[32]
    indexed,live=len(previous[0]),len(previous[1])
    slots=sum(row[0][4] for row in previous[1].values())
    index_upper=min(CAP_ROWS,indexed+r)
    live_upper=min(index_upper,live+r)
    slots_upper=min(CAP_SLOTS,slots+s)
    delta_cold=live*RECORD_WORK+256+128*index_upper
    delta_store=128+256*live_upper+slots_upper*SLOT_COPY
    delta_component=delta_store+delta_cold
    delta_parent=128*live_upper+64*slots_upper
    delta_output=56+40*live_upper+64*slots_upper
    cold=result['cold']
    need(cold['read_records']==r+live and cold['export_rows']==live_upper and
         cold['export_calls']==1 and result['component_costs']['export']==delta_store,
         'intermediate exact terminal export reservation geometry')
    cold.update(work=cold['work']-delta_cold,read_records=r,export_rows=0,export_calls=0)
    result['component_costs']['export']=0
    result['component_costs']['backing']-=delta_cold
    result['role_combined']-=delta_component
    header=list(terminal['header'])
    header[4]-=delta_component+delta_parent+32*delta_output
    header[7]-=delta_output
    header[12]-=delta_component
    header[13]-=delta_parent
    result['header']=tuple(header)
    need(sum(result['component_costs'].values())==header[12] and
         all(0<a<=b for a,b in zip(header[4:15],terminal['header'][4:15])),
         'intermediate exact reduced composed reservation')
    delta={'cold_work':delta_cold,'store_work':delta_store,'component_work':delta_component,
           'parent_work':delta_parent,'output_bytes':delta_output,'read_records':live,
           'total_work':delta_component+delta_parent+32*delta_output}
    return result,delta


def expected_wire(raw,physical,candidate,data,fixture):
    """Revalidate the entire I15 literal trajectory and reconstruct exact I16."""
    prior=data['snapshots'][32]
    target=data['snapshots'][48]
    terminal=verify_training(raw,physical,raw,candidate,data,32,fixture)
    reduced,reservation_delta=intermediate_model(prior)
    n,k,j=terminal['live'],terminal['live_slots'],terminal['indexed']
    _,_,live_bytes,_=manifest(data['seed'],48,target)
    delta_cold=n*RECORD_WORK+256+128*j
    delta_store=128+256*n+k*SLOT_COPY
    delta_component=delta_cold+delta_store+256
    delta_parent=512+128*n+64*k
    delta_output=56+40*n+64*k

    reader=Reader(raw,terminal['model']['header'][7])
    reader.magic(b'OPLR9E15')
    header=reader.words(20)
    seed=reader.take(32)
    need(header==terminal['model']['header'] and seed==data['seed'],
         'intermediate exact authenticated terminal header')
    reader.magic(b'OPLRDP01')
    plan=list(reader.words(13));trusted=reader.take(64)
    need(plan[2]==1 and trusted==manifest(seed,32,prior)[1],
         'intermediate exact terminal schedule and independently trusted predecessor')
    plan[2]=0
    out=bytearray(b'OPLR9E16'+words(reduced['header'])+seed+b'OPLRDP01'+words(plan)+trusted)

    for epoch in range(33,49):
        out.extend(take_world(reader,epoch))
    expected=target[1]
    removed_start=reader.at
    checkpoint_hash,policy_hash=image(reader,48,expected)
    need(reader.at-removed_start==delta_output and
         checkpoint_hash==terminal['checkpoint_sha256'] and policy_hash==terminal['policy_sha256'],
         'intermediate exact removed terminal image length and identity')

    reader.magic(b'OPLRDR01')
    receipt=list(reader.words(36))
    need((receipt[16],receipt[17],receipt[18])==(1,n,k),
         'intermediate exact terminal Store export ledger')
    receipt[0]-=256
    receipt[9]-=delta_store
    receipt[16:19]=[0,0,0]
    out.extend(b'OPLRDR01'+words(receipt))

    reader.magic(b'OPLR32S1')
    out.extend(b'OPLR32S1'+reader.take(12*8))
    reader.magic(b'OPLRSR16')
    out.extend(b'OPLRSR16'+reader.take((4*16+2)*8))
    reader.magic(b'OPLCRB01')
    cold=list(reader.words(18));metrics=reader.take(4*8)
    reserve=list(reader.words(11))
    need((cold[15],cold[16])==(1,n) and (reserve[7],reserve[8])==
         (terminal['model']['cold']['export_rows'],1),
         'intermediate exact terminal cold export census')
    cold[0]-=delta_cold
    cold[6]-=n
    cold[7]-=live_bytes
    cold[15:17]=[0,0]
    reserve[0]-=reservation_delta['cold_work']
    reserve[5]-=reservation_delta['read_records']
    reserve[7:9]=[0,0]
    cold_keys=('work','metadata_bytes','numeric_bytes','file_bytes','lookup_calls','read_records',
               'write_records','export_rows','export_calls','codec_work','backing_bytes')
    need(tuple(reserve)==tuple(reduced['cold'][key] for key in cold_keys),
         'intermediate independent exact reduced cold reservation')
    out.extend(b'OPLCRB01'+words(cold)+metrics+words(reserve))

    reader.magic(b'OPLCRA01')
    append=list(reader.words(4));append[0]-=n
    out.extend(b'OPLCRA01'+words(append))
    reader.magic(b'OPLRDB01')
    out.extend(b'OPLRDB01'+reader.take(14*8+64))
    reader.magic(b'OPLR9F15')
    parent_work,length=reader.words(2);reader.end()
    need((parent_work,length)==(terminal['parent_work'],len(raw)),
         'intermediate original exact terminal output footer')
    out.extend(b'OPLR9F16'+words((parent_work-delta_parent,length-delta_output)))
    wire=bytes(out)
    need(len(wire)==length-delta_output and len(wire)<=reduced['header'][7]
         and cold[0]<=reduced['cold']['work']
         and terminal['component_work']-delta_component<=reduced['header'][12]
         and parent_work-delta_parent<=reduced['header'][13],
         'intermediate exact reduced actual work, output bytes and preflight')
    actual_delta={'cold_work':delta_cold,'store_work':delta_store,'role_work':256,
                  'component_work':delta_component,'parent_work':delta_parent,
                  'output_bytes':delta_output,'reads':n,'read_bytes':live_bytes,
                  'read_seeks':n}
    report={'start':32,'end':48,'model':reduced,'actual_visits':terminal['actual_visits'],
            'indexed':j,'live':n,'live_slots':k,'terminal_export':False,
            'retained_policy_sha256':policy_hash,'terminal_checkpoint_sha256':checkpoint_hash,
            'physical_sha256':terminal['physical_sha256'],'manifest_digest':terminal['manifest_digest'],
            'cold_digest':terminal['cold_digest'],'raw_sequence_sha256':terminal['raw_sequence_sha256'],
            'terminal_wire_sha256':digest(raw),'wire_sha256':digest(wire),
            'output_bytes':len(wire),'component_work':terminal['component_work']-delta_component,
            'parent_work':parent_work-delta_parent,'history_work':terminal['history_work'],
            'cold_receipt':tuple(cold),'batch_receipt':terminal['batch_receipt'],
            'typed_cells':terminal['typed_cells'],'peak_cells':terminal['peak_cells'],
            'reservation_delta':reservation_delta,'actual_delta':actual_delta}
    return wire,report


def pinned():
    """Return seed-index keyed exact terminal/intermediate cases and parent pin."""
    _,packet,_=archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_durable_training_native1.py.txt')
    files=packet['observations']
    report=files['normal/result.json']
    need(report==files['optimized/result.json'] and digest(report)==parent.REPORT,
         'intermediate pinned independently verified terminal matrix')
    results={}
    fixture=FixtureOrbit()
    prior_archive=pinned_native()

    def members(prefix):
        return {name[len(prefix):]:raw for name,raw in files.items() if name.startswith(prefix)}
    for seed_index in range(3):
        label=f'normal/seed{seed_index}-resume'
        before=members(label+'-before/')
        final=members(label+'-after/')
        need(set(before)=={'rows.bin','manifest32.bin','wire32.bin'} and
             set(final)==set(before)|{'manifest48.bin','wire48.bin'} and
             final['rows.bin'].startswith(before['rows.bin']) and
             all(final[name]==before[name] for name in ('manifest32.bin','wire32.bin')) and
             final['wire48.bin']==files[label+'/stdout.bin'] and not files[label+'/stderr.bin'],
             'intermediate complete pinned predecessor and terminal artifact inventory')
        data=trajectory(seed_index,fixture,prior_archive)
        seed=data['seed']
        previous=data['snapshots'][32]
        trusted=manifest(seed,32,previous)[1]
        need(previous[3]==before['rows.bin'] and manifest(seed,32,previous)[0]==before['manifest32.bin'],
             'intermediate exact independently constructed predecessor backing and manifest')
        first_label=f'normal/seed{seed_index}-fresh'
        need(verify_training(before['wire32.bin'],before['rows.bin'],before['wire32.bin'],
                            before['manifest32.bin'],data,0,fixture)['wire_sha256']==
             digest(files[first_label+'/stdout.bin']),
             'intermediate independent complete pinned T32 fresh trajectory')
        terminal_request=request(seed,32,trusted)
        need(terminal_request==files[label+'-request.bin'],
             'intermediate independently constructed original terminal request')
        wire,proof=expected_wire(final['wire48.bin'],final['rows.bin'],final['manifest48.bin'],data,fixture)
        intermediate_request=b'OPLR9I16'+terminal_request[8:]
        results[seed_index]={'seed':seed.hex(),'before':before,
                             'terminal_request':terminal_request,'terminal_stdout':final['wire48.bin'],
                             'terminal_after':final,'intermediate_request':intermediate_request,
                             'intermediate_stdout':wire,'intermediate_after':{**final,'wire48.bin':wire},
                             'proof':proof}
    return results,digest(report)


def verify(case,raw,stderr,before,after,exit_code,*,mode='intermediate',timed=False):
    need(mode in ('terminal','intermediate'),'intermediate explicit output mode')
    need(exit_code==0 and before==case['before'] and raw==case[mode+'_stdout'] and
         after==case[mode+'_after'],'intermediate exact native streams and artifact parity '+mode)
    diagnostic=timing(stderr) if timed else None
    need(timed or not stderr,'intermediate untimed native emits no diagnostics')
    return {'mode':mode,'timed':timed,'exit':exit_code,'timing':diagnostic,
            'stdout_sha256':digest(raw),'before':inventory(before),'after':inventory(after)}


def refusal_cases(case):
    request=case['intermediate_request']
    return (
        ('old-magic',case['terminal_request'],case['before'],'role input version magic'),
        ('wrong-digest',request[:-64]+bytes(64),case['before'],'durable manifest trusted digest or extent'),
        ('unknown-suffix',request,{**case['before'],'rows.bin':case['before']['rows.bin']+b'\x01'},
         'cold batch exact input extent'),
        ('existing-candidate',request,case['intermediate_after'],'durable trainer existing prior and fresh candidate'),
    )


def matrix(observe):
    cases,parent_report=pinned()
    successful=[];refusals=[]
    for seed_index,case in cases.items():
        label=f'seed{seed_index}-intermediate'
        raw,stderr,after,code=observe(label,case['intermediate_request'],case['before'],0)
        observed=verify(case,raw,stderr,case['before'],after,code)
        successful.append({'seed':case['seed'],'seed_index':seed_index,'proof':case['proof'],'native':observed})
    for label,given,before,reason in refusal_cases(cases[0]):
        raw,stderr,after,code=observe(label,given,before,2)
        need(code==2 and not raw and before==after and stderr.splitlines()==[reason.encode('ascii')],
             'intermediate exact native refusal and complete unchanged input '+label)
        refusals.append({'name':label,'exit':code,'diagnostic':reason,'before':inventory(before),'after':inventory(after)})
    need(len(successful)==3 and len(refusals)==4,'intermediate complete seven-call matrix')
    return {'status':'verified-native-full52-uniform-orbit-durable-intermediate-T16',
            'parent_report_sha256':parent_report,'native_calls':7,'continuations':successful,
            'refusals':refusals,'terminal_export_removed':True,
            'native_equilibrium_quality_evaluated':False,'os_crash_durability_verified':False}
