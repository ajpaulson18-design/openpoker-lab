"""Independent full52 sampled wire and physical storage verification.

Verify every mathematical byte against the Fraction walk and integer Stage,
then independently re-encode the physical tape and storage ledger. The
legacy verifier is rebound only to the full52 literal chance law.
"""
from copy import deepcopy
from hashlib import sha256
from types import FunctionType
import struct

from scripts.forecast_role_proof11_t56_compact_append import decode, encode
from tests import role_proof11_expanded_wire_reference as fixed
from tests.role_proof11_t56_native_compact_append_reference import complete
from tests.role_full52_sampled_reference import (EPOCHS, RUNOUTS, NORMALIZER, SEEDS, Trace52,
                                                Fixture52, expected_training, select)
from tests.virtual_role_walk_reference import need

RECORD = 296
WORK = 16 * RECORD + 512
RELEASE = 1600 * WORK
COMMON = 'budget32 fixed full52 expanded version/profile/lifetime/start'

def with_values(fn, **values):
    return FunctionType(fn.__code__, {**fn.__globals__, **values}, fn.__name__)

def forecast():
    model = deepcopy(fixed.forecast())
    cold = model['cold']
    need((cold['reads']-cold['lookups'])*WORK == RELEASE, 'full52 exact shared release')
    cold['reads'] = cold['lookups']
    cold['work'] -= RELEASE
    model['component_costs']['backing'] -= RELEASE
    for key in ('work', 'component', 'role_combined'):
        model[key] -= RELEASE
    model['role_headroom'] += RELEASE
    need(model['work'] == 180331792 and model['role_combined'] == 66333168
         and sum(model['component_costs'].values()) == model['component'],
         'full52 complete composed admission')
    return model

def request(seed, count=EPOCHS, profile=5, start=0):
    need(len(seed)==32, 'full52 exact seed extent')
    return b'OPLR9I12'+struct.pack('<4Q',1,profile,count,start)+seed

def header(*limits):
    h=list(fixed.header_for(*limits))
    cap=limits[0] if limits else forecast()['cold']['lookups']
    h[1]=5
    h[4]-=cap*WORK
    h[12]-=cap*WORK
    return tuple(h)

def unique(raw, magic):
    at=raw.rfind(magic)
    need(at>=0 and raw.find(magic)==at, 'full52 unique storage marker')
    return at+8

def reheader(raw, limits=()):
    result=bytearray(raw)
    result[:8]=b'OPLR9E12'
    struct.pack_into('<20Q',result,8,*header(*limits))
    return result

def verify_training(raw, physical, spool, seed, reference, policy, fixture):
    model=forecast()
    need(raw==spool and raw[:8]==b'OPLR9E12' and raw[-24:-16]==b'OPLR9F12'
         and struct.unpack_from('<20Q',raw,8)==header() and raw[168:200]==seed
         and len(physical)<=model['cold']['file_bytes'], 'full52 actual admitted native domain and spool')
    cursor=0
    records=[]
    while cursor<len(physical):
        value,end=decode(physical,cursor)
        need(end>cursor and encode(value)==physical[cursor:end] and len(value)==RECORD,
             'full52 canonical compact frame')
        records.append(value)
        need(len(records)<=model['cold']['writes'], 'full52 bounded compact record census')
        cursor=end
    tape=b''.join(records)
    normal=bytearray(raw)
    normal[:8]=b'OPLR9E09'
    normal[-24:-16]=b'OPLR9F09'
    struct.pack_into('<20Q',normal,8,*fixed.header_for())
    cold=unique(raw,b'OPLCRB01')
    append=unique(raw,b'OPLCRA01')
    ledger=struct.unpack_from('<18Q',raw,cold)
    reads,writes,visible=ledger[6],ledger[8],ledger[12]
    need(reads<=ledger[2]<=model['cold']['reads'] and writes==len(records)
         and ledger[9]==ledger[14]==len(physical), 'full52 actual shared physical bounds')
    for i,v in ((7,reads*RECORD),(9,len(tape)),(14,len(tape))):
        struct.pack_into('<Q',normal,cold+i*8,v)
    reserve=cold+22*8
    actual=struct.unpack_from('<11Q',raw,reserve)
    need(actual[0]==model['cold']['work'] and actual[5]==model['cold']['reads'],
         'full52 actual shared backing reservation')
    struct.pack_into('<Q',normal,reserve,actual[0]+RELEASE)
    struct.pack_into('<Q',normal,reserve+5*8,actual[5]+1600)
    struct.pack_into('<2Q',normal,append+16,len(tape),visible*RECORD)
    normal=bytes(normal)
    check=with_values(fixed.verify_training,TraceExpanded=Trace52,RUNOUTS=RUNOUTS,select=select)
    receipt,checkpoint,policy=check(normal,tape,normal,seed,reference,policy,fixture)
    compact=with_values(complete,EPOCHS=EPOCHS,forecast=fixed.forecast)
    expected,expected_tape,metrics=compact(normal,tape,receipt['rows'])
    expected=reheader(expected)
    expected[-24:-16]=b'OPLR9F12'
    struct.pack_into('<Q',expected,reserve,model['cold']['work'])
    struct.pack_into('<Q',expected,reserve+5*8,model['cold']['reads'])
    need(bytes(expected)==raw and expected_tape==physical and metrics['records_read']==reads,
         'full52 exact reconstructed complete native compact stream and backing')
    receipt.update(native_sha256=sha256(raw).hexdigest(),physical_sha256=sha256(physical).hexdigest(),
                   append_file_bytes=len(physical),physical=metrics,
                   sampled_boards=[row['board'] for row in reference['epochs']],
                   private_tickets=[row['private_ticket'] for row in reference['epochs']],
                   showdown_signs=[row['showdown_sign'] for row in reference['epochs']])
    return receipt,checkpoint,policy

