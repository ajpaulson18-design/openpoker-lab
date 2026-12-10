"""Independent exact shared-cache addressed-page native probe reference.

The input plans derive from the previously audited V1 historical Stage changes.
The prospective V2 model verifies the actual immutable packed prefixes,
combined cache receipts and complete state; native evidence must match every byte.
"""
from collections import defaultdict
from hashlib import sha256
import struct

from tests import role_full52_addressed_page_log_reference as model
from tests import role_authenticated_page_cow_reference as cow
from tests import role_authenticated_page_reader_reference as reader
from tests.virtual_role_walk_reference import need

v1=model.v1
OUTPUT_CAP=524288
REQUEST_CAP=256*1024


def digest(raw):return sha256(raw).hexdigest()


def inventory(items):return None if items is None else reader.inventory(items)


def query(identity,trust,groups):
    nc=sum(len(rows) for _,_,rows,_ in groups);nq=sum(len(keys) for _,keys,_,_ in groups)
    need(len(identity)==96 and len(trust)==32 and 1<=len(groups)<=16 and 1<=nc<=400 and nq<=400,
         'addressed native exact bounded combined request')
    raw=bytearray(b'OPLMAP02'+v1.words((1,32,len(groups),nc,nq))+identity+trust)
    for epoch,keys,rows,segment in groups:
        need(1<=len(rows)<=cow.CAP and len(keys)<=cow.CAP and len(segment)<=289*len(rows),
             'addressed native exact bounded epoch inventory')
        raw.extend(v1.words((epoch,len(rows),len(keys),len(segment),*keys)))
        raw.extend(b''.join(e.raw() for e in rows));raw.extend(segment)
    need(len(raw)<=REQUEST_CAP,'addressed native exact bounded request bytes')
    return bytes(raw)


def derive(source,handoff,fixture):
    items=handoff['items'];marks=handoff['trust']
    legacy=v1.Store(fixture,reader.pages(items))
    root,extent,_=reader.generation(items['generation32.bin'],marks[32],32)
    entries,values,_,_=v1.audit(legacy,root,items['rows32.bin'],32)
    identity=source['before']['manifest32.bin'][16:112]
    need(len(identity)==96 and source['sequential_after']['manifest48.bin'][16:112]==identity,
         'addressed native exact original game/profile/seed')
    store=model.Store(fixture);packed_root=model.bulk(store,tuple(entries.values()),extent)
    initial=model.frame(32,identity,packed_root,items['rows32.bin'],store.log)
    prior={'generation32.bin':initial.raw(),'pages32.bin':bytes(store.log),'rows32.bin':items['rows32.bin']}
    groups=[];queries=defaultdict(list)
    for row in handoff['plan']:queries[row['generation']].append(row['key'])
    previous_extent=extent
    for epoch in range(33,49):
        root,extent,_=reader.generation(items[f'generation{epoch}.bin'],marks[epoch],epoch)
        keys=tuple(queries[epoch-1])
        upserts=[]
        for key in sorted(keys):
            update,_=v1.lookup(legacy,root,key)
            need(update is not None,'addressed native exact actual committed successor descriptor')
            upserts.append(update)
        segment=items['rows48.bin'][previous_extent:extent]
        live=sorted((e for e in upserts if e.desc[7]),key=lambda e:e.desc[5])
        cursor=previous_extent
        for e in live:
            offset,size=e.desc[5:7]
            need(offset==cursor and v1.Entry.from_row(e.desc,items['rows48.bin'][offset:offset+size],epoch,fixture)==e,
                 'addressed native exact original contiguous append row')
            cursor+=size
        need(cursor==extent,'addressed native exact complete historical row delta')
        groups.append((epoch,keys,tuple(upserts),segment));previous_extent=extent
    need(sum(len(x[1]) for x in groups)==len(handoff['plan']) and previous_extent==len(items['rows48.bin']),
         'addressed native exact actual historical complete schedule')
    return {'seed':handoff['seed'],'identity':identity,'trust':initial.mark,'prior':prior,
            'groups':tuple(groups),'plan':handoff['plan'],'initial_entries':entries,'initial_values':values,
            'v1_update_plan':cow.query(marks[32],tuple((e,u,s) for e,_,u,s in groups))}


