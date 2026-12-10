"""Independent exact native immutable COW builder prior/append/successor reference."""
from hashlib import sha256
import struct

from tests import role_full52_authenticated_page_index_reference as page
from tests import role_authenticated_page_reader_reference as reader
from tests.virtual_role_walk_reference import need

OUTPUT_CAP=32*1024
REQUEST_CAP=256*1024
CAP=64


def digest(raw):return sha256(raw).hexdigest()


def inventory(items):
    return None if items is None else reader.inventory(items)


def query(trust,groups):
    n=sum(len(rows) for _,rows,_ in groups)
    need(len(trust)==32 and 1<=len(groups)<=16 and 1<=n<=400,
         'native page COW exact bounded request inventory')
    raw=bytearray(b'OPLMPC01'+page.words((1,32,len(groups),n))+trust)
    for epoch,rows,segment in groups:
        need(1<=len(rows)<=CAP and len(segment)<=289*len(rows),'native page COW bounded group')
        raw.extend(page.words((epoch,len(rows),len(segment))))
        raw.extend(b''.join(row.raw() for row in rows));raw.extend(segment)
    need(len(raw)<=REQUEST_CAP,'native page COW bounded exact request bytes')
    return bytes(raw)


class MeasuredStore(page.Store):
    def __init__(self,fixture,objects):
        super().__init__(fixture,objects)
        self.dedup_bytes=0

    def put(self,item):
        ref,raw=item.descriptor()
        if ref.digest in self.objects:self.dedup_bytes+=len(raw)
        return super().put(item)


def reachable(store,root):
    result={}
    def walk(ref):
        need(ref.digest not in result,'page COW independent initial page unique reachability')
        item=store.open(ref)
        _,raw=item.descriptor();result[ref.digest]=raw
        if not item.leaf:
            for child in item.items:walk(child)
    walk(root)
    return result


def scratch(fixture,objects,root,updates):
    # Independent scratch-count audit on a separate tree read owner; it
    # does not affect the target's measured update-only page-cache trace.
    store=page.Store(fixture,objects)
    peak=[0,0,0]
    def walk(ref,rows,depth):
        peak[0]=max(peak[0],depth)
        node=store.open(ref)
        if node.leaf:
            n=len(set(x.key for x in node.items)|set(row.key for row in rows))
            peak[1]=max(peak[1],n)
            return (n+page.LEAF_MAX-1)//page.LEAF_MAX
        groups=[[] for _ in node.items]
        for row in rows:groups[page.child_at(node.items,row.key)].append(row)
        n=sum(walk(child,group,depth+1) if group else 1 for child,group in zip(node.items,groups))
        peak[2]=max(peak[2],n)
        return (n+page.BRANCH_MAX-1)//page.BRANCH_MAX
    walk(root,updates,1)
    need(peak[0]<=4 and peak[1]<=94 and peak[2]<=96,'page COW independent bounded recursion scratch')
    return peak


