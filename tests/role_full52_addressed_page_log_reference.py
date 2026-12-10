"""Exact address-bound packed-page log model (prospective, no native or OS claims).

V1 proved immutable page COW but uses one file per page and a global
content-addressed pathname. V2 instead puts page bytes in an immutable-prefix
log; each parent binds the exact byte address, size, range, hash and census.
The test owner retains full log bytes solely for independent offline audits.
"""
from collections import Counter,OrderedDict
from dataclasses import dataclass
from hashlib import blake2b,sha256

from tests import role_full52_authenticated_page_index_reference as v1
from tests import role_authenticated_page_reader_reference as reader
from tests import role_authenticated_page_cow_reference as cow
from tests.virtual_role_walk_reference import need

PAGE=4096
HEADER=104
REF=120
LEAF=128
# Preserve V1 admitted support and split rule. The wider physical address
# representation is structural capacity, not an increase to run admission.
PAGE_LOG_CAP=8<<20
ROW_LOG_CAP=8<<20
FRAME_BYTES=360
ZERO=bytes(32)
PAGE_DOMAIN=b'OPL-ROLE-PACKED-PAGE-V2'
FRAME_DOMAIN=b'OPL-ROLE-PACKED-GENERATION-V2'
PAGE_DELTA_DOMAIN=b'OPL-ROLE-PACKED-PAGE-DELTA-V2'
ROW_DELTA_DOMAIN=b'OPL-ROLE-PACKED-ROW-DELTA-V2'


def digest(raw,domain):return blake2b(domain+raw).digest()[:32]


def address(offset,size):
    need(0<=offset<1<<52 and HEADER<size<=PAGE and size<=(1<<52)-offset,'addressed page exact offset/size field')
    return (offset<<12)|(size-1)


@dataclass(frozen=True)
class Ref:
    mark:bytes
    lo:int
    hi:int
    agg:tuple
    address:int

    @property
    def offset(self):return self.address>>12

    @property
    def size(self):return (self.address&4095)+1

    def check(self):
        v1.Ref(self.mark,self.lo,self.hi,self.agg).check()
        need(0<=self.address<1<<64 and address(self.offset,self.size)==self.address,
             'addressed page exact reference address')

    def within(self,extent):
        self.check()
        need(self.offset<=extent and self.size<=extent-self.offset,
             'addressed page reference outside trusted page extent')

    def raw(self):
        self.check()
        return self.mark+v1.words((self.lo,self.hi,*self.agg,self.address))

    @classmethod
    def parse(cls,raw,at):
        need(0<=at<=len(raw) and REF<=len(raw)-at,'addressed page exact complete reference')
        lo,hi,*agg,where=v1.read_words(raw,at+32,11)
        r=cls(raw[at:at+32],lo,hi,tuple(agg),where);r.check()
        return r


@dataclass(frozen=True)
class Node:
    leaf:bool
    items:tuple

    def raw(self):
        need(self.items and len(self.items)<=(v1.LEAF_MAX if self.leaf else v1.BRANCH_MAX),
             'addressed page bounded node capacity')
        agg=v1.add_agg([e.agg for e in self.items])
        lo=self.items[0].key if self.leaf else self.items[0].lo
        hi=self.items[-1].key if self.leaf else self.items[-1].hi
        raw=b'OPLMPI02'+v1.words((int(not self.leaf),len(self.items),lo,hi,*agg))+b''.join(e.raw() for e in self.items)
        need(len(raw)<=PAGE,'addressed page encoded page bound')
        return raw,lo,hi,agg