def scratch(fixture,raw,root,rows,page_extent,row_extent):
    store=model.Store(fixture,raw);peak=[0,0,0]
    def walk(ref,updates,depth):
        peak[0]=max(peak[0],depth)
        node=store.open(ref,page_extent,row_extent)
        if node.leaf:
            count=len({e.key for e in node.items}|{e.key for e in updates})
            peak[1]=max(peak[1],count)
            return (count+v1.LEAF_MAX-1)//v1.LEAF_MAX
        routed=[[] for _ in node.items]
        for e in updates:routed[v1.child_at(node.items,e.key)].append(e)
        n=sum(walk(child,group,depth+1) if group else 1 for child,group in zip(node.items,routed))
        peak[2]=max(peak[2],n)
        return (n+v1.BRANCH_MAX-1)//v1.BRANCH_MAX
    walk(root,rows,1)
    need(peak[0]<=4 and peak[1]<=94 and peak[2]<=96,'addressed native independently bounded scratch')
    return peak


class MeasuredStore(model.Store):
    def __init__(self,fixture,raw,row_prefix):
        super().__init__(fixture,raw)
        self.page_prefix=len(raw);self.row_prefix=row_prefix

    def open(self,ref,page_extent,row_extent):
        miss=ref.address not in self.cache
        result=super().open(ref,page_extent,row_extent)
        if miss:self.receipt['page_prefix_reads' if ref.offset<self.page_prefix else 'page_suffix_reads']+=1
        return result

    def record(self,e,row_backing,row_extent,epoch):
        result=super().record(e,row_backing,row_extent,epoch)
        if e is not None and e.desc[7]:
            self.receipt['row_prefix_reads' if e.desc[5]<self.row_prefix else 'row_suffix_reads']+=1
        return result