def case_study(source,handoff,fixture):
    items=handoff['items'];marks=handoff['trust']
    root,extent,member=reader.generation(items['generation32.bin'],marks[32],32)
    original=page.Store(fixture,reader.pages(items))
    initial=reachable(original,root)
    prior={'generation32.bin':items['generation32.bin'],'rows32.bin':items['rows32.bin'],
           **{'pages/'+mark.hex()+'.bin':raw for mark,raw in initial.items()}}
    entries,rows,height,initial_pages=page.audit(page.Store(fixture,initial),root,prior['rows32.bin'],32)
    need(entries==page.manifest(source['before']['manifest32.bin'],32,source['before']['rows.bin'],fixture) and
         len(initial)==initial_pages,'page COW exact independently audited initial closure')
    first_live_offset=next(e.desc[5] for e in entries.values() if e.desc[7])
    seen={key:e.desc[:5] for key,e in entries.items()}
    backing=bytearray(prior['rows32.bin'])
    original_root=root
    store=MeasuredStore(fixture,initial);store.open(root)
    groups=[];snapshots=[];receipts=[];staged={}
    peak=[0,0,0];n=0;live=0;append=0
    for epoch,raw in enumerate(page.raw_worlds(source),33):
        shapes=page.world_shapes(raw)
        page.stage(raw,seen,rows)
        start=len(backing);changes=[]
        for shape in shapes:
            key=shape[:3]
            if key in rows:
                frame=page.encode(rows[key],epoch,fixture)
                updated=page.Entry.from_row((*shape,len(backing),len(frame),1),frame,epoch,fixture)
                backing.extend(frame)
            else:updated=page.Entry.from_row((*shape,0,0,0),None,epoch,fixture)
            entries[key]=updated;changes.append(updated)
        segment=bytes(backing[start:]);ordered=tuple(sorted(changes,key=lambda x:x.key))
        need(segment==items['rows48.bin'][start:len(backing)] and
             [e.key for e in ordered]==sorted(set(e.key for e in ordered)) and
             len(ordered)<=CAP,'page COW independently derived exact original Stage/append plan')
        groups.append((epoch,ordered,segment))
        observed=scratch(fixture,store.objects,root,ordered)
        peak=[max(x,y) for x,y in zip(peak,observed)]
        root=page.update_many(store,root,ordered)
        for e in ordered:member.add(e.key)
        frame=member.frame(root,epoch,len(backing))
        need(frame==items[f'generation{epoch}.bin'] and page.digest(frame,page.FILTER_DOMAIN)==marks[epoch],
             'page COW independently derived exact committed successor frame')
        staged[f'generation{epoch}.bin']=frame
        staged[f'segment{epoch}.bin']=segment
        for mark,payload in store.objects.items():
            filename='pages/'+mark.hex()+'.bin'
            need(items[filename]==payload,'page COW independent exact original immutable page object')
            if mark not in initial:staged[filename]=payload
        snapshots.append(dict(staged))
        n+=len(ordered);live+=sum(e.desc[7] for e in ordered);append+=len(segment)
        s=store.receipt
        receipt=(s['page_read_misses'],s['page_read_bytes'],s['page_cache_hits'],s['peak_cached_pages'],
                 s['new_page_writes'],s['new_page_bytes'],s['deduplicated_page_writes'],store.dedup_bytes,
                 epoch-32,n,live,append,*peak)
        receipts.append(receipt)
        # Independently verify every generation, not just the final root;
        # the target's update receipt excludes this full offline audit.
        checked,values,_,_=page.audit(page.Store(fixture,store.objects),root,backing,epoch)
        need(checked==entries and values==rows and all(member.may_contain(e.key) for e in entries.values()),
             'page COW complete independent exact successor state and filter audit')
    need(bytes(backing)==items['rows48.bin'] and entries==page.manifest(source['sequential_after']['manifest48.bin'],48,bytes(backing),fixture)
         and page.audit(page.Store(fixture,store.objects),original_root,prior['rows32.bin'],32)[0]==
         page.manifest(source['before']['manifest32.bin'],32,prior['rows32.bin'],fixture),
         'page COW exact full current and original predecessor closure')
    need(set(store.objects)==set(reader.pages(items)) and all(store.objects[mark]==raw for mark,raw in initial.items()),
         'page COW exact all historical objects and immutable prior')
    return {'seed':handoff['seed'],'trust':marks[32],'groups':tuple(groups),'prior':prior,
            'staged':staged,'snapshots':snapshots,'receipts':receipts,'height':height,'initial_pages':initial_pages,'first_live_offset':first_live_offset}


def expected(case,count=16):
    groups=case['groups'][:count]
    raw=bytearray(b'OPLMCE01'+page.words((1,len(groups),sum(len(rows) for _,rows,_ in groups)))+case['trust'])
    for i,(epoch,_,_) in enumerate(groups):
        frame=case['staged'][f'generation{epoch}.bin']
        raw.extend(frame+page.digest(frame,page.FILTER_DOMAIN)+page.words(case['receipts'][i]))
    raw.extend(page.words((len(raw)+8,)))
    need(len(raw)<=OUTPUT_CAP,'page COW exact bounded response')
    return bytes(raw)


def cases():
    sources,_=page.pinned()
    handoffs,pin=reader.pinned()
    fixture=page.FixtureOrbit()
    need(set(sources)==set(handoffs),'page COW exact matching parent seed inventory')
    return {i:case_study(sources[i],handoffs[i],fixture) for i in sources},pin