def parse(raw,ref,fixture,row_extent):
    need(len(raw)==ref.size and raw[:8]==b'OPLMPI02' and digest(raw,PAGE_DOMAIN)==ref.mark,
         'addressed page exact bytes at authenticated physical address')
    kind,n,lo,hi,*agg=v1.read_words(raw,8,12)
    need(kind in (0,1) and (lo,hi,tuple(agg))==(ref.lo,ref.hi,ref.agg),
         'addressed page exact authenticated range and aggregate')
    if kind==0:
        # The leaf descriptor/row format is unchanged. Transform only the
        # node magic into V1 for its independent canonical leaf validation.
        legacy=b'OPLMPI01'+raw[8:]
        prior_ref=v1.Ref(v1.digest(legacy),lo,hi,tuple(agg))
        old=v1.parse_page(legacy,prior_ref,fixture)
        node=Node(True,old.items)
        maximum=max((e.desc[5]+e.desc[6] for e in node.items),default=0)
        need(maximum<=row_extent,'addressed page leaf record outside trusted row extent')
    else:
        need(1<=n<=v1.BRANCH_MAX and len(raw)==HEADER+REF*n,'addressed page complete branch extent')
        children=tuple(Ref.parse(raw,HEADER+i*REF) for i in range(n))
        need(all(a.hi<b.lo for a,b in zip(children,children[1:])),
             'addressed page strictly disjoint ordered child keys')
        # Children must be completely before their immutable parent bytes.
        # This authenticates append-order topology and excludes cycles.
        for child in children:child.within(ref.offset)
        physical=sorted((r.offset,r.offset+r.size) for r in children)
        need(all(a[1]<=b[0] for a,b in zip(physical,physical[1:])),
             'addressed page disjoint direct child physical extents')
        node=Node(False,children);maximum=0
    encoded,rlo,rhi,aggregate=node.raw()
    need((encoded,rlo,rhi,aggregate)==(raw,lo,hi,tuple(agg)),
         'addressed page exact canonical complete node')
    return node,maximum


class Store:
    def __init__(self,fixture,raw=b''):
        need(len(raw)<=PAGE_LOG_CAP,'addressed page bounded reference backing')
        self.fixture=fixture;self.log=bytearray(raw)
        self.cache=OrderedDict();self.receipt=Counter()

    def open(self,ref,page_extent,row_extent):
        need(0<=page_extent<=len(self.log)<=PAGE_LOG_CAP and 0<=row_extent<=ROW_LOG_CAP,
             'addressed page exact generation bounds')
        ref.within(page_extent)
        cached=self.cache.get(ref.address)
        if cached is not None:
            previous,node,maximum=cached
            need(previous==ref and maximum<=row_extent,'addressed page exact cached physical identity and row extent')
            self.cache.move_to_end(ref.address);self.receipt['page_hits']+=1
            return node
        raw=bytes(self.log[ref.offset:ref.offset+ref.size])
        node,maximum=parse(raw,ref,self.fixture,row_extent)
        self.receipt['page_reads']+=1;self.receipt['page_read_bytes']+=len(raw)
        if len(self.cache)==v1.CACHE_PAGES:self.cache.popitem(last=False)
        self.cache[ref.address]=(ref,node,maximum)
        self.receipt['peak_cache']=max(self.receipt['peak_cache'],len(self.cache))
        return node

    def put(self,node,row_extent,prior=None):
        raw,lo,hi,agg=node.raw()
        # Local exact identity reuse needs no global hash→location map.
        # The prior raw page was authenticated as part of this update walk.
        if prior is not None:
            old,old_node=prior
            if old_node.raw()[0]==raw:
                need(digest(raw,PAGE_DOMAIN)==old.mark and old.size==len(raw),
                     'addressed page exact local prior dedup identity')
                self.receipt['dedup_pages']+=1
                return old
        need(len(raw)<=PAGE_LOG_CAP-len(self.log),'addressed page bounded immutable append')
        ref=Ref(digest(raw,PAGE_DOMAIN),lo,hi,agg,address(len(self.log),len(raw)))
        parsed,_=parse(raw,ref,self.fixture,row_extent)
        need(parsed==node,'addressed page independent canonical append validation')
        self.log.extend(raw);self.receipt['page_writes']+=1;self.receipt['page_write_bytes']+=len(raw)
        return ref

    def record(self,e,row_backing,row_extent,epoch):
        if e is None or not e.desc[7]:return None
        offset,size=e.desc[5:7]
        need(row_extent<=len(row_backing) and offset<=row_extent and size<=row_extent-offset,
             'addressed page referenced live row outside trusted epoch extent')
        raw=bytes(row_backing[offset:offset+size])
        need(v1.digest(raw,v1.ROW_DOMAIN)==e.record_digest and
             v1.Entry.from_row(e.desc,raw,epoch,self.fixture)==e,
             'addressed page exact authenticated live record')
        self.receipt['record_reads']+=1;self.receipt['record_bytes']+=size
        return v1.decode(raw,epoch,self.fixture)