def expected(case,fixture,*,audit_all=True):
    prior=case['prior'];groups=case['groups'];identity=case['identity'];trust=case['trust']
    backing=bytearray(prior['rows32.bin']);store=MeasuredStore(fixture,prior['pages32.bin'],len(backing))
    g=model.Generation.read(prior['generation32.bin'],trust,identity,32,len(backing),len(store.log))
    root=g.root;store.open(root,g.pages,g.rows)
    original_entries,original_values,_,_=model.audit(model.Store(fixture,store.log),root,backing,32,g.pages,g.rows)
    if 'initial_entries' in case:
        need(original_entries==case['initial_entries'] and original_values==case['initial_values'],
             'addressed native exact independent initial state')
    entries=dict(original_entries);values=dict(original_values)
    raw=bytearray(b'OPLMAE02'+v1.words((1,len(groups),sum(len(x[2]) for x in groups),sum(len(x[1]) for x in groups)))+identity+trust)
    stage={};snapshots=[];frames=[g];receipts=[];peak=[0,0,0]
    visits=changes=appended=append_bytes=max_depth=row_writes=0
    plan=case.get('plan')
    for epoch,keys,updates,segment in groups:
        raw.extend(v1.words((epoch,len(keys))))
        for key in keys:
            e,depth=model.lookup(store,root,key,g.pages,g.rows)
            value=store.record(e,backing,g.rows,g.epoch)
            if plan is not None:
                row=plan[visits]
                need(row['generation']==g.epoch and row['key']==key and
                     row['entry_wire']==(None if e is None else e.raw().hex()),
                     'addressed native exact original Stage lookup descriptor')
            record=b'' if value is None else bytes(backing[e.desc[5]:e.desc[5]+e.desc[6]])
            raw.extend(v1.words((key,0 if e is None else 2 if e.desc[7] else 1,len(record))))
            if e is not None:raw.extend(e.raw())
            raw.extend(record);visits+=1;max_depth=max(max_depth,depth)
        observed=scratch(fixture,store.log,root,updates,g.pages,g.rows)
        peak=[max(a,b) for a,b in zip(peak,observed)]
        backing.extend(segment)
        for e in updates:
            key=e.desc[:3];entries[key]=e
            if e.desc[7]:
                offset,size=e.desc[5:7]
                need(v1.Entry.from_row(e.desc,backing[offset:offset+size],epoch,fixture)==e,
                     'addressed native independent exact changed row')
                values[key]=v1.decode(backing[offset:offset+size],epoch,fixture)
            else:values.pop(key,None)
        root=model.update(store,root,updates,g.pages,g.rows,len(backing))
        g=model.frame(epoch,identity,root,backing,store.log,g);frames.append(g)
        if audit_all or epoch==groups[-1][0]:
            checked,decoded,_,_=model.audit(model.Store(fixture,store.log),root,backing,epoch,g.pages,g.rows)
            need(checked==entries and decoded==values,'addressed native independent complete epoch numeric audit')
        changes+=len(updates);appended+=sum(e.desc[7] for e in updates);append_bytes+=len(segment);row_writes+=bool(segment)
        s=store.receipt;receipt=(s['page_reads'],s['page_read_bytes'],s['page_hits'],s['peak_cache'],
            s['page_writes'],s['page_write_bytes'],s['dedup_pages'],s['record_reads'],s['record_bytes'],visits,max_depth,
            epoch-32,changes,appended,append_bytes,*peak,2,2,s['page_prefix_reads'],s['page_suffix_reads'],
            s['row_prefix_reads'],s['row_suffix_reads'],row_writes,1,epoch-32)
        receipts.append(receipt)
        raw.extend(g.raw()+g.mark+v1.words(receipt))
        stage[f'generation{epoch}.bin']=g.raw()
        stage['pages.delta']=bytes(store.log[len(prior['pages32.bin']):])
        stage['rows.delta']=bytes(backing[len(prior['rows32.bin']):])
        snapshots.append(dict(stage))
    need(plan is None or visits==len(plan),'addressed native all actual historical queries reproduced')
    model.check_chain(frames,backing,store.log,identity)
    need(store.log[:len(prior['pages32.bin'])]==prior['pages32.bin'] and backing[:len(prior['rows32.bin'])]==prior['rows32.bin'],
         'addressed native unchanged original page and row prefixes')
    raw.extend(v1.words((len(raw)+8,)))
    need(len(raw)<=OUTPUT_CAP,'addressed native exact bounded proof output')
    return {'stdout':bytes(raw),'staged':stage,'snapshots':snapshots,'receipts':receipts,
            'frame_marks':[g.mark.hex() for g in frames],
            'final_pages':bytes(store.log),'final_rows':bytes(backing)}



def pinned():
    from scripts import joint_evidence_archive as archive,replay_joint_two_epoch_packet as helper
    from scripts import replay_role_full52_addressed_page_log_study as parent
    _,packet,_=archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
         labels=('observations','builds','objects'),packager='package_role_full52_addressed_page_log_study1.py.txt')
    files=packet['observations'];original=files['normal/result.json']
    need(original==files['optimized/result.json'] and digest(original)==parent.REPORT,
         'addressed native exact committed paired packed-page report')
    report=helper.decode(original)
    native_sources,_=v1.pinned();handoffs,_=reader.pinned()
    fixture=v1.FixtureOrbit();cases={}
    for i,s in enumerate(report['seeds']):
        prefix=f'normal/seed{i}/';other=f'optimized/seed{i}/'
        items={name[len(prefix):]:raw for name,raw in files.items() if name.startswith(prefix)}
        paired={name[len(other):]:raw for name,raw in files.items() if name.startswith(other)}
        need(items==paired and set(items)=={a['name'] for a in s['artifacts']} and
             all(len(items[a['name']])==a['bytes'] and digest(items[a['name']])==a['sha256'] for a in s['artifacts']),
             'addressed native authenticated complete paired parent handoff bytes')
        case=derive(native_sources[i],handoffs[i],fixture)
        need(case['seed']==s['seed'] and case['v1_update_plan']==items['upsert-plan.bin'] and
             all(items[n]==raw for n,raw in case['prior'].items()),
             'addressed native exact independently rederived actual prior and update plan')
        case['parent_items']=items;case['parent_report']=s
        cases[i]=case
    need(set(cases)=={0,1,2},'addressed native exact three historical cases')
    return cases,digest(original),fixture


