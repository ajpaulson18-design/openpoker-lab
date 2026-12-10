"""Independent exact native read-only page-index request/response reference."""
from collections import defaultdict
from hashlib import sha256
import json
import struct

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_full52_authenticated_page_index_study as parent
from tests.role_full52_authenticated_page_index_reference import (
    Store,Ref,Page,NegativeFilter,FixtureOrbit,HOLDING_ROWS,HOLDING_INDEX,canonical_visible,
    digest as page_digest,PAGE_DOMAIN,FILTER_DOMAIN,REF_BYTES,FILTER_FRAME_BYTES,
    lookup,audit,read_words,packed,
)
from tests.virtual_role_walk_reference import need

OUTPUT_CAP=524288
REQUEST_CAP=8192


def digest(raw):return sha256(raw).hexdigest()


def words(values):return struct.pack('<'+'Q'*len(values),*values)


def exact_json(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()


def inventory(items):
    rows=[(k,len(v),digest(v)) for k,v in sorted(items.items())]
    return {'files':len(rows),'bytes':sum(r[1] for r in rows),'inventory_sha256':digest(exact_json(rows))}


def generation(raw,trust,epoch):
    need(len(raw)==FILTER_FRAME_BYTES and raw[:8]==b'OPLMPG01' and page_digest(raw,FILTER_DOMAIN)==trust,
         'native page reference authenticated generation frame')
    absolute,extent=read_words(raw,8,2)
    lo,hi,*agg=read_words(raw,56,10)
    root=Ref(raw[24:56],lo,hi,tuple(agg));root.check()
    need(absolute==epoch and 32<=epoch<=48 and 0<extent<=8*1024*1024 and root.agg[7]<=extent,
         'native page reference exact epoch and extent')
    member=NegativeFilter.reopen(raw,root,epoch,extent,trust)
    return root,extent,member


def pages(items):
    result={}
    for name,raw in items.items():
        if name.startswith('pages/'):
            mark=bytes.fromhex(name[6:-4])
            need(name.endswith('.bin') and len(mark)==32 and mark not in result,
                 'native page reference exact object filename')
            # Corrupt-page refusal controls deliberately retain mismatched bytes.
            result[mark]=raw
    return result


def query(groups,filter_mode):
    n=sum(len(keys) for _,_,keys in groups)
    need(1<=len(groups)<=17 and n<=400,'native page reference bounded query inventory')
    raw=bytearray(b'OPLMPQ01'+words((1,int(filter_mode),len(groups),n)))
    for epoch,trust,keys in groups:
        need(len(trust)==32,'native page reference fixed trusted digest')
        raw.extend(words((epoch,))+trust+words((len(keys),*keys)))
    need(len(raw)<=REQUEST_CAP,'native page reference bounded input')
    return bytes(raw)


def expected(items,groups,filter_mode,fixture,plan=None):
    store=Store(fixture,pages(items))
    raw=bytearray(b'OPLMPE01'+words((1,int(filter_mode),len(groups),sum(len(x[2]) for x in groups))))
    count=skips=false_positives=maximum=0
    backing=items['rows48.bin']
    for epoch,trust,keys in groups:
        frame=items[f'generation{epoch}.bin']
        root,extent,member=generation(frame,trust,epoch)
        need(extent<=len(backing),'native page reference trusted backing extent')
        store.open(root)
        raw.extend(b'OPLMGR01'+words((epoch,extent,len(keys)))+root.digest+words(root.agg))
        for key in keys:
            count+=1
            if filter_mode and not member.may_contain(key):
                entry=None;skips+=1
            else:
                entry,depth=lookup(store,root,key)
                maximum=max(maximum,depth)
                if filter_mode and entry is None:false_positives+=1
            if plan is not None:
                row=plan[count-1]
                need(row['generation']==epoch and row['key']==key and row['entry_wire']==(None if entry is None else entry.raw().hex()) and
                     row['descriptor']==(None if entry is None else list(entry.desc)) and
                     row['record_digest']==(None if entry is None else entry.record_digest.hex()),
                     'native page reference exact pinned actual Stage lookup plan')
            value=store.record(entry,backing[:extent],epoch)
            size=0 if value is None else entry.desc[6]
            status=0 if entry is None else (2 if value is not None else 1)
            raw.extend(words((key,status,size)))
            if entry is not None:raw.extend(entry.raw())
            if size:raw.extend(backing[entry.desc[5]:entry.desc[5]+size])
    if plan is not None:need(count==len(plan),'native page reference complete pinned actual lookup inventory')
    s=store.receipt
    receipt=(len(groups),len(groups)*FILTER_FRAME_BYTES,s['page_read_misses'],s['page_read_bytes'],s['page_cache_hits'],
             s['peak_cached_pages'],count,skips,false_positives,s['live_record_reads'],s['live_record_read_bytes'],maximum)
    raw.extend(b'OPLMRF01'+words(receipt))
    raw.extend(words((len(raw)+8,)))
    need(len(raw)<=OUTPUT_CAP and receipt[5]<=8 and maximum<=16,'native page reference bounded exact output and cache')
    return bytes(raw),receipt


def pinned():
    _,packet,_=archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_authenticated_page_index_study1.py.txt')
    files=packet['observations']
    original=files['normal/result.json']
    need(original==files['optimized/result.json'] and digest(original)==parent.REPORT,
         'native page exact independently verified paired handoff report')
    report=helper.decode(original)
    results={}
    for i,row in enumerate(report['seeds']):
        pre=f'normal/seed{i}/'
        opt=f'optimized/seed{i}/'
        items={k[len(pre):]:v for k,v in files.items() if k.startswith(pre)}
        expected_inv={x['name']:(x['bytes'],x['sha256']) for x in row['artifact_inventory']}
        need(items=={k[len(opt):]:v for k,v in files.items() if k.startswith(opt)} and
             {k:(len(v),digest(v)) for k,v in items.items()}==expected_inv,
             'native page exact complete paired immutable handoff bytes')
        plan=helper.decode(items['lookup-plan.json'])
        queries=defaultdict(list)
        for x in plan:queries[x['generation']].append(x['key'])
        trust={32:bytes.fromhex(row['prior_generation_digest'])}
        trust.update({x['epoch']:bytes.fromhex(x['root_bound_generation_digest']) for x in row['epochs']})
        need(sorted(queries)==list(range(32,48)) and len(plan)==row['normal_lookup_visits'],
             'native page exact actual 16-generation Stage lookup schedule')
        for epoch,mark in trust.items():
            need(page_digest(items[f'generation{epoch}.bin'],FILTER_DOMAIN)==mark,
                 'native page exact generation frame trusted identity')
        groups=tuple((e,trust[e],tuple(queries[e])) for e in range(32,48))
        results[i]={'items':items,'plan':plan,'groups':groups,'trust':trust,'seed':row['seed']}
    return results,digest(original)


def controls(case,fixture):
    items=case['items']
    trust=case['trust'][32]
    root,extent,member=generation(items['generation32.bin'],trust,32)
    store=Store(fixture,pages(items))
    entries,_,_,_=audit(store,root,items['rows48.bin'][:extent],32)
    root_page=store.open(root)
    need(not root_page.leaf,'native page nontrivial actual offpath corruption control')
    child=root_page.items[0]
    child_name='pages/'+child.digest.hex()+'.bin'
    raw=bytearray(items[child_name]);raw[-1]^=1
    offpath={**items,child_name:bytes(raw)}
    # Root-only read succeeds even with an inaccessible offpath object.
    yield 'offpath-root-only',offpath,((32,trust,()),),False,0,None,None
    yield 'access-corrupt-child',offpath,((32,trust,(child.lo,)),),False,2,'page reader authenticated immutable page bytes',None
    root_name='pages/'+root.digest.hex()+'.bin'
    raw=bytearray(items[root_name]);raw[-1]^=1
    yield 'corrupt-root',{**items,root_name:bytes(raw)},((32,trust,()),),False,2,'page reader authenticated immutable page bytes',None
    yield 'wrong-trusted-generation',items,((32,bytes(32),()),),False,2,'page reader authenticated generation frame',None
    raw=bytearray(items['generation32.bin']);raw[-1]^=1
    yield 'corrupt-filter-frame',{**items,'generation32.bin':bytes(raw)},((32,trust,()),),True,2,'page reader authenticated generation frame',None
    live=next(e for e in entries.values() if e.desc[7])
    raw=bytearray(items['rows48.bin']);raw[live.desc[5]]^=1
    yield 'access-corrupt-live-record',{**items,'rows48.bin':bytes(raw)},((32,trust,(live.key,)),),False,2,'page reader authenticated accessed live record',None
    truncated=items.copy();del truncated[child_name]
    yield 'access-missing-child',truncated,((32,trust,(child.lo,)),),False,2,'page reader regular nonsymlink artifact',None
    last=max((e for e in entries.values() if e.desc[7]),key=lambda e:e.desc[5]+e.desc[6])
    new_extent=last.desc[5]+last.desc[6]-1
    need(root.agg[7]<=new_extent<extent,'native page actual future-offset trusted extent control')
    frame=member.frame(root,32,new_extent)
    yield 'access-beyond-trusted-extent',{**items,'generation32.bin':frame},((32,page_digest(frame,FILTER_DOMAIN),(last.key,)),),False,2,'page reader accessed row outside trusted generation extent',None
    leaf=store.open(child)
    while not leaf.leaf:leaf=store.open(leaf.items[0])
    dup=Page(True,(leaf.items[0],*leaf.items[:-1]))
    ref,raw=dup.descriptor()
    frame=member.frame(ref,32,extent)
    changed={**items,'generation32.bin':frame,'pages/'+ref.digest.hex()+'.bin':raw}
    yield 'reauthenticated-duplicate-leaf',changed,((32,page_digest(frame,FILTER_DOMAIN),()),),False,2,'page reader strictly sorted disjoint page entries',None
    absent=next(e for e in entries.values() if not e.desc[7])
    unseen=None
    for h in HOLDING_ROWS:
        own,_=canonical_visible(h,())
        k=(0,HOLDING_INDEX[own],0)
        if k not in entries:
            fixture.compact_key(0,0,k[1]);unseen=packed(k);break
    need(unseen is not None and absent.key!=unseen,'native page actual legal unseen and known-absent keys')
    yield 'known-absent-and-unseen',items,((32,trust,(absent.key,unseen)),),True,0,None,None
    yield 'invalid-packed-key',items,((32,trust,(1<<56,)),),False,2,'page reader packed key extent',None
    yield 'old-request-magic',items,((32,trust,()),),False,2,'page reader named request magic/version',b'OPLMPQ00'


def matrix(observe):
    cases,pin=pinned()
    fixture=FixtureOrbit()
    successes=[];refusals=[]
    for i,case in cases.items():
        for filter_mode in (False,True):
            label=f'seed{i}-'+('filter' if filter_mode else 'plain')
            items=case['items'];groups=case['groups']
            given=query(groups,filter_mode)
            wanted,receipt=expected(items,groups,filter_mode,fixture,plan=case['plan'])
            raw,err,after,code=observe(label,given,items,0)
            need(code==0 and raw==wanted and not err and after==items,
                 'native page exact full query result, receipt and immutable artifact parity '+label)
            successes.append({'label':label,'seed':case['seed'],'filter':filter_mode,'receipt':receipt,
                              'stdout_sha256':digest(raw),'artifact_inventory':inventory(items)})
    for label,items,groups,filter_mode,status,reason,replacement in controls(cases[0],fixture):
        given=query(groups,filter_mode)
        if replacement is not None:given=replacement+given[8:]
        raw,err,after,code=observe(label,given,items,status)
        if status==0:
            wanted,receipt=expected(items,groups,filter_mode,fixture)
            need(code==0 and raw==wanted and not err and after==items,
                 'native page exact scope/absence success '+label)
            successes.append({'label':label,'filter':filter_mode,'receipt':receipt,
                              'stdout_sha256':digest(raw),'artifact_inventory':inventory(items)})
        else:
            need(code==2 and not raw and err.splitlines()==[reason.encode()] and after==items,
                 'native page complete exact refusal and immutable artifacts '+label)
            refusals.append({'label':label,'exit':code,'reason':reason,'artifact_inventory':inventory(items)})
    need(len(successes)==8 and len(refusals)==10,'native page complete actual exact matrix inventory')
    return {'status':'verified-native-read-only-authenticated-page-index','native_calls':18,
            'parent_report_sha256':pin,'actual_saved_stage_query_cases':1880,
            'successes':successes,'refusals':refusals,'full_prefix_authentication_at_reopen':False,
            'complete_solver_catalog_authorization':False,'os_atomic_publication_verified':False,
            'power_loss_recovery_verified':False,'native_training_admission_verified':False}
