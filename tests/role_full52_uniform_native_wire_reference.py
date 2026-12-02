"""Independent complete full-range T32 wire, numeric and compact append verifier."""
from hashlib import sha256
import struct

from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_role_walk_reference import D,Q
from tests import role_proof11_expanded_wire_reference as fixed
from tests.role_proof11_t56_native_compact_append_reference import complete
from tests.role_full52_native_wire_reference import with_values,unique
from tests.role_full52_uniform_forecast_reference import (forecast,header_for,virtual_fixed_forecast,
                                                         IDENTITY_WORK,RECORD_WORK)
from tests.role_full52_uniform_sampled_reference import (EPOCHS,RUNOUTS,NORMALIZER,SEEDS,HOLDINGS,Trace1326,
                                                       Fixture1326,AppendModel1326,record,expected_training,select)
from tests.virtual_role_walk_reference import need

RECORD=296
RELEASE=1600*RECORD_WORK
COMMON='budget32 fixed full52 uniform version/profile/lifetime/start'

KEY_BYTES = 32
HEADER = struct.Struct('<5Q')
WORD = struct.Struct('<Q')
WIDTHS = (48, 8, 8)
MAX_RECORD = KEY_BYTES + 1 + 4*sum(WIDTHS)


def encode(raw):
    need(len(raw) == RECORD, 'full-range compact reference fixed source record extent')
    actor, holding, ordinal, source, actions = HEADER.unpack_from(raw)
    need(actor < 2 and holding < HOLDINGS and ordinal >> 33 < 1105 and source < 388 and 2 <= actions <= 4
         and not any(raw[40+actions*64:]), 'full-range compact reference exact source shape and padding')
    cells = [(raw[at:at+48], raw[at+48:at+56], raw[at+56:at+64])
             for at in range(40,40+actions*64,64)]
    regrets = [int.from_bytes(cell[0],'little',signed=True) for cell in cells]
    averages = [WORD.unpack(cell[1])[0] for cell in cells]
    policy = tuple(WORD.unpack(cell[2])[0] for cell in cells)
    need((any(regrets) or any(averages)) and max(map(abs,regrets)) <= 16*EPOCHS*D
         and sum(averages) <= EPOCHS*Q and policy == allocate(regrets),
         'full-range compact reference exact retained families and policy')
    flags = int(any(regrets)) | 2*int(any(averages)) | 4*int(policy != uniform(actions))
    head = raw[:KEY_BYTES]+bytes((actions | (flags<<3),))
    return head+b''.join(cell[f] for cell in cells for f in range(len(WIDTHS)) if flags & (1<<f))


def decode(tape, start):
    need(0 <= start <= len(tape)-KEY_BYTES-1, 'full-range compact reference complete header')
    tag = tape[start+KEY_BYTES]
    actions, flags = tag & 7, tag >> 3
    need(2 <= actions <= 4 and flags < 8 and flags & 3, 'full-range compact reference canonical tag')
    cursor = start+KEY_BYTES+1
    end = cursor+actions*sum(width for f,width in enumerate(WIDTHS) if flags & (1<<f))
    need(end <= len(tape), 'full-range compact reference complete fields')
    raw = bytearray(tape[start:start+KEY_BYTES]+WORD.pack(actions))
    for share in uniform(actions):
        for index, width in enumerate(WIDTHS):
            if flags & (1<<index):
                raw.extend(tape[cursor:cursor+width])
                cursor += width
            else:
                raw.extend(WORD.pack(share) if index==2 else bytes(width))
    restored = bytes(raw)+bytes(RECORD-len(raw))
    need(cursor == end and encode(restored) == tape[start:end], 'full-range compact reference canonical retained data')
    return restored, end


def request(seed,count=EPOCHS,profile=6,start=0):
    need(type(seed) is bytes and len(seed)==32,'full-range exact seed extent')
    return b'OPLR9I13'+struct.pack('<4Q',1,profile,count,start)+seed

def fixed_header(*limits):
    return header_for(*limits,shared=False,identity=False)

def reheader(raw,limits=()):
    result=bytearray(raw)
    result[:8]=b'OPLR9E13'
    struct.pack_into('<20Q',result,8,*header_for(*limits))
    return result

def verify_training(raw,physical,spool,seed,reference,policy,fixture):
    model=forecast()
    need(raw==spool and raw[:8]==b'OPLR9E13' and raw[-24:-16]==b'OPLR9F13'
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
    check=with_values(fixed.verify_training,TraceExpanded=Trace1326,AppendModel=AppendModel1326,
                      RUNOUTS=RUNOUTS,NORMALIZER=NORMALIZER,select=select,forecast=virtual_fixed_forecast,
                      header_for=fixed_header)
    receipt,checkpoint,policy=check(normal,tape,normal,seed,reference,policy,fixture)
    compact=with_values(complete,EPOCHS=EPOCHS,forecast=virtual_fixed_forecast,encode=encode,decode=decode)
    expected,expected_tape,metrics=compact(normal,tape,receipt['rows'])
    expected=reheader(expected)
    expected[-24:-16]=b'OPLR9F13'
    struct.pack_into('<Q',expected,len(expected)-16,receipt['parent_work']+IDENTITY_WORK)
    struct.pack_into('<Q',expected,reserve,model['cold']['work'])
    struct.pack_into('<Q',expected,reserve+5*8,model['cold']['reads'])
    need(bytes(expected)==raw and expected_tape==physical and metrics['records_read']==reads
         and parent==receipt['parent_work']+IDENTITY_WORK,
         'full-range exact entire independent reconstructed compact wire and parent charge')
    receipt.update(native_sha256=sha256(raw).hexdigest(),physical_sha256=sha256(physical).hexdigest(),
                   append_file_bytes=len(physical),physical=metrics,parent_work=parent,
                   sampled_boards=[row['board'] for row in reference['epochs']],
                   private_tickets=[row['private_ticket'] for row in reference['epochs']],
                   showdown_signs=[row['showdown_sign'] for row in reference['epochs']])
    return receipt,checkpoint,policy

def quota(label,fixture):
    expect=with_values(fixed.control_expected,TraceExpanded=Trace1326,record=record,header_for=fixed_header)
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
    return [('wrong-profile',request(seed,profile=5),COMMON),
            ('wrong-count',request(seed,count=5),COMMON),('wrong-start',request(seed,start=1),COMMON),
            ('wrong-version',request(seed)[:8]+struct.pack('<Q',2)+request(seed)[16:],COMMON),
            ('unknown-seed',request(bytes([1])*32),'budget32 fixed study seed'),
            ('trailing',request(seed)+b'\0','role input trailing bytes'),
            ('existing-scratch',request(seed),'budget32 fresh bounded scratch directory'),
            *[(f'old-wire-{i}',f'OPLR9I{i:02d}'.encode()+request(seed)[8:],'role input version magic')
              for i in (7,8,9,10,11,12)]]

def matrix(observe):
    fixture=Fixture1326()
    runs=[]
    for index,seed in enumerate(SEEDS):
        ref,policy=expected_training(seed,fixture)
        out,err,files=observe(f'seed{index}',request(seed))
        need(not err and set(files)=={'rows.bin','wire.bin'},'full-range exact successful artifacts')
        result,checkpoint,saved=verify_training(out,files['rows.bin'],files['wire.bin'],seed,ref,policy,fixture)
        runs.append({**result,'reference':ref})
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
            'quality_gate':None,'full_nlhe_quality_claim':False}

if __name__=='__main__':
    fixture=Fixture1326()
    print(forecast()['work'])
    print([(label,quota(label,fixture)[3]) for label in fixed.CONTROL_QUOTAS])