def changed_case(case,groups):
    result={**case,'groups':groups}
    result.pop('plan',None)
    return result


def controls(case,want,fixture):
    from dataclasses import replace
    prior=case['prior'];identity=case['identity'];groups=case['groups'];trust=case['trust']
    given=query(identity,trust,groups)
    empty={'pages.delta':b'','rows.delta':b''}
    yield ('old-request-version',b'OPLMAP01'+given[8:],prior,None,None,2,
           'addressed page named combined request magic/version and prior epoch',None)
    _,n,nq,length=v1.read_words(given,176,4);entry=208+8*nq
    need(n>=2 and nq>=2 and length>0,'addressed native actual first group adverse controls')
    altered=bytearray(given);altered[216:224]=altered[208:216]
    yield ('duplicate-query',bytes(altered),prior,None,None,2,'addressed page duplicate within-generation query',None)
    altered=bytearray(given);altered[entry+128:entry+256]=altered[entry:entry+128]
    yield ('duplicate-update',bytes(altered),prior,None,None,2,'addressed page sorted unique epoch updates',None)
    yield ('trailing-request-byte',given+b'\0',prior,None,None,2,'addressed page exact complete combined request extent',None)
    yield ('wrong-trusted-generation',given[:144]+bytes(32)+given[176:],prior,None,None,2,
           'addressed page exact externally authenticated generation',None)
    altered=bytearray(given);altered[48]^=1
    yield ('wrong-game-profile-seed',bytes(altered),prior,None,None,2,
           'addressed page exact expected game/profile/seed, epoch and available prefix',None)
    yield ('short-physical-page-prefix',given,{**prior,'pages32.bin':prior['pages32.bin'][:-1]},None,None,2,
           'addressed page exact expected game/profile/seed, epoch and available prefix',None)
    g=model.Generation.read(prior['generation32.bin'],trust,identity,32,len(prior['rows32.bin']),len(prior['pages32.bin']))
    root=model.Store(fixture,prior['pages32.bin']).open(g.root,g.pages,g.rows)
    need(not root.leaf and len(root.items)>=2,'addressed native actual nontrivial prior root')
    changed=bytearray(prior['pages32.bin']);changed[g.root.offset]^=1
    yield ('corrupt-prior-root',given,{**prior,'pages32.bin':bytes(changed)},None,empty,2,
           'addressed page exact bytes at authenticated physical address',None)
    forged=replace(g,root=replace(g.root,address=model.address(g.root.offset-1,g.root.size)))
    yield ('reauthenticated-wrong-root-address',query(identity,forged.mark,groups),
           {**prior,'generation32.bin':forged.raw()},None,empty,2,
           'addressed page exact bytes at authenticated physical address',None)
    entries=case['initial_entries'];absent=next(e for e in entries.values() if not e.desc[7])
    single=(33,(),(absent,),b'')
    child=root.items[0]
    corrupted=bytearray(prior['pages32.bin']);corrupted[child.offset+child.size-1]^=1
    access=((33,(child.lo,),(absent,),b''),)
    yield ('access-corrupt-child',query(identity,trust,access),{**prior,'pages32.bin':bytes(corrupted)},None,empty,2,
           'addressed page exact bytes at authenticated physical address',None)
    live=next(e for e in entries.values() if e.desc[7])
    damaged=bytearray(prior['rows32.bin']);damaged[live.desc[5]]^=1
    access=((33,(live.key,),(absent,),b''),)
    yield ('access-corrupt-live-row',query(identity,trust,access),{**prior,'rows32.bin':bytes(damaged)},None,empty,2,
           'page COW exact new contiguous authenticated compact record',None)
    alias=replace(root.items[1],address=root.items[0].address)
    raw,lo,hi,agg=model.Node(False,(root.items[0],alias,*root.items[2:])).raw()
    aliased=replace(g,root=model.Ref(model.digest(raw,model.PAGE_DOMAIN),lo,hi,agg,g.root.address))
    altered=bytearray(prior['pages32.bin']);altered[g.root.offset:g.root.offset+g.root.size]=raw
    yield ('reauthenticated-aliased-child-extent',query(identity,aliased.mark,groups),
           {**prior,'generation32.bin':aliased.raw(),'pages32.bin':bytes(altered)},None,empty,2,
           'addressed page disjoint direct child physical extents',None)
    # First and later malformed append deltas are checked before any update
    # writes for that epoch; prior completed isolated deltas remain preserved.
    pos=176
    for select in (0,1):
        epoch,n,count,size=v1.read_words(given,pos,4)
        seg=pos+32+8*count+128*n;pos=seg+size
        need(size>0,'addressed native actual nonempty row delta control')
        altered=bytearray(given);altered[seg]^=1
        yield (f'corrupt-row-delta-{epoch}',bytes(altered),prior,None,empty if select==0 else want['snapshots'][0],2,
               'page COW exact new contiguous authenticated compact record',None)
    first=groups[0]
    pos=next(i for i,e in enumerate(first[2]) if e.desc[7]);entry_start=entry+pos*128
    e=first[2][pos]
    altered=bytearray(given);struct.pack_into('<Q',altered,entry_start+40,e.desc[5]+1)
    yield ('noncontiguous-row-delta',bytes(altered),prior,None,empty,2,
           'page COW exact new contiguous authenticated compact record',None)
    altered=bytearray(given);struct.pack_into('<Q',altered,entry_start+96,e.payload+1)
    yield ('reauthenticated-wrong-row-census',bytes(altered),prior,None,empty,2,
           'page COW exact new row payload and typed family census',None)
    first_entry=next(iter(entries.values()))
    changed_entry=v1.Entry.from_row((*first_entry.desc[:3],(first_entry.desc[3]+1)%388,first_entry.desc[4],0,0,0),None,33,fixture)
    change=((33,(),(changed_entry,),b''),)
    yield ('changed-existing-descriptor-shape',query(identity,trust,change),prior,None,empty,2,
           'addressed page immutable descriptor shape',None)
    sentinel={'sentinel.bin':b'preexisting stage owner'}
    yield ('preexisting-stage',given,prior,sentinel,sentinel,2,'addressed page fresh isolated sibling staging owner',None)
    latest=max((e for e in entries.values() if e.desc[7]),key=lambda e:e.desc[5]+e.desc[6])
    shortened=latest.desc[5]+latest.desc[6]-1
    need(g.root.agg[7]<=shortened<g.rows,'addressed native actual trimmed row extent control')
    cropped=replace(g,rows=shortened)
    access=((33,(latest.key,),(absent,),b''),)
    yield ('reauthenticated-trimmed-row-extent',query(identity,cropped.mark,access),
           {**prior,'generation32.bin':cropped.raw(),'rows32.bin':prior['rows32.bin'][:shortened]},None,empty,2,
           'addressed page leaf record outside trusted row extent',None)
    # Select an existing known-absent row and query/upsert it unchanged.
    # The owner must reuse the precise existing physical page path.
    groups1=((33,(absent.key,),(absent,),b''),)
    unchanged=changed_case(case,groups1);proof=expected(unchanged,fixture)
    need(proof['staged']['pages.delta']==proof['staged']['rows.delta']==b'' and
         proof['receipts'][0][4:7][0:2]==(0,0) and proof['receipts'][0][6]>0,
         'addressed native independent exact dedup of physical pages')
    yield ('deduplicated-identity-update',query(identity,trust,groups1),prior,None,proof['staged'],0,None,proof['stdout'])
    # Deliberately damage a child that the previous query/upsert never visits.
    target=v1.child_at(root.items,absent.key)
    offpath=root.items[1 if target==0 else 0]
    corrupted=bytearray(prior['pages32.bin']);corrupted[offpath.offset+offpath.size-1]^=1
    try:model.audit(model.Store(fixture,corrupted),g.root,prior['rows32.bin'],32,g.pages,g.rows)
    except ValueError as error:
        need('exact bytes at authenticated physical address' in str(error),'addressed native independently refused corrupt prior audit')
    else:raise ValueError('addressed native full prior audit accepted corrupt offpath child')
    yield ('unread-corrupt-child-scope',query(identity,trust,groups1),{**prior,'pages32.bin':bytes(corrupted)},None,
           proof['staged'],0,None,proof['stdout'])