def quota(label,fixture):
    expected=with_values(fixed.control_expected,TraceExpanded=Trace52)
    receipt,wire,backing,reason=expected(label,SEEDS[1],fixture)
    frames=[encode(backing[i:i+RECORD]) for i in range(0,len(backing),RECORD)]
    need(receipt[11]%RECORD==0 and receipt[12]==len(backing), 'full52 expected refusal span')
    physical=b''.join(frames)
    committed=sum(map(len,frames[:receipt[11]//RECORD]))
    receipt=(*receipt[:11],committed,len(physical),receipt[13])
    lines=(b'BUDGET32_REFUSAL '+b' '.join(str(v).encode() for v in receipt),reason.encode())
    return bytes(reheader(wire,fixed.CONTROL_QUOTAS[label])),physical,lines,receipt

def frontdoor():
    seed=SEEDS[0]
    return [('wrong-profile',request(seed,profile=4),COMMON),
            ('wrong-count',request(seed,count=5),COMMON),
            ('wrong-start',request(seed,start=1),COMMON),
            ('wrong-version',request(seed)[:8]+struct.pack('<Q',2)+request(seed)[16:],COMMON),
            ('unknown-seed',request(bytes([1])*32),'budget32 fixed study seed'),
            ('trailing',request(seed)+b'\0','role input trailing bytes'),
            ('existing-scratch',request(seed),'budget32 fresh bounded scratch directory'),
            *[(f'old-wire-{i}',f'OPLR9I{i:02d}'.encode()+request(seed)[8:],'role input version magic')
              for i in (7,8,9,10,11)]]

def matrix(observe):
    fixture=Fixture52()
    runs=[]
    for index,seed in enumerate(SEEDS):
        ref,policy=expected_training(seed,fixture)
        out,err,files=observe(f'seed{index}',request(seed))
        need(not err and set(files)=={'rows.bin','wire.bin'}, 'full52 actual successful artifacts')
        result,checkpoint,saved=verify_training(out,files['rows.bin'],files['wire.bin'],seed,ref,policy,fixture)
        runs.append({**result,'reference':ref})
    # The fixed seed suite must exercise all blocker-compatible pairs, all
    # showdown signs that appear in the sampled trajectories, and non-proof cards.
    pairs={tuple(epoch['holding_indices']) for run in runs for epoch in run['reference']['epochs']}
    boards={tuple(board) for run in runs for board in run['sampled_boards']}
    need(pairs=={tuple(row[:2]) for row in fixture.game.pairs} and len(boards)>80,
         'full52 nontrivial physical range and board coverage')
    refused=[]
    for label in fixed.CONTROL_QUOTAS:
        wire,physical,lines,receipt=quota(label,fixture)
        out,err,files=observe(label,request(SEEDS[1]),'--'+label,2)
        need(not out and tuple(err.splitlines())==lines
             and files=={'rows.bin':physical,'wire.bin':wire}, 'full52 exact quota first refusal '+label)
        refused.append({'label':label,'receipt':receipt,'diagnostic':lines[1].decode()})
    fronts=[]
    for label,given,reason in frontdoor():
        out,err,files=observe(label,given,None,2)
        need(not out and err.splitlines()==[reason.encode()]
             and files==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'full52 actual frontdoor '+label)
        fronts.append({'label':label,'diagnostic':reason})
    out,err,files=observe('wrong-deck',request(SEEDS[0]),'--wrong-deck',2)
    reason='role epoch same eager Catalog/History/range owner required'
    need(not out and err.splitlines()==[reason.encode()] and files=={'rows.bin':b''},
         'full52 reduced chance deck rejected despite matching weighted ranges')
    fronts.append({'label':'wrong-deck','diagnostic':reason})
    return {'scope':fixture.census,'reservation':forecast(),'training':runs,'refusals':refused,
            'frontdoor':fronts,'distinct_sampled_boards':len(boards),'quality_evaluated':False,
            'quality_gate':None,'full_nlhe_quality_claim':False}