def controls(case):
    given=query(case['trust'],case['groups'])
    prior=case['prior'];root,_,_=reader.generation(prior['generation32.bin'],case['trust'],32)
    # preflight refusals do not create staging at all.
    yield ('old-request-version',b'OPLMPC00'+given[8:],prior,None,None,2,
           'page COW named request magic/version and prior epoch')
    duplicate=bytearray(given);duplicate[96+page.LEAF_BYTES:96+2*page.LEAF_BYTES]=duplicate[96:96+page.LEAF_BYTES]
    yield ('duplicate-update',bytes(duplicate),prior,None,None,2,'page COW sorted unique epoch upserts')
    yield ('trailing-request-byte',given+b'\x00',prior,None,None,2,'page COW exact complete request extent')
    wrong=given[:40]+bytes(32)+given[72:]
    yield ('wrong-prior-trust',wrong,prior,None,None,2,'page reader authenticated generation frame')
    tamper={**prior,'rows32.bin':prior['rows32.bin'][:-1]}
    yield ('wrong-prior-backing-extent',given,tamper,None,None,2,'page COW exact prior backing extent')
    # After root authentication begins, failed staging may contain only the
    # isolated empty directory or earlier exact complete staged generations.
    root_path='pages/'+root.digest.hex()+'.bin'
    root_raw=bytearray(prior[root_path]);root_raw[-1]^=1
    yield ('corrupt-prior-root',given,{**prior,root_path:bytes(root_raw)},None,{},2,
           'page reader authenticated immutable page bytes')
    at=72
    for select in (0,1):
        offset=at
        for _ in range(select+1):
            epoch,n,size=page.read_words(given,offset,3)
            segment=offset+24+n*page.LEAF_BYTES
            offset=segment+size
        need(size>0,'page COW exact actual nonempty segment adverse control')
        altered=bytearray(given);altered[segment]^=1
        yield (f'corrupt-segment-{epoch}',bytes(altered),prior,None,{} if select==0 else case['snapshots'][0],2,
               'page COW exact new contiguous authenticated compact record')
    first_segment=case['groups'][0]
    pos=next(i for i,row in enumerate(first_segment[1]) if row.desc[7])
    location=96+pos*page.LEAF_BYTES+40
    noncontiguous=bytearray(given)
    struct.pack_into('<Q',noncontiguous,location,first_segment[1][pos].desc[5]+1)
    yield ('noncontiguous-append-offset',bytes(noncontiguous),prior,None,{},2,
           'page COW exact new contiguous authenticated compact record')
    wrong_payload=bytearray(given)
    at=96+pos*page.LEAF_BYTES+96
    payload=first_segment[1][pos].payload
    need(payload<4096,'page COW exact actual typed census adverse extent')
    struct.pack_into('<Q',wrong_payload,at,payload+1)
    yield ('reauthenticated-wrong-row-census',bytes(wrong_payload),prior,None,{},2,
           'page COW exact new row payload and typed family census')
    initial_entries,_,_,_=page.audit(page.Store(page.FixtureOrbit(),reader.pages(prior)),root,prior['rows32.bin'],32)
    old=next(iter(initial_entries.values()))
    modified=page.Entry.from_row((*old.desc[:3],(old.desc[3]+1)%388,old.desc[4],0,0,0),None,33,page.FixtureOrbit())
    yield ('changed-existing-descriptor-shape',query(case['trust'],((33,(modified,),b''),)),prior,None,{},2,
           'page COW immutable descriptor shape on upsert')
    # A preexisting staging directory cannot be altered.
    yield ('preexisting-stage',given,prior,{'sentinel.bin':b'prior isolated owner'}, {'sentinel.bin':b'prior isolated owner'},2,
           'page COW fresh isolated staging directory')
    # No complete prior backing read is performed by this staging primitive.
    # Show that an off-path old record corruption is not magically certified.
    first=bytearray(prior['rows32.bin']);first[case['first_live_offset']]^=1
    try:page.audit(page.Store(page.FixtureOrbit(),reader.pages(prior)),root,first,32)
    except ValueError as error:need('authenticated accessed live record' in str(error),'page COW exact independent corrupt predecessor audit refusal')
    else:raise ValueError('page COW independent prior corruption accepted')
    yield ('corrupt-unread-prior-backing-scope',given,{**prior,'rows32.bin':bytes(first)},None,case['staged'],0,None)