def matrix(observe):
    cases,pin,fixture=pinned();successes=[];refusals=[];control_case=None
    for i,case in cases.items():
        want=expected(case,fixture)
        items=case['parent_items'];report=case['parent_report']
        need(want['final_pages']==items['pages48.bin'] and want['final_rows']==items['rows48.bin'] and
             all(items[n]==raw for n,raw in want['staged'].items() if n.startswith('generation')) and
             want['receipts'][-1][:9]==tuple(report['v2_combined_receipt'].get(k,0) for k in (
                 'page_reads','page_read_bytes','page_hits','peak_cache','page_writes','page_write_bytes','dedup_pages',
                 'record_reads','record_bytes')),
             'addressed native independently reconstructed committed full combined model bytes and receipts')
        label=f'seed{i}';given=query(case['identity'],case['trust'],case['groups'])
        raw,err,prior,stage,code=observe(label,given,case['prior'],None,0)
        need(code==0 and not err and raw==want['stdout'] and prior==case['prior'] and stage==want['staged'],
             'addressed native exact shared-cache historical lookup+update proof bytes and immutable storage '+label)
        successes.append({'label':label,'seed':case['seed'],'prior':inventory(prior),'staged':inventory(stage),
                          'receipt':want['receipts'][-1],'stdout_sha256':digest(raw),'independent_full_epoch_audits':16})
        if i==0:control_case=case,want
    for label,given,prior,initial,final,status,reason,wanted in controls(*control_case,fixture):
        raw,err,after,stage,code=observe(label,given,prior,initial,status)
        need(after==prior and stage==final,'addressed native exact scope/refusal immutable artifacts '+label)
        if status==0:
            need(code==0 and not err and raw==wanted,'addressed native exact scope/dedup proof '+label)
            successes.append({'label':label,'prior':inventory(prior),'staged':inventory(stage),'stdout_sha256':digest(raw)})
        else:
            need(code==2 and not raw and err.splitlines()==[reason.encode()],'addressed native exact named refusal '+label)
            refusals.append({'label':label,'exit':code,'reason':reason,'prior':inventory(prior),
                             'initial_stage':inventory(initial),'final_stage':inventory(stage)})
    need(len(successes)==5 and len(refusals)==19,'addressed native exact complete matrix inventory')
    return {'status':'verified-native-address-bound-packed-page-log-combined-lookup-and-staging',
            'native_calls':24,'parent_report_sha256':pin,'actual_historical_stage_lookups':940,
            'actual_historical_epoch_updates':48,'successes':successes,'refusals':refusals,
            'one_cache_for_lookups_and_updates':True,'separate_immutable_prefix_and_candidate_suffix_streams':True,
            'os_atomic_publication_verified':False,'native_training_admission_verified':False,
            'power_loss_recovery_verified':False,'full_prefix_audit_at_reopen':False,'native_timing_verified':False}
