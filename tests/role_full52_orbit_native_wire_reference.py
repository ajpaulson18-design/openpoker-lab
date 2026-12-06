"""Independent complete full-range suit-tied T32 wire, numeric and compact append verifier."""
from hashlib import sha256
import struct
import json

from tests import role_proof11_expanded_wire_reference as fixed
from tests.role_proof11_t56_native_compact_append_reference import complete
from tests.role_full52_native_wire_reference import with_values,unique
from tests.role_full52_uniform_forecast_reference import (forecast as uniform_forecast,header_for as uniform_header,virtual_fixed_forecast,
                                                         IDENTITY_WORK,RECORD_WORK)
from tests.role_full52_uniform_sampled_reference import (EPOCHS,RUNOUTS,NORMALIZER,SEEDS,HOLDINGS,Trace1326,
                                                       Fixture1326,AppendModel1326,record,expected_training,select)
from tests.virtual_role_walk_reference import need
from tests.role_proof9_budget32_reference import ENCOUNTERS,ROWS
from tests.role_full52_suit_orbit_sampled_reference import FixtureOrbit,TraceOrbit,packed_key,coalescence
from tests.role_full52_uniform_native_wire_reference import encode as uniform_encode, decode as uniform_decode

# Charge and verify the separate orbit owner before normalizing the inherited wire.

RECORD=296
RELEASE=1600*RECORD_WORK
COMMON='budget32 fixed full52 uniform suit orbit version/profile/lifetime/start'

HEADER = struct.Struct('<5Q')
CARRIER_WORK = 4096
LOOKUP_WORK = 64
CURSOR_WORK = 288
CACHE_ENTRIES = 64


def orbit_reservation(rows,encounters):
    return EPOCHS*8*CARRIER_WORK+encounters*LOOKUP_WORK,rows*CURSOR_WORK


def forecast():
    model=uniform_forecast()
    own,history=orbit_reservation(ROWS,ENCOUNTERS)
    model['component_costs']['role']+=own
    model['component']+=own
    model['role_combined']+=own+history
    model['role_headroom']-=own+history
    model['role_extra_history']+=history
    model['history_work']+=history
    model['work']+=own+history
    model['entries']+=CACHE_ENTRIES
    model['payload_bits']+=64*CACHE_ENTRIES
    model['orbit']={'carrier_work':CARRIER_WORK,'lookup_work':LOOKUP_WORK,
                    'cursor_work':CURSOR_WORK,'cache_entries':CACHE_ENTRIES,
                    'max_carriers_per_world':8,'own_work':own,'history_work':history}
    need((model['work'],model['component'],model['role_combined'],model['history_work'],model['entries'],model['payload_bits'])==
         (228687632,63813744,68213744,6289280,645328,62807972),
         'orbit exact independently composed admission')
    caps=model['caps']
    for key in ('work','component','entries','payload_bits'):
        need(model[key]<=caps[key],'orbit unchanged composed '+key+' cap')
    need(model['role_combined']<=caps['component'] and model['history_work']<=caps['history'],
         'orbit unchanged role and history caps')
    need(sum(model['component_costs'].values())==model['component'],
         'orbit exact composed component reservation')
    return model


def header_for(*limits):
    h=list(uniform_header(*limits))
    own,history=orbit_reservation(limits[0],limits[2]) if limits else orbit_reservation(ROWS,ENCOUNTERS)
    h[1]=7;h[4]+=own+history;h[5]+=CACHE_ENTRIES;h[6]+=64*CACHE_ENTRIES
    h[10]+=history;h[12]+=own
    return tuple(h)


def encode(raw):
    actor,holding,ordinal,_,_=HEADER.unpack_from(raw)
    need(packed_key(actor,holding,ordinal)==(actor,holding,ordinal),
         'orbit retained compact row is the representative')
    return uniform_encode(raw)


def decode(tape,start):
    raw,end=uniform_decode(tape,start)
    need(encode(raw)==tape[start:end],'orbit compact canonical record')
    return raw,end


def expected_orbit(seed,fixture):
    traces=[]
    def make(seed,fixture):
        trace=TraceOrbit(seed,fixture);traces.append(trace);return trace
    ref,policy=with_values(expected_training,Trace1326=make)(seed,fixture)
    return ref,policy,traces[0]