def dedup_identity_case(case):
    fixture=page.FixtureOrbit();prior=case['prior'];objects=reader.pages(prior)
    root,extent,filter_owner=reader.generation(prior['generation32.bin'],case['trust'],32)
    entries,rows,_,_=page.audit(page.Store(fixture,objects),root,prior['rows32.bin'],32)
    unchanged=next(e for e in entries.values() if not e.desc[7])
    store=MeasuredStore(fixture,objects);store.open(root)
    peak=scratch(fixture,objects,root,(unchanged,))
    successor=page.update_many(store,root,(unchanged,))
    filter_owner.add(unchanged.key)
    frame=filter_owner.frame(successor,33,extent)
    need(successor==root and store.objects==objects and not store.receipt['new_page_writes'] and
         store.receipt['deduplicated_page_writes']>0 and
         page.audit(page.Store(fixture,objects),successor,prior['rows32.bin'],33)[:2]==(entries,rows),
         'native page COW independent identity dedup and immutable prior audit')
    stats=store.receipt
    receipt=(stats['page_read_misses'],stats['page_read_bytes'],stats['page_cache_hits'],stats['peak_cached_pages'],
             stats['new_page_writes'],stats['new_page_bytes'],stats['deduplicated_page_writes'],store.dedup_bytes,
             1,1,0,0,*peak)
    return {'trust':case['trust'],'groups':((33,(unchanged,),b''),),'prior':prior,
            'staged':{'segment33.bin':b'','generation33.bin':frame},'receipts':[receipt]}


def matrix(observe):
    seeds,pin=cases()
    successes=[];refusals=[]
    for i,case in seeds.items():
        label=f'seed{i}'
        given=query(case['trust'],case['groups'])
        raw,err,after_prior,staged,code=observe(label,given,case['prior'],None,0)
        need(code==0 and raw==expected(case) and not err and after_prior==case['prior'] and staged==case['staged'],
             'native page COW exact complete original prior and successor object / receipt parity '+label)
        successes.append({'label':label,'seed':case['seed'],'prior':inventory(after_prior),
                          'staged':inventory(staged),'receipt':case['receipts'][-1],
                          'initial_height':case['height'],'initial_pages':case['initial_pages'],
                          'stdout_sha256':digest(raw),'epochs':16,'full_independent_successor_audits':16})
    for label,given,prior,initial,final,status,reason in controls(seeds[0]):
        raw,err,after_prior,staged,code=observe(label,given,prior,initial,status)
        need(after_prior==prior and staged==final,'native page COW exact isolated refusal/scope artifact state '+label)
        if status==0:
            need(code==0 and raw==expected(seeds[0]) and not err,'native page COW explicit unread backing scope')
            successes.append({'label':label,'prior':inventory(prior),'staged':inventory(staged),'stdout_sha256':digest(raw),
                              'full_independent_successor_audits':0,'corrupt_unread_prior_backing':True})
        else:
            need(code==2 and not raw and err.splitlines()==[reason.encode()],
                 'native page COW exact named refusal '+label)
            refusals.append({'label':label,'exit':code,'reason':reason,'prior':inventory(prior),'initial_stage':inventory(initial),
                             'final_stage':inventory(staged)})
    unchanged=dedup_identity_case(seeds[0]);label='deduplicated-identity-update'
    raw,err,prior,staged,code=observe(label,query(unchanged['trust'],unchanged['groups']),unchanged['prior'],None,0)
    need(code==0 and raw==expected(unchanged,1) and not err and prior==unchanged['prior'] and staged==unchanged['staged'],
         'native page COW exact no-new-page dedup identity and empty immutable segment')
    successes.append({'label':label,'prior':inventory(prior),'staged':inventory(staged),
                      'stdout_sha256':digest(raw),'receipt':unchanged['receipts'][0],
                      'full_independent_successor_audits':1})
    need(len(successes)==5 and len(refusals)==12,'native page COW exact full matrix call count')
    return {'status':'verified-native-staged-immutable-batched-page-index-construction','native_calls':17,
            'parent_page_report_sha256':pin,'actual_historical_epoch_transitions':48,
            'successes':successes,'refusals':refusals,'native_training_admission_verified':False,
            'os_exclusive_writer_verified':False,'atomic_publication_verified':False,'power_loss_recovery_verified':False,
            'automatic_current_generation_discovery_verified':False,'full_backing_authentication_at_start':False}