def groups(items,cap):return tuple(v1.groups(items,cap))


def bulk(store,entries,row_extent):
    need(entries and [e.key for e in entries]==sorted(set(e.key for e in entries)),
         'addressed page exact sorted unique initial bulk entries')
    refs=[store.put(Node(True,group),row_extent) for group in groups(entries,v1.LEAF_MAX)]
    while len(refs)>1:
        refs=[store.put(Node(False,group),row_extent) for group in groups(refs,v1.BRANCH_MAX)]
    return refs[0]


def lookup(store,root,key,page_extent,row_extent):
    ref=root
    for depth in range(1,5):
        node=store.open(ref,page_extent,row_extent)
        if node.leaf:
            return next((e for e in node.items if e.key==key),None),depth
        ref=node.items[v1.child_at(node.items,key)]
    raise ValueError('addressed page bounded lookup depth')


def update(store,root,changes,old_page_extent,old_row_extent,next_row_extent):
    need(changes and [e.key for e in changes]==sorted(set(e.key for e in changes)) and len(changes)<=cow.CAP,
         'addressed page exact canonical update batch')
    def visit(ref,items,depth):
        need(depth<=4,'addressed page bounded COW update depth')
        node=store.open(ref,old_page_extent,old_row_extent)
        if node.leaf:
            merged={e.key:e for e in node.items}
            for e in items:
                prior=merged.get(e.key)
                need(prior is None or prior.desc[:5]==e.desc[:5],'addressed page immutable descriptor shape')
                merged[e.key]=e
            chunks=groups(tuple(merged[k] for k in sorted(merged)),v1.LEAF_MAX)
        else:
            routed=[[] for _ in node.items]
            for e in items:routed[v1.child_at(node.items,e.key)].append(e)
            children=[]
            for child,batch in zip(node.items,routed):
                children.extend(visit(child,batch,depth+1) if batch else [child])
            chunks=groups(tuple(children),v1.BRANCH_MAX)
        return [store.put(Node(node.leaf,chunk),next_row_extent,(ref,node) if len(chunks)==1 else None) for chunk in chunks]
    refs=visit(root,changes,1)
    while len(refs)>1:
        refs=[store.put(Node(False,group),next_row_extent) for group in groups(refs,v1.BRANCH_MAX)]
    need(len(refs)==1,'addressed page exact successor root')
    return refs[0]