def request(seed,count=EPOCHS,profile=7,start=0):
    need(type(seed) is bytes and len(seed)==32,'full-range exact seed extent')
    return b'OPLR9I14'+struct.pack('<4Q',1,profile,count,start)+seed

def fixed_header(*limits):
    return uniform_header(*limits,shared=False,identity=False)

def reheader(raw,limits=()):
    result=bytearray(raw)
    result[:8]=b'OPLR9E14'
    struct.pack_into('<20Q',result,8,*header_for(*limits))
    return result

def verify_training(raw,physical,spool,seed,reference,policy,fixture,trace=None):
    model=forecast()
    need(raw==spool and raw[:8]==b'OPLR9E14' and raw[-24:-16]==b'OPLR9F14'
         and struct.unpack_from('<20Q',raw,8)==header_for() and raw[168:200]==seed
         and len(physical)<=model['cold']['file_bytes'],'full-range exact admitted domain and complete spool')
    cursor=0;records=[]
    while cursor<len(physical):
        value,end=decode(physical,cursor)
        need(end>cursor and encode(value)==physical[cursor:end] and len(value)==RECORD,
             'full-range exact canonical compact frame')
        records.append(value)
        need(len(records)<=model['cold']['writes'],'full-range compact record census')
        cursor=end
    tape=b''.join(records)
    normal=bytearray(raw)
    normal[:8]=b'OPLR9E09';normal[-24:-16]=b'OPLR9F09'
    struct.pack_into('<20Q',normal,8,*fixed_header())
    parent=struct.unpack_from('<Q',raw,len(raw)-16)[0]
    need(IDENTITY_WORK<=parent<=model['parent_work'],'full-range exact additional parent identity bound')
    struct.pack_into('<Q',normal,len(raw)-16,parent-IDENTITY_WORK)
    carrier=trace if trace is not None else expected_orbit(seed,fixture)[2]
    encounters=reference['totals']['encounters']
    own_extra=LOOKUP_WORK*encounters+CARRIER_WORK*carrier.carrier_evaluations
    history_extra=CURSOR_WORK*reference['totals']['rows']
    role=unique(raw,b'OPLRRC01')
    own_actual=struct.unpack_from('<Q',raw,role)[0]
    history_actual=struct.unpack_from('<Q',raw,role+32*8)[0]
    need(own_actual>=own_extra and history_extra<=history_actual<=model['history_work'],
         'orbit exact own and bounded history charges')
    struct.pack_into('<Q',normal,role,own_actual-own_extra)
    struct.pack_into('<Q',normal,role+32*8,history_actual-history_extra)
    cold=unique(raw,b'OPLCRB01');append=unique(raw,b'OPLCRA01')
    ledger=struct.unpack_from('<18Q',raw,cold)
    reads,writes,visible=ledger[6],ledger[8],ledger[12]
    need(reads<=ledger[2]<=model['cold']['reads'] and writes==len(records)
         and ledger[9]==ledger[14]==len(physical),'full-range actual shared read and append bounds')
    for i,v in ((7,reads*RECORD),(9,len(tape)),(14,len(tape))):
        struct.pack_into('<Q',normal,cold+8*i,v)
    reserve=cold+22*8
    actual=struct.unpack_from('<11Q',raw,reserve)
    need(actual[0]==model['cold']['work'] and actual[5]==model['cold']['reads'],
         'full-range exact shared backing reservation')
    struct.pack_into('<Q',normal,reserve,actual[0]+RELEASE)
    struct.pack_into('<Q',normal,reserve+5*8,actual[5]+1600)
    struct.pack_into('<2Q',normal,append+16,len(tape),visible*RECORD)
    normal=bytes(normal)
    check=with_values(fixed.verify_training,TraceExpanded=TraceOrbit,AppendModel=AppendModel1326,
                      RUNOUTS=RUNOUTS,NORMALIZER=NORMALIZER,select=select,forecast=virtual_fixed_forecast,
                      header_for=fixed_header)
    receipt,checkpoint,policy=check(normal,tape,normal,seed,reference,policy,fixture)
    compact=with_values(complete,EPOCHS=EPOCHS,forecast=virtual_fixed_forecast,encode=encode,decode=decode)
    expected,expected_tape,metrics=compact(normal,tape,receipt['rows'])
    expected=reheader(expected)
    struct.pack_into('<Q',expected,role,own_actual)
    struct.pack_into('<Q',expected,role+32*8,history_actual)
    expected[-24:-16]=b'OPLR9F14'
    struct.pack_into('<Q',expected,len(expected)-16,receipt['parent_work']+IDENTITY_WORK)
    struct.pack_into('<Q',expected,reserve,model['cold']['work'])
    struct.pack_into('<Q',expected,reserve+5*8,model['cold']['reads'])
    need(bytes(expected)==raw and expected_tape==physical and metrics['records_read']==reads
         and parent==receipt['parent_work']+IDENTITY_WORK,
         'full-range exact entire independent reconstructed compact wire and parent charge')
    receipt.update(native_sha256=sha256(raw).hexdigest(),physical_sha256=sha256(physical).hexdigest(),
                   append_file_bytes=len(physical),physical=metrics,parent_work=parent,
                   component_work=receipt['component_work']+own_extra,orbit_actual_own_work=own_extra,
                   orbit_actual_history_work=history_extra,
                   sampled_boards=[row['board'] for row in reference['epochs']],
                   private_tickets=[row['private_ticket'] for row in reference['epochs']],
                   showdown_signs=[row['showdown_sign'] for row in reference['epochs']])
    return receipt,checkpoint,policy

