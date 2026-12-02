"""Independent exact native shared-read feature verification."""
from copy import deepcopy
from hashlib import sha256
import struct

from scripts.forecast_role_proof11_t56_compact_append import encode
from tests.opponent_role_epoch_reference import allocate
from tests.role_proof11_sampled_reference import SEEDS
from tests.role_proof11_t56_wire_reference import CONTROL_QUOTAS, forecast as fixed_forecast, frontdoor, request
from tests.role_proof11_t56_native_compact_append_reference import complete, quota
from tests.virtual_role_walk_reference import D,Q,need

RECORD_WORK=16*296+512


def forecast():
    result=deepcopy(fixed_forecast())
    cold=result['cold']
    released=(cold['reads']-cold['lookups'])*RECORD_WORK
    need(released==8396800,'shared exact release of composed forecast')
    cold['reads']=cold['lookups']
    cold['work']-=released
    result['component_costs']['backing']-=released
    result['component']-=released
    result['role_combined']-=released
    result['role_headroom']+=released
    result['work']-=released
    need(sum(result['component_costs'].values())==result['component'] and
         result['role_combined']==66477552 and result['work']==200779744,
         'shared exact composed reservation')
    return result


def wire_header(wire, cap):
    need(wire[:8]==b'OPLR9E10','shared explicit compact parent wire')
    result=bytearray(wire)
    result[:8]=b'OPLR9E11'
    header=list(struct.unpack_from('<20Q',result,8))
    released=cap*RECORD_WORK
    header[4]-=released
    header[12]-=released
    struct.pack_into('<20Q',result,8,*header)
    return result


def expected(raw, backing, rows):
    before, physical, metrics=complete(raw,backing,rows)
    proposal=forecast()
    result=wire_header(before,proposal['cold']['lookups'])
    need(result[-24:-16]==b'OPLR9F10','shared compact terminal footer')
    result[-24:-16]=b'OPLR9F11'
    marker=before.rfind(b'OPLCRB01')
    need(before.find(b'OPLCRB01')==marker and marker>=0,'shared exact unique cold footer')
    offset=marker+8+22*8
    reserve=list(struct.unpack_from('<11Q',before,offset))
    model=proposal['cold']
    need(reserve[0]==model['work']+8396800 and reserve[4]==model['lookups'] and reserve[5]==3200,
         'shared complete original physical reserve')
    reserve[0]=model['work']
    reserve[5]=model['reads']
    struct.pack_into('<11Q',result,offset,*reserve)
    need(metrics['records_read']<=rows<=model['reads'],'shared independent actual read census')
    return bytes(result),physical,metrics


def controls(raw,err,physical):
    need(raw.splitlines()==[
        b'SHARED_CONTROL admission 4 4 3',
        b'SHARED_CONTROL saturated 4 324 218',
        b'SHARED_CONTROL no-credit 0 49',
        b'SHARED_CONTROL hit-credit 49 106',
        b'SHARED_CONTROL early-export 49 0',
        b'SHARED_CONTROL short-write 123 49 1',
        b'SHARED_CONTROL short-read 48 49 0',
    ] and not err,'shared exact closed native control output')
    def image(shape,regret):
        payload=b''.join(r.to_bytes(48,'little',signed=True)+struct.pack('<2Q',Q if i==0 else 0,p)
                         for i,(r,p) in enumerate(zip(regret,allocate(regret))))
        return struct.pack('<5Q',*shape)+payload+bytes(296-40-len(regret)*64)
    a=encode(image((0,0,0,0,2),(0,0)))
    b=encode(image((1,1,1,1,3),(0,0,0)))
    update=encode(image((0,0,0,0,2),(D,-D)))
    need(physical=={'saturated.bin':a+b+update+b,'no-credit.bin':a,'hit-credit.bin':a+b,
        'early-export.bin':a,'short-write.bin':a+b+update[:17],'short-read.bin':a[:-1]},
        'shared exact control private and published backing')
    return {'admission_refusals':4,'saturated_reads':4,'publication_refusals':2,
            'physical':{name:{'bytes':len(value),'sha256':sha256(value).hexdigest()} for name,value in sorted(physical.items())}}


def new_query(raw):
    return b'OPLR9I11'+raw[8:]


def matrix(observe,data,fixture):
    control=controls(*observe('controls','owner-controls',None))
    training=[]
    for i,(raw,backing,_,rows) in enumerate(data):
        wire,physical,metrics=expected(raw,backing,rows)
        actual,err,files=observe('trainer',f'seed{i}',new_query(request(SEEDS[i])))
        need(not err and actual==wire and files=={'rows.bin':physical,'wire.bin':wire},
             'shared exact full native wire and physical parity')
        training.append({'seed_index':i,'wire_sha256':sha256(wire).hexdigest(),
                         'row_visits':rows,'physical':metrics})
    refused=[]
    for label,limits in CONTROL_QUOTAS.items():
        wire,physical,lines,receipt=quota('compact',label,SEEDS[1],fixture)
        cap=limits[0]
        predicted=bytes(wire_header(wire,cap))
        out,err,files=observe('trainer',label,new_query(request(SEEDS[1])),'--'+label,2)
        need(not out and tuple(err.splitlines())==lines and files=={'rows.bin':physical,'wire.bin':predicted},
             'shared exact first native quota refusal '+label)
        refused.append({'label':label,'receipt':receipt,'diagnostic':lines[1].decode()})
    front=[]
    for label,given,reason in frontdoor():
        query=given if label=='wrong-magic' else new_query(given)
        out,err,files=observe('trainer',label,query,None,2)
        need(not out and err.splitlines()==[reason.encode()] and
             files==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'shared exact malformed request refusal '+label)
        front.append({'label':label,'diagnostic':reason})
    for label,tag in (('old-fixed','OPLR9I09'),('old-compact','OPLR9I10')):
        query=tag.encode()+request(SEEDS[0])[8:]
        out,err,files=observe('trainer',label,query,None,2)
        need(not out and err.splitlines()==[b'role input version magic'] and not files,
             'shared reject foreign wire before scratch creation')
        front.append({'label':label,'diagnostic':'role input version magic'})
    return {'owner_controls':control,'training':training,'quota_refusals':refused,'request_refusals':front,
            'native_T56_admitted':True,'complete_unique_training_epochs':168,
            'reservation':forecast(),'quality_evaluated':False,'full_nlhe_quality_claim':False}