def audit(store,root,backing,epoch,page_extent,row_extent):
    entries={};rows={};locations=[];heights=set()
    def walk(ref,depth,is_root):
        need(depth<=4 and (ref.offset,ref.offset+ref.size) not in locations,'addressed page unique immutable physical path')
        locations.append((ref.offset,ref.offset+ref.size))
        node=store.open(ref,page_extent,row_extent)
        if node.leaf:
            need(is_root or len(node.items)>=v1.LEAF_MAX//2,'addressed page independently audited leaf occupancy')
            heights.add(depth)
            for e in node.items:
                k=e.desc[:3]
                need(k not in entries,'addressed page independently audited unique canonical key')
                entries[k]=e;value=store.record(e,backing,row_extent,epoch)
                if value is not None:rows[k]=value
        else:
            need(len(node.items)>=(2 if is_root else v1.BRANCH_MAX//2),'addressed page independently audited branch occupancy')
            for child in node.items:walk(child,depth+1,False)
    walk(root,1,True)
    locations.sort()
    need(len(heights)==1 and all(a[1]<=b[0] for a,b in zip(locations,locations[1:])) and
         v1.add_agg([e.agg for e in entries.values()])==root.agg,
         'addressed page complete independent balanced nonoverlapping aggregate audit')
    return entries,rows,next(iter(heights)),len(locations)


@dataclass(frozen=True)
class Generation:
    epoch:int
    rows:int
    pages:int
    prior_rows:int
    prior_pages:int
    identity:bytes
    prior_mark:bytes
    row_mark:bytes
    page_mark:bytes
    root:Ref

    def check(self):
        need(32<=self.epoch<=48 and 0<=self.prior_rows<=self.rows<=ROW_LOG_CAP and
             0<=self.prior_pages<=self.pages<=PAGE_LOG_CAP and len(self.identity)==96 and
             len(self.prior_mark)==len(self.row_mark)==len(self.page_mark)==32 and
             self.row_mark!=ZERO and self.page_mark!=ZERO and
             ((self.prior_mark==ZERO and self.prior_pages==self.prior_rows==0) if self.epoch==32
              else (self.prior_mark!=ZERO and self.prior_pages>0 and self.prior_rows>0)),
             'addressed page exact generation identity/extent chain shape')
        self.root.within(self.pages)
        need(self.root.agg[7]<=self.rows,'addressed page live census within trusted row extent')

    def raw(self):
        self.check()
        raw=(b'OPLMAG02'+v1.words((self.epoch,self.rows,self.pages,self.prior_rows,self.prior_pages))+
             self.identity+self.prior_mark+self.row_mark+self.page_mark+self.root.raw())
        need(len(raw)==FRAME_BYTES,'addressed page exact generation extent')
        return raw

    @property
    def mark(self):return digest(self.raw(),FRAME_DOMAIN)

    @classmethod
    def read(cls,raw,trust,identity,epoch,actual_rows,actual_pages):
        need(len(raw)==FRAME_BYTES and raw[:8]==b'OPLMAG02' and digest(raw,FRAME_DOMAIN)==trust,
             'addressed page exact externally authenticated generation')
        words=v1.read_words(raw,8,5)
        result=cls(*words,raw[48:144],raw[144:176],raw[176:208],raw[208:240],Ref.parse(raw,240))
        result.check()
        need(result.identity==identity and result.epoch==epoch and result.rows<=actual_rows and
             result.pages<=actual_pages and result.raw()==raw,
             'addressed page exact expected game/profile/seed, epoch and available prefix')
        return result


def frame(epoch,identity,root,rows,pages,prior=None):
    start_row=0 if prior is None else prior.rows
    start_page=0 if prior is None else prior.pages
    mark=ZERO if prior is None else prior.mark
    result=Generation(epoch,len(rows),len(pages),start_row,start_page,identity,mark,
                      digest(bytes(rows[start_row:]),ROW_DELTA_DOMAIN),
                      digest(bytes(pages[start_page:]),PAGE_DELTA_DOMAIN),root)
    need(prior is None or (epoch==prior.epoch+1 and prior.identity==identity),
         'addressed page exact forward generation chain')
    result.check();return result


def check_chain(frames,rows,pages,identity):
    need(frames and frames[0].epoch==32 and len(frames)<=17,
         'addressed page full generation chain must begin at the named prior')
    old=None
    for g in frames:
        current=Generation.read(g.raw(),g.mark,identity,g.epoch,len(rows),len(pages))
        need(current==g and (old is None or (g.epoch==old.epoch+1 and g.prior_mark==old.mark and
             (g.prior_rows,g.prior_pages)==(old.rows,old.pages))) and
             digest(bytes(rows[g.prior_rows:g.rows]),ROW_DELTA_DOMAIN)==g.row_mark and
             digest(bytes(pages[g.prior_pages:g.pages]),PAGE_DELTA_DOMAIN)==g.page_mark,
             'addressed page full independent generation/delta chain authentication')
        old=g
    need(old is not None and old.rows==len(rows) and old.pages==len(pages),
         'addressed page exact cumulative chain extents')



def controls(fixture,frames,page_log,row_log):
    from dataclasses import replace
    g=frames[0];last=frames[-1]
    expected=[]
    def refusal(name,fn,match):
        try:fn()
        except ValueError as error:
            need(match in str(error),'addressed page exact adverse reason '+name+': '+str(error))
            expected.append(name)
        else:raise ValueError('addressed page adverse case accepted '+name)
    def reopen(gen,current_pages=page_log,current_rows=row_log,trust=None,identity=None):
        return Generation.read(gen.raw(),gen.mark if trust is None else trust,
                               gen.identity if identity is None else identity,gen.epoch,
                               len(current_rows),len(current_pages))
    refusal('incorrect-trusted-frame',lambda:reopen(g,trust=ZERO),'externally authenticated generation')
    refusal('incorrect-game-profile-seed',lambda:reopen(g,identity=bytes(96)),'expected game/profile/seed')
    refusal('short-physical-prefix',lambda:reopen(g,current_pages=page_log[:g.pages-1]),'available prefix')
    # Older trust can open against later append-only physical extents; do not
    # include the future bytes in the accessible generation extent.
    need(reopen(g)==g,'addressed page old generation survives later append suffixes')
    old=Store(fixture,page_log);root=old.open(g.root,g.pages,g.rows)
    need(not root.leaf,'addressed page actual nontrivial initial root adverse case')
    child=root.items[0]
    wrong_cached=replace(g.root,mark=bytes([0xFF])*32)
    refusal('reauthenticated-conflicting-cached-reference',lambda:old.open(wrong_cached,g.pages,g.rows),
            'exact cached physical identity and row extent')
    refusal('missing-chain-predecessor',lambda:check_chain(frames[1:],row_log,page_log,g.identity),
            'must begin at the named prior')
    corrupted=bytearray(page_log);corrupted[child.offset+child.size-1]^=1
    lazy=Store(fixture,corrupted)
    need(lazy.open(g.root,g.pages,g.rows)==root and lazy.receipt['page_reads']==1,
         'addressed page root-only open does not magically authenticate offpath bytes')
    refusal('accessed-corrupt-child',lambda:lookup(lazy,g.root,child.lo,g.pages,g.rows),'exact bytes at authenticated physical address')
    refusal('full-chain-corrupt-delta',lambda:check_chain(frames,row_log,corrupted,g.identity),'generation/delta chain authentication')
    corrupted_root=bytearray(page_log);corrupted_root[g.root.offset]^=1
    refusal('accessed-corrupt-root',lambda:Store(fixture,corrupted_root).open(g.root,g.pages,g.rows),'exact bytes at authenticated physical address')
    need(g.root.offset>0,'addressed page nonzero actual root address')
    wrong_ref=replace(g.root,address=address(g.root.offset-1,g.root.size))
    forged=replace(g,root=wrong_ref)
    need(reopen(forged)==forged,'addressed page reauthenticated wrong offset frame control')
    refusal('reauthenticated-wrong-root-offset',lambda:Store(fixture,page_log).open(wrong_ref,g.pages,g.rows),'exact bytes at authenticated physical address')
    alien=replace(child,address=address(g.root.offset,child.size))
    malformed=Node(False,(alien,*root.items[1:]))
    raw,lo,hi,agg=malformed.raw()
    forged_root=Ref(digest(raw,PAGE_DOMAIN),lo,hi,agg,g.root.address)
    malformed_log=bytearray(page_log);malformed_log[g.root.offset:g.root.offset+g.root.size]=raw
    refusal('reauthenticated-forward-child-address',
            lambda:Store(fixture,malformed_log).open(forged_root,g.pages,g.rows),'outside trusted page extent')
    need(len(root.items)>=2,'addressed page actual distinct child alias control')
    alias=replace(root.items[1],address=root.items[0].address)
    aliased=Node(False,(root.items[0],alias,*root.items[2:]))
    raw,lo,hi,agg=aliased.raw()
    alias_root=Ref(digest(raw,PAGE_DOMAIN),lo,hi,agg,g.root.address)
    alias_log=bytearray(page_log);alias_log[g.root.offset:g.root.offset+g.root.size]=raw
    refusal('reauthenticated-aliased-child-extent',lambda:Store(fixture,alias_log).open(alias_root,g.pages,g.rows),
            'disjoint direct child physical extents')
    # A later root with matching digest is not available under an older
    # extent; no accidental use of the physical append suffix.
    need(last.root.offset+last.root.size>g.pages,'addressed page actual later root beyond prior extent')
    refusal('future-root-under-old-extent',lambda:old.open(last.root,g.pages,g.rows),'outside trusted page extent')
    entries,_,_,_=audit(Store(fixture,page_log),g.root,row_log,g.epoch,g.pages,g.rows)
    live=next(e for e in entries.values() if e.desc[7])
    latest=max((e for e in entries.values() if e.desc[7]),key=lambda e:e.desc[5]+e.desc[6])
    shortened=latest.desc[5]+latest.desc[6]-1
    need(g.root.agg[7]<=shortened<g.rows,'addressed page actual trusted row extent control')
    trimmed=replace(g,rows=shortened)
    need(reopen(trimmed)==trimmed,'addressed page reauthenticated trimmed row extent')
    refusal('reauthenticated-trimmed-row-extent',
            lambda:lookup(Store(fixture,page_log),g.root,latest.key,g.pages,shortened),
            'leaf record outside trusted row extent')
    tampered=bytearray(row_log);tampered[live.desc[5]]^=1
    refusal('accessed-corrupt-live-row',lambda:old.record(live,tampered,g.rows,g.epoch),'authenticated live record')
    # Exact identity upsert on an already known absent key must reuse the
    # physical path, with empty page and row delta digests and unchanged root.
    unchanged=next(e for e in entries.values() if not e.desc[7])
    dedup=Store(fixture,page_log[:g.pages]);dedup.open(g.root,g.pages,g.rows)
    successor=update(dedup,g.root,(unchanged,),g.pages,g.rows,g.rows)
    next_frame=frame(33,g.identity,successor,row_log[:g.rows],dedup.log,g)
    check_chain((g,next_frame),row_log[:g.rows],dedup.log,g.identity)
    need(successor==g.root and bytes(dedup.log)==page_log[:g.pages] and
         dedup.receipt['page_writes']==0 and dedup.receipt['dedup_pages']>0 and
         next_frame.rows==g.rows and next_frame.pages==g.pages,
         'addressed page exact local physical dedup with no new page or record bytes')
    return {'refusals':expected,'old_root_with_future_physical_suffix_success':True,
            'offpath_corruption_root_only_scope_success':True,
            'deduplicated_identity_update':dict(dedup.receipt)}


def case_study(source,handoff,fixture,emit=None):
    proof=cow.case_study(source,handoff,fixture)
    original=proof['prior'];v1_objects=reader.pages(original)
    prior_root,prior_extent,filter_owner=reader.generation(original['generation32.bin'],proof['trust'],32)
    entries,values,_,_=v1.audit(v1.Store(fixture,v1_objects),prior_root,original['rows32.bin'],32)
    identity=source['before']['manifest32.bin'][16:112]
    need(len(identity)==96 and identity==source['sequential_after']['manifest48.bin'][16:112],
         'addressed page preserved actual game/profile/seed identity')
    backing=bytearray(original['rows32.bin'])
    store=Store(fixture);root=bulk(store,tuple(entries.values()),len(backing))
    initial_log=bytes(store.log);initial_receipt=dict(store.receipt)
    frames=[frame(32,identity,root,backing,store.log)]
    checked,decoded,height,reachable=audit(Store(fixture,store.log),root,backing,32,len(store.log),len(backing))
    need(checked==entries and decoded==values and root.agg==prior_root.agg,
         'addressed page exact initial full independent state')
    legacy=v1.Store(fixture,v1_objects);legacy.open(prior_root)
    store.receipt.clear();store.open(root,len(store.log),len(backing))
    plan=handoff['plan'];cursor=0;max_depth=0;epochs=[]
    for epoch,changes,segment in proof['groups']:
        g=frames[-1]
        # The same actual prior policy Stage keys, in original observed order,
        # are looked up with a shared cache before applying the same upserts.
        while cursor<len(plan) and plan[cursor]['generation']==epoch-1:
            row=plan[cursor];key=row['key']
            item,depth=lookup(store,root,key,g.pages,g.rows)
            baseline,old_depth=v1.lookup(legacy,prior_root,key)
            need(item==baseline and depth==old_depth and
                 (None if item is None else item.raw().hex())==row['entry_wire'] and
                 store.record(item,backing,g.rows,g.epoch)==legacy.record(baseline,backing,g.epoch),
                 'addressed page exact actual historical Stage lookup and live bytes')
            max_depth=max(max_depth,depth);cursor+=1
        previous=bytes(store.log);prior_rows=len(backing)
        backing.extend(segment)
        for e in changes:
            key=e.desc[:3]
            entries[key]=e
            if e.desc[7]:
                offset,size=e.desc[5:7]
                need(v1.Entry.from_row(e.desc,backing[offset:offset+size],epoch,fixture)==e,
                     'addressed page exact independent changed compact record')
                values[key]=v1.decode(backing[offset:offset+size],epoch,fixture)
            else:values.pop(key,None)
        root=update(store,root,changes,g.pages,g.rows,len(backing))
        prior_root=v1.update_many(legacy,prior_root,changes)
        expected_root,_,_=reader.generation(handoff['items'][f'generation{epoch}.bin'],handoff['trust'][epoch],epoch)
        successor=frame(epoch,identity,root,backing,store.log,g)
        need(prior_root==expected_root and root.agg==prior_root.agg and store.log[:len(previous)]==previous and
             successor.prior_rows==prior_rows and successor.prior_pages==len(previous),
             'addressed page exact shared aggregate and immutable prior page prefix')
        frames.append(successor)
        verified,actual,new_height,new_pages=audit(Store(fixture,store.log),root,backing,epoch,successor.pages,successor.rows)
        need(verified==entries and actual==values and
             bytes(backing)==handoff['items']['rows48.bin'][:len(backing)],
             'addressed page exact full independent epoch numeric state')
        epochs.append({'epoch':epoch,'generation_digest':successor.mark.hex(),'root_digest':root.mark.hex(),
                       'root_address':root.address,'rows_extent':successor.rows,'pages_extent':successor.pages,
                       'root_aggregate':root.agg,'reachable_pages':new_pages,'height':new_height})
    need(cursor==len(plan) and bytes(backing)==handoff['items']['rows48.bin'] and store.log[:len(initial_log)]==initial_log,
         'addressed page exact actual final backing and original immutable page prefix')
    check_chain(frames,backing,store.log,identity)
    checked,decoded,_,_=audit(Store(fixture,store.log),frames[0].root,backing,32,frames[0].pages,frames[0].rows)
    original_entries,original_values,_,_=v1.audit(v1.Store(fixture,v1_objects),reader.generation(original['generation32.bin'],proof['trust'],32)[0],
                                                 original['rows32.bin'],32)
    need(checked==original_entries and decoded==original_values,'addressed page exact preserved old generation after full continuation')
    # Isolated lookup-only filter results are intentionally not promoted into
    # this integrated combined path. V2 has no fixed global negative filter.
    old=legacy.receipt;current=store.receipt
    need(old['live_record_reads']==current['record_reads'] and old['live_record_read_bytes']==current['record_bytes'] and
         old['page_read_misses']==current['page_reads'] and old['new_page_writes']==current['page_writes'] and
         old['deduplicated_page_writes']==current['dedup_pages'],
         'addressed page exact paired integrated page/record operation inventory')
    reopened=Store(fixture,store.log);reopened.open(frames[0].root,frames[0].pages,frames[0].rows)
    artifacts={'pages32.bin':initial_log,'pages48.bin':bytes(store.log),'rows32.bin':original['rows32.bin'],
               'rows48.bin':bytes(backing),'lookup-plan.json':handoff['items']['lookup-plan.json'],
               'upsert-plan.bin':cow.query(proof['trust'],proof['groups'])}
    artifacts.update({f'generation{g.epoch}.bin':g.raw() for g in frames})
    if emit is not None:emit(artifacts)
    return {'seed':proof['seed'],'initial_page_log_bytes':len(initial_log),'final_page_log_bytes':len(store.log),
            'initial_page_build':initial_receipt,'initial_height':height,'initial_reachable_pages':reachable,
            'root_only_reopen':dict(reopened.receipt),'generation_frame_bytes':FRAME_BYTES,
            'v1_combined_receipt':dict(old),'v2_combined_receipt':dict(current),
            'immutable_log_prefix_verified':True,'actual_stage_queries':cursor,'max_depth':max_depth,
            'full_independent_successor_audits':16,'chain_delta_bytes_audited':True,'epochs':epochs,
            'logical_v1_page_object_open_read_calls':old['page_read_misses'],
            'logical_v1_page_object_create_calls':old['new_page_writes'],
            'v2_named_page_backing_streams':1,'actual_os_open_or_elapsed_timing_verified':False,
            'adverse_controls':controls(fixture,frames,store.log,backing),
            'artifacts':[{ 'name':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
                         for name,raw in sorted(artifacts.items())]}


def structural_snapshot(n):
    # Balanced nonroot leaves contain >=15 entries; nonroot branches
    # contain >=16 children and the root (if a branch) at least two.
    # Sum of child references = total pages - 1 for a tree, not all
    # historical append versions. This is a one-snapshot wire bound.
    need(n>0,'addressed page positive structural support')
    if n<=v1.LEAF_MAX:
        leaves,branches=1,0
    else:
        leaves=n//(v1.LEAF_MAX//2)
        branches=(leaves+13)//15
    pages=leaves+branches
    wire=n*LEAF+HEADER*pages+REF*(pages-1)
    return {'indexed_descriptors':n,'minimum_leaf_descriptor_bytes':n*LEAF,
            'upper_one_snapshot_pages':pages,'upper_one_snapshot_packed_page_bytes':wire,
            'maximum_balanced_lookup_pages':v1.forecast_bound(n)['maximum_balanced_lookup_page_count'],
            'full_materialization_admitted':False,'excludes_numeric_backing_and_historical_COW_versions':True}


def report(emit=None):
    sources,_=v1.pinned();handoffs,pin=reader.pinned();fixture=v1.FixtureOrbit()
    need(set(sources)==set(handoffs),'addressed page exact original seed inventory')
    results=[case_study(sources[i],handoffs[i],fixture,None if emit is None else lambda artifacts,i=i:emit(i,artifacts))
             for i in sources]
    need(sum(r['actual_stage_queries'] for r in results)==940,'addressed page complete actual historical Stage census')
    return {'status':'prospective-exact-address-bound-packed-page-log','parent_page_report_sha256':pin,
            'native_calls':0,'exact_admitted_page_log_bytes_cap':PAGE_LOG_CAP,'exact_admitted_row_log_bytes_cap':ROW_LOG_CAP,
            'structural_address_offset_bits':52,'structural_page_size_bits':12,'max_page_bytes':PAGE,
            'physical_address_not_a_resource_admission_increase':True,'branch_reference_bytes':REF,
            'leaf_entry_bytes':LEAF,'fixed_cache_pages':v1.CACHE_PAGES,'generation_frame_bytes':FRAME_BYTES,
            'negative_filter_omitted':True,'full_prefix_audit_at_root_reopen':False,'full_chain_offline_audit':True,
            'native_training_admission_verified':False,'os_exclusive_writer_verified':False,
            'atomic_publication_verified':False,'power_loss_recovery_verified':False,
            'structural_snapshot_forecasts':[structural_snapshot(n) for n in (1600,850866,686363758366,15875591230356)],
            'seeds':results}