def quota(label,fixture):
    expect=with_values(fixed.control_expected,TraceExpanded=TraceOrbit,record=record,header_for=fixed_header)
    receipt,wire,backing,reason=expect(label,SEEDS[1],fixture)
    frames=[encode(backing[i:i+RECORD]) for i in range(0,len(backing),RECORD)]
    need(receipt[11]%RECORD==0 and receipt[12]==len(backing),'full-range exact reduced-control append spans')
    physical=b''.join(frames)
    committed=sum(map(len,frames[:receipt[11]//RECORD]))
    receipt=(*receipt[:11],committed,len(physical),receipt[13])
    lines=(b'BUDGET32_REFUSAL '+b' '.join(str(v).encode() for v in receipt),reason.encode())
    return bytes(reheader(wire,fixed.CONTROL_QUOTAS[label])),physical,lines,receipt

def frontdoor():
    seed=SEEDS[0]
    return [('wrong-profile',request(seed,profile=6),COMMON),
            ('wrong-count',request(seed,count=5),COMMON),('wrong-start',request(seed,start=1),COMMON),
            ('wrong-version',request(seed)[:8]+struct.pack('<Q',2)+request(seed)[16:],COMMON),
            ('unknown-seed',request(bytes([1])*32),'budget32 fixed study seed'),
            ('trailing',request(seed)+b'\0','role input trailing bytes'),
            ('existing-scratch',request(seed),'budget32 fresh bounded scratch directory'),
            *[(f'old-wire-{i}',f'OPLR9I{i:02d}'.encode()+request(seed)[8:],'role input version magic')
              for i in (7,8,9,10,11,12,13)]]

def pinned_prospective():
    from scripts import joint_evidence_archive as archive
    from scripts import replay_joint_two_epoch_packet as helper
    from scripts import replay_role_full52_suit_orbit_study as study
    _,packet,_=archive.load(study.PACKET,helper,pin=study.PIN,version=study.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_suit_orbit_study1.py.txt')
    files=packet['observations']
    raw=files['normal/result.json']
    need(raw==files['optimized/result.json'] and sha256(raw).hexdigest()==study.REPORT,
         'orbit exact archived prospective study identity')
    return helper.decode(raw),study.REPORT


def matrix(observe):
    fixture=FixtureOrbit()
    runs=[]
    prospective,prospective_sha=pinned_prospective()
    physical_fixture=Fixture1326()
    for index,seed in enumerate(SEEDS):
        ref,policy,trace=expected_orbit(seed,fixture)
        out,err,files=observe(f'seed{index}',request(seed))
        need(not err and set(files)=={'rows.bin','wire.bin'},'full-range exact successful artifacts')
        result,checkpoint,saved=verify_training(out,files['rows.bin'],files['wire.bin'],seed,ref,policy,fixture,trace)
        physical_trace=Trace1326(seed,physical_fixture)
        for epoch in ref['epochs']:
            world=physical_trace.sample(epoch['epoch']-1)
            need((world.private_ticket,world.board_rank,list(world.holding_indices),list(world.board),world.showdown_sign)==
                 tuple(epoch[k] for k in ('private_ticket','board_rank','holding_indices','board','showdown_sign')),
                 'orbit original physical chance stream unchanged')
        need(trace.lookup_calls==result['rows'] and trace.carrier_evaluations<=8*EPOCHS and
             trace.peak_carrier_cache_entries<=8,'orbit independent bounded carrier cache')
        mapping=[[list(k),list(v)] for k,v in sorted(trace.physical_to_orbit.items())]
        mapping_sha=sha256(json.dumps(mapping,separators=(',',':')).encode()).hexdigest()
        previous=prospective['seeds'][index]
        need(previous['seed_index']==index and previous['prospective_orbit_trajectory']==ref
             and previous['quotient_policy_sha256']==sha256(saved).hexdigest()
             and previous['physical_to_orbit_sha256']==mapping_sha
             and previous['observation_key_lookups']==trace.lookup_calls
             and previous['canonical_carrier_evaluations']==trace.carrier_evaluations
             and previous['peak_carrier_cache_entries']==trace.peak_carrier_cache_entries
             and previous['quotient_observed_physical_keys']==len(trace.physical_to_orbit)
             and previous['quotient_observed_canonical_keys']==len(set(trace.physical_to_orbit.values()))
             and previous['quotient_trace_coalescence']==coalescence(trace.physical_to_orbit.keys()),
             'orbit complete independently reproduced pinned prospective trajectory')
        runs.append({**result,'reference':ref,
                     'pinned_prospective_trajectory_parity':True,
                     'quotient_observed_physical_keys':len(trace.physical_to_orbit),
                     'quotient_observed_canonical_keys':len(set(trace.physical_to_orbit.values())),
                     'physical_address_domain':6,'physical_chance_unchanged':True,
                     'physical_to_orbit_sha256':mapping_sha,
                     'quotient_trace_coalescence':coalescence(trace.physical_to_orbit.keys()),
                     'observation_key_lookups':trace.lookup_calls,
                     'canonical_carrier_evaluations':trace.carrier_evaluations,
                     'peak_carrier_cache_entries':trace.peak_carrier_cache_entries})
    pairs={tuple(epoch['holding_indices']) for run in runs for epoch in run['reference']['epochs']}
    boards={tuple(board) for run in runs for board in run['sampled_boards']}
    observed_hands={idx for pair in pairs for idx in pair}
    need(len(pairs)>=90 and len(boards)>=90 and max(observed_hands)>1024,
         'full-range nontrivial high holding index and physical board coverage')
    refused=[]
    for label in fixed.CONTROL_QUOTAS:
        wire,physical,lines,receipt=quota(label,fixture)
        out,err,files=observe(label,request(SEEDS[1]),'--'+label,2)
        need(not out and tuple(err.splitlines())==lines
             and files=={'rows.bin':physical,'wire.bin':wire},'full-range independent first quota refusal '+label)
        refused.append({'label':label,'receipt':receipt,'diagnostic':lines[1].decode()})
    fronts=[]
    for label,given,reason in frontdoor():
        out,err,files=observe(label,given,None,2)
        need(not out and err.splitlines()==[reason.encode()]
             and files==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'full-range native frontdoor '+label)
        fronts.append({'label':label,'diagnostic':reason})
    out,err,files=observe('wrong-range',request(SEEDS[0]),'--wrong-range',2)
    reason='role full52 uniform exact ordered weighted range identity'
    need(not out and err.splitlines()==[reason.encode()] and files=={'rows.bin':b''},
         'full-range exact canonical ordered range rejected with same normalizer')
    fronts.append({'label':'wrong-range','diagnostic':reason})
    return {'scope':fixture.census,'reservation':forecast(),'training':runs,'refusals':refused,
            'frontdoor':fronts,'distinct_sampled_boards':len(boards),'distinct_sampled_pairs':len(pairs),
            'distinct_sampled_holding_indices':len(observed_hands),'quality_evaluated':False,
            'quality_gate':None,'full_nlhe_quality_claim':False,
            'pinned_prospective_report_sha256':prospective_sha,
            'physical_address_domain':6,'row_identity':'joint own-holding and visible board suit representative'}

if __name__=='__main__':
    fixture=FixtureOrbit()
    print(forecast()['work'])
    print([(label,quota(label,fixture)[3]) for label in fixed.CONTROL_QUOTAS])
