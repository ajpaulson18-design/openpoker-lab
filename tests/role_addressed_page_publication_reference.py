"""Independent process-level addressed page publication transition reference.

Every crash boundary uses the original actual packed page/row delta. The
expected physical tails, current pointer and subsequent recovery are exact
raw bytes; no process-crash result is elevated to physical power-loss proof.
"""
from dataclasses import replace
from hashlib import sha256
import struct
from tests.opponent_role_epoch_reference import Q,allocate
from tests.virtual_role_walk_wire_reference import quantizer_work
from tests import role_addressed_page_log_native_reference as native
from tests import role_full52_addressed_page_log_reference as model
from tests.virtual_role_walk_reference import need

v1=model.v1
OUTPUT_CAP=1024
REQUEST_CAP=216+360+128*4096+64*289
FAILPOINTS=tuple(range(1,9))


def digest(raw):return sha256(raw).hexdigest()


def inventory(items):return native.inventory(items)


def query(action,g,*,candidate=None,page_delta=b'',row_delta=b'',point=0,trust=None,identity=None,next_trust=None):
    need(action in (0,1,2) and 0<=point<=8,'publisher independent named request mode')
    trust=g.mark if trust is None else trust
    identity=g.identity if identity is None else identity
    if action==0:
        need(candidate is not None,'publisher independent candidate request')
        next_trust=candidate.mark if next_trust is None else next_trust
        tail=candidate.raw()+page_delta+row_delta
    else:
        need(candidate is None and not page_delta and not row_delta and not point,
             'publisher independent exact recovery/hold request')
        next_trust=bytes(32);tail=b''
    raw=b'OPLMPU01'+v1.words((1,action,g.epoch,point,len(page_delta),len(row_delta)))+identity+trust+next_trust+tail
    need(len(raw)<=REQUEST_CAP,'publisher independent bounded request')
    return raw


def proof(action,g,receipt):
    raw=b'OPLMPA01'+v1.words((1,action))+g.raw()+g.mark+v1.words(receipt)
    return raw+v1.words((len(raw)+8,))


def state(g,pages,rows):
    return {'current.bin':g.raw(),'pages.bin':bytes(pages[:g.pages]),'rows.bin':bytes(rows[:g.rows]),'writer.lock':b''}


def generations(case):
    items=case['parent_items'];identity=case['identity']
    pages,rows=items['pages48.bin'],items['rows48.bin']
    g=[]
    for epoch in range(32,49):
        raw=items[f'generation{epoch}.bin']
        frame=model.Generation.read(raw,model.digest(raw,model.FRAME_DOMAIN),identity,epoch,len(rows),len(pages))
        g.append(frame)
    model.check_chain(g,rows,pages,identity)
    return g,pages,rows


def deltas(old,next_,pages,rows):
    need(next_.epoch==old.epoch+1 and next_.prior_mark==old.mark and
         (next_.prior_pages,next_.prior_rows)==(old.pages,old.rows),
         'publisher independent actual candidate chain')
    pd=pages[old.pages:next_.pages];rd=rows[old.rows:next_.rows]
    need(model.digest(pd,model.PAGE_DELTA_DOMAIN)==next_.page_mark and
         model.digest(rd,model.ROW_DELTA_DOMAIN)==next_.row_mark,
         'publisher independent actual candidate delta digests')
    return pd,rd


def delta_census(old,next_,prior,pd,rd,fixture):
    # Independent reference counts exact appended pages, newly referenced
    # records and old-child verification calls. It audits the complete
    # candidate state separately, not by trusting the native receipt.
    at=0;objects={};parents={};new_rows=[];old_reads=0
    while at<len(pd):
        kind,count,lo,hi,*agg=v1.read_words(pd,at+8,12)
        need(kind in (0,1) and 1<=count<=(v1.LEAF_MAX if not kind else v1.BRANCH_MAX),
             'publisher independent exact new page framing')
        extent=model.HEADER+count*(model.REF if kind else model.LEAF)
        raw=pd[at:at+extent]
        ref=model.Ref(model.digest(raw,model.PAGE_DOMAIN),lo,hi,tuple(agg),model.address(old.pages+at,extent))
        node,_=model.parse(raw,ref,fixture,next_.rows)
        need(ref.offset not in objects,'publisher independent unique append-page address')
        if node.leaf:
            for e in node.items:
                if e.desc[7] and e.desc[5]>=old.rows:new_rows.append(e)
                elif e.desc[7]:need(e.desc[5]+e.desc[6]<=old.rows,'publisher independent old row extent')
        else:
            for child in node.items:
                if child.offset<old.pages:
                    old_reads+=1
                    model.parse(prior['pages.bin'][child.offset:child.offset+child.size],child,fixture,old.rows)
                else:
                    need(objects.get(child.offset)==child and not parents.get(child.offset),
                         'publisher independent exact singly-parented prior new child')
                    parents[child.offset]=1
        objects[ref.offset]=ref;at+=extent
    need(at==len(pd) and len(objects)<=128,'publisher independent bounded complete page delta')
    if objects:
        need(list(objects.values())[-1]==next_.root and
             set(parents)==set(objects)-{next_.root.offset},'publisher independent all new pages singly reachable')
    else:need(next_.root==old.root,'publisher independent zero page delta exact root')
    cursor=0;qwork=0
    for e in sorted(new_rows,key=lambda e:e.desc[5]):
        offset,size=e.desc[5:7]
        need(offset==old.rows+cursor and v1.Entry.from_row(e.desc,rd[cursor:cursor+size],next_.epoch,fixture)==e,
             'publisher independent exact new record bytes/offset')
        numeric=v1.decode(rd[cursor:cursor+size],next_.epoch,fixture)
        need(sum(numeric[2])%Q==0 and tuple(numeric[3])==allocate(numeric[1]),
             'publisher independent complete old durable training average mass and exact quantizer')
        qwork+=quantizer_work(numeric[1]);cursor+=size
    need(cursor==len(rd) and len(new_rows)<=64 and qwork<=64*12000,'publisher independent exhaustive new row delta')
    return len(objects),len(new_rows),old_reads,qwork


def recovery(before,g):
    need(before['current.bin']==g.raw() and len(before['pages.bin'])>=g.pages and len(before['rows.bin'])>=g.rows,
         'publisher independent trusted physical current recovery')
    r=len(before['rows.bin'])-g.rows;p=len(before['pages.bin'])-g.pages
    temp=int('current.next' in before)
    need(not temp or len(before['current.next'])<=model.FRAME_BYTES,'publisher independent bounded stale temp')
    return state(g,before['pages.bin'],before['rows.bin']),(
        g.epoch,g.epoch,r,p,temp,0,0,0,0,0,int(r>0),int(p>0),0,0,0,0)


def published(before,old,next_,pd,rd,fixture):
    clean,receipt=recovery(before,old)
    n,records,old_reads,qwork=delta_census(old,next_,clean,pd,rd,fixture)
    pages=clean['pages.bin']+pd;rows=clean['rows.bin']+rd
    need(len(pages)==next_.pages and len(rows)==next_.rows,
         'publisher independent exact published extents')
    after=state(next_,pages,rows)
    return after,(old.epoch,next_.epoch,*receipt[2:5],len(rd),len(pd),n,records,old_reads,
                  receipt[10]+1,receipt[11]+1,1,1,records,qwork)


def crashed(before,old,next_,pd,rd,point):
    clean,_=recovery(before,old)
    need(point in FAILPOINTS,'publisher independent named crash point')
    out=dict(clean)
    if point==2:out['rows.bin']+=rd[:len(rd)//2]
    elif point>=3:out['rows.bin']+=rd
    if point==4:out['pages.bin']+=pd[:len(pd)//2]
    elif point>=5:out['pages.bin']+=pd
    if point==6:out['current.next']=next_.raw()
    if point>=7:out['current.bin']=next_.raw()
    return out


def check_state(actual,g,fixture,original=None):
    need(actual==state(g,actual['pages.bin'],actual['rows.bin']),
         'publisher exact final named authoritative artifact inventory')
    checked=model.Generation.read(actual['current.bin'],g.mark,g.identity,g.epoch,len(actual['rows.bin']),len(actual['pages.bin']))
    entries,values,_,_=model.audit(model.Store(fixture,actual['pages.bin']),checked.root,actual['rows.bin'],
                                   checked.epoch,checked.pages,checked.rows)
    if original is not None:
        old,prior=original
        need(actual['pages.bin'][:old.pages]==prior['pages.bin'] and actual['rows.bin'][:old.rows]==prior['rows.bin'],
             'publisher exact immutable old page and row prefix')
        before=model.audit(model.Store(fixture,prior['pages.bin']),old.root,prior['rows.bin'],old.epoch,old.pages,old.rows)
        after=model.audit(model.Store(fixture,actual['pages.bin']),old.root,actual['rows.bin'],old.epoch,old.pages,old.rows)
        need(before==after,'publisher old generation remains exact after publication')
    return len(entries),len(values)


def ordinary_cases(observe,cases,fixture):
    summary=[]
    for i,case in cases.items():
        frames,pages,rows=generations(case)
        prior,second,third=frames[:3]
        pd,rd=deltas(prior,second,pages,rows)
        need(pd and rd,'publisher actual nonempty first historical page and row deltas')
        before=state(prior,pages,rows)
        # The first actual successor and the next actual successor each
        # independently reconstruct complete exact policy/descriptor state.
        check_state(before,prior,fixture)
        expected_second,success_receipt=published(before,prior,second,pd,rd,fixture)
        check_state(expected_second,second,fixture,(prior,before))
        pd2,rd2=deltas(second,third,pages,rows)
        expected_third,_=published(expected_second,second,third,pd2,rd2,fixture)
        check_state(expected_third,third,fixture,(prior,before))
        label=f'seed{i}-normal'
        raw,err,after,code=observe(label,label,query(0,prior,candidate=second,page_delta=pd,row_delta=rd),before,0)
        need(code==0 and not err and raw==proof(0,second,success_receipt) and after==expected_second,
             'publisher actual normal exact pointer and immutable append bytes '+label)
        summary.append({'label':label,'seed':case['seed'],'status':'published','receipt':success_receipt,
                        'final':inventory(after)})
        for point in FAILPOINTS:
            label=f'seed{i}-crash{point}';expected_crash=crashed(before,prior,second,pd,rd,point)
            raw,err,after,code=observe(label,label,query(0,prior,candidate=second,page_delta=pd,row_delta=rd,point=point),before,90+point)
            need(code==90+point and not raw and not err and after==expected_crash,
                 'publisher actual process crash exact current and physical tails '+label)
            trusted=prior if point<7 else second
            recovered,recover_receipt=recovery(after,trusted)
            raw,err,after_recovery,code=observe(label+'-recover',label,query(1,trusted),after,0)
            need(code==0 and not err and raw==proof(1,trusted,recover_receipt) and after_recovery==recovered,
                 'publisher actual same-directory process restart recovery '+label)
            target=second if point<7 else third
            next_pd,next_rd=(pd,rd) if point<7 else (pd2,rd2)
            after_publish,receipt=published(recovered,trusted,target,next_pd,next_rd,fixture)
            raw,err,final,code=observe(label+'-continue',label,query(0,trusted,candidate=target,page_delta=next_pd,row_delta=next_rd),recovered,0)
            need(code==0 and not err and raw==proof(0,target,receipt) and final==after_publish and
                 final==(expected_second if point<7 else expected_third),
                 'publisher actual exact continuation after crash recovery '+label)
            summary.append({'label':label,'seed':case['seed'],'status':'crash-recovered-and-continued','crash_exit':90+point,
                            'point':point,'authoritative_epoch_after_crash':trusted.epoch,'post_crash':inventory(expected_crash),
                            'recovery_receipt':recover_receipt,'continuation_receipt':receipt,'final':inventory(final)})
    return summary



def authenticated_native_origin(cases):
    from scripts import joint_evidence_archive as archive,replay_joint_two_epoch_packet as helper
    from scripts import replay_role_full52_addressed_page_log_native as parent
    _,packet,_=archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
                            labels=('observations','builds','objects'),packager='package_role_full52_addressed_page_log_native1.py.txt')
    files=packet['observations'];result=files['normal/result.json']
    processes,_=helper.process_receipts(files)
    decoded=helper.decode(result)
    need(len(processes)==48 and decoded['native_calls']==24 and result==files['optimized/result.json'] and digest(result)==parent.REPORT,
         'publisher actual authenticated paired native packed-log origin')
    for i,case in cases.items():
        items=case['parent_items']
        for mode in ('normal','optimized'):
            prefix=f'{mode}/seed{i}'
            before={k[len(prefix+'-prior-before/'):]:v for k,v in files.items() if k.startswith(prefix+'-prior-before/')}
            after={k[len(prefix+'-stage-after/'):]:v for k,v in files.items() if k.startswith(prefix+'-stage-after/')}
            need(before==case['prior'] and items['pages32.bin']+after['pages.delta']==items['pages48.bin'] and
                 items['rows32.bin']+after['rows.delta']==items['rows48.bin'] and
                 all(items[n]==raw for n,raw in after.items() if n.startswith('generation')) and
                 processes[prefix]['exit']==0,
                 'publisher exact actual native original success and all generation bytes')
    return digest(result)


def emitted_pages(old,next_,pd,fixture):
    at=0;pages=[]
    while at<len(pd):
        kind,n,lo,hi,*agg=v1.read_words(pd,at+8,12)
        extent=model.HEADER+n*(model.REF if kind else model.LEAF)
        raw=pd[at:at+extent]
        ref=model.Ref(model.digest(raw,model.PAGE_DOMAIN),lo,hi,tuple(agg),model.address(old.pages+at,extent))
        node,_=model.parse(raw,ref,fixture,next_.rows)
        pages.append((ref,node));at+=extent
    need(at==len(pd) and pages and pages[-1][0]==next_.root,'publisher exact actual emitted page graph')
    return pages


def rewritten_record(old,next_,pd,rd,entry,replacement,raw,fixture):
    need(entry.desc==replacement.desc and len(raw)==entry.desc[6],
         'publisher reauthenticated adverse record preserves exact wire extent and descriptor')
    row=bytearray(rd);at=entry.desc[5]-old.rows
    row[at:at+len(raw)]=raw
    changed={};result=bytearray();replaced=0
    for ref,node in emitted_pages(old,next_,pd,fixture):
        if node.leaf:
            items=[]
            for e in node.items:
                if e==entry:items.append(replacement);replaced+=1
                else:items.append(e)
        else:
            items=[changed.get(child.address,child) for child in node.items]
        encoded,lo,hi,agg=model.Node(node.leaf,tuple(items)).raw()
        need(len(encoded)==ref.size,'publisher unchanged adverse page physical extent')
        rewritten=model.Ref(model.digest(encoded,model.PAGE_DOMAIN),lo,hi,agg,ref.address)
        changed[ref.address]=rewritten;result.extend(encoded)
    need(replaced==1 and len(result)==len(pd),'publisher exact fully reauthenticated adverse page chain')
    forged=replace(next_,page_mark=model.digest(bytes(result),model.PAGE_DELTA_DOMAIN),
                   row_mark=model.digest(bytes(row),model.ROW_DELTA_DOMAIN),root=changed[next_.root.address])
    return forged,bytes(result),bytes(row)


def invalid_record_cases(old,next_,pd,rd,fixture):
    live=[]
    for _,node in emitted_pages(old,next_,pd,fixture):
        if node.leaf:
            for entry in node.items:
                if entry.desc[7] and entry.desc[5]>=old.rows:
                    at=entry.desc[5]-old.rows
                    raw=rd[at:at+entry.desc[6]]
                    live.append((entry,raw,v1.decode(raw,next_.epoch,fixture)))
    entry,raw,numeric=next((e,r,n) for e,r,n in live if any(n[2]) and sum(n[2])<next_.epoch*Q)
    shape,regrets,averages,units=numeric
    altered=list(averages);altered[0]+=1
    need(sum(averages)%Q==0 and sum(altered)%Q!=0,'publisher actual invalid fractional total average adversary')
    bits=v1.encode((shape,regrets,tuple(altered),units),next_.epoch,fixture)
    replacement=v1.Entry.from_row(entry.desc,bits,next_.epoch,fixture)
    forged,pp,rr=rewritten_record(old,next_,pd,rd,entry,replacement,bits,fixture)
    yield ('reauthenticated-nonintegral-average-mass',forged,pp,rr,
           'durable training restored average mass or neutral policy')
    selected=None
    for entry,raw,numeric in live:
        shape,regrets,averages,units=numeric
        positives=[i for i,(r,u) in enumerate(zip(regrets,units)) if r>0 and u>0]
        if len(positives)>=2 and entry.policy_cells:
            selected=entry,raw,numeric,positives;break
    need(selected is not None,'publisher actual multi-positive nonuniform policy adversary')
    entry,raw,(shape,regrets,averages,units),positive=selected
    donor,receiver=positive[:2];altered=list(units);altered[donor]-=1;altered[receiver]+=1
    need(sum(altered)==Q and tuple(altered)!=allocate(regrets) and tuple(altered)!=v1.uniform(shape[4]) and
         all(not u or r>0 for r,u in zip(regrets,altered)),
         'publisher actual same-support but incorrect exact quantizer adversary')
    flags=raw[32]>>3;need(flags&4,'publisher original explicit policy frame family')
    stride=48*bool(flags&1)+8*bool(flags&2)+8
    bits=bytearray(raw)
    for i,value in enumerate(altered):struct.pack_into('<Q',bits,33+i*stride+stride-8,value)
    # The legacy compact row shape, partition, byte sizes, census and
    # positive support still pass. Independent exact allocate must refuse.
    try:v1.decode(bytes(bits),next_.epoch,fixture)
    except ValueError as error:need('exact Q52 policy' in str(error),'publisher independent exact quantizer adverse refusal')
    else:raise ValueError('publisher independent incorrect Q52 allocation admitted')
    replacement=replace(entry,record_digest=v1.digest(bytes(bits),v1.ROW_DOMAIN))
    forged,pp,rr=rewritten_record(old,next_,pd,rd,entry,replacement,bytes(bits),fixture)
    yield ('reauthenticated-wrong-exact-Q52-policy',forged,pp,rr,
           'addressed publisher exact Q52 regret quantization')


def adverse_cases(observe,lock_observe,cases,fixture):
    case=cases[0];frames,pages,rows=generations(case);old,next_=frames[:2]
    pd,rd=deltas(old,next_,pages,rows);before=state(old,pages,rows)
    good=query(0,old,candidate=next_,page_delta=pd,row_delta=rd)
    expected_next,receipt=published(before,old,next_,pd,rd,fixture)
    refusals=[];success=[]
    def refuse(label,request,prior,reason):
        raw,err,after,code=observe(label,label,request,prior,2)
        need(code==2 and not raw and err.splitlines()==[reason.encode()] and after==prior,
             'publisher exact adverse process refusal with no official mutation '+label)
        refusals.append({'label':label,'exit':2,'reason':reason,'artifacts':inventory(after)})
    refuse('old-request-magic',b'OPLMPU00'+good[8:],before,'addressed publisher named request magic/version')
    refuse('wrong-prior-trust',query(0,old,candidate=next_,page_delta=pd,row_delta=rd,trust=bytes(32)),before,
           'addressed page exact externally authenticated generation')
    refuse('wrong-prior-identity',query(0,old,candidate=next_,page_delta=pd,row_delta=rd,identity=bytes(96)),before,
           'addressed page exact expected game/profile/seed, epoch and available prefix')
    refuse('stale-prior-after-publication',good,expected_next,'addressed page exact externally authenticated generation')
    refuse('missing-committed-row-byte',query(1,old),{**before,'rows.bin':before['rows.bin'][:-1]},
           'addressed page exact expected game/profile/seed, epoch and available prefix')
    changed=bytearray(before['pages.bin']);changed[old.root.offset]^=1
    refuse('corrupt-current-root',query(1,old),{**before,'pages.bin':bytes(changed)},
           'addressed page exact bytes at authenticated physical address')
    changed=bytearray(before['current.bin']);changed[-1]^=1
    refuse('corrupt-current-pointer',query(1,old),{**before,'current.bin':bytes(changed)},
           'addressed page exact externally authenticated generation')
    refuse('wrong-candidate-trust',query(0,old,candidate=next_,page_delta=pd,row_delta=rd,next_trust=bytes([0xff])*32),before,
           'addressed page exact externally authenticated generation')
    wrong_previous=replace(next_,prior_mark=bytes([0xff])*32)
    refuse('reauthenticated-wrong-predecessor',query(0,old,candidate=wrong_previous,page_delta=pd,row_delta=rd),before,
           'addressed publisher exact predecessor and candidate delta digests')
    dirty={**before,'pages.bin':before['pages.bin']+pd[:17],'rows.bin':before['rows.bin']+rd[:11],
           'current.next':next_.raw()[:97]}
    changed=bytearray(pd);changed[0]^=1
    refuse('bad-delta-must-not-recover-existing-tail',query(0,old,candidate=next_,page_delta=bytes(changed),row_delta=rd),dirty,
           'addressed publisher exact predecessor and candidate delta digests')
    forged=replace(next_,page_mark=model.digest(bytes(changed),model.PAGE_DELTA_DOMAIN))
    refuse('reauthenticated-invalid-new-page',query(0,old,candidate=forged,page_delta=bytes(changed),row_delta=rd),before,
           'addressed publisher exact new page kind and count')
    # Append an extra valid leaf after the real successor root; its bytes
    # have a valid new physical address but no parent in the next tree.
    kind,n=v1.read_words(pd,8,2)
    need(kind==0,'publisher actual first emitted leaf adverse fixture')
    extra=pd[:model.HEADER+n*model.LEAF];expanded=pd+extra
    forged=replace(next_,pages=next_.pages+len(extra),page_mark=model.digest(expanded,model.PAGE_DELTA_DOMAIN))
    refuse('reauthenticated-unreachable-new-page',query(0,old,candidate=forged,page_delta=expanded,row_delta=rd),before,
           'addressed publisher exact last new page successor root')
    expanded=rd+b'\0';forged=replace(next_,rows=next_.rows+1,row_mark=model.digest(expanded,model.ROW_DELTA_DOMAIN))
    refuse('reauthenticated-unreferenced-new-row-byte',query(0,old,candidate=forged,page_delta=pd,row_delta=expanded),before,
           'addressed publisher all appended new rows exactly referenced')
    for name,forged,new_pd,new_rd,reason in invalid_record_cases(old,next_,pd,rd,fixture):
        refuse(name,query(0,old,candidate=forged,page_delta=new_pd,row_delta=new_rd),before,reason)
    refuse('oversized-stale-pointer-preserves-tails',query(1,old),{**dirty,'current.next':bytes(model.FRAME_BYTES+1)},
           'addressed publisher bounded regular stale pointer candidate')
    label='recover-preexisting-uncommitted-suffix'
    after,rr=recovery(dirty,old)
    raw,err,actual,code=observe(label,label,query(1,old),dirty,0)
    need(code==0 and not err and raw==proof(1,old,rr) and actual==before==after,
         'publisher exact preexisting uncommitted suffix recovery')
    raw,err,after,code=observe(label+'-continue',label,good,actual,0)
    need(code==0 and not err and raw==proof(0,next_,receipt) and after==expected_next,
         'publisher exact continuation after preexisting suffix recovery')
    success.append({'label':label,'recovery_receipt':rr,'continuation_receipt':receipt,'final':inventory(after)})
    identity=model.frame(33,old.identity,old.root,before['rows.bin'],before['pages.bin'],old)
    after,ir=published(before,old,identity,b'',b'',fixture)
    label='zero-delta-identity-generation'
    q=query(0,old,candidate=identity)
    raw,err,actual,code=observe(label,label,q,before,0)
    need(code==0 and not err and raw==proof(0,identity,ir) and actual==after,
         'publisher exact no-new-byte identity generation')
    check_state(actual,identity,fixture,(old,before))
    success.append({'label':label,'receipt':ir,'final':inventory(actual)})
    # Root-only predecessor authentication deliberately does not scan this
    # untouched older child. The complete independent audit must refuse it.
    root=model.Store(fixture,before['pages.bin']).open(old.root,old.pages,old.rows)
    child=root.items[0];changed=bytearray(before['pages.bin']);changed[child.offset+child.size-1]^=1
    corrupt={**before,'pages.bin':bytes(changed)}
    try:model.audit(model.Store(fixture,corrupt['pages.bin']),old.root,corrupt['rows.bin'],old.epoch,old.pages,old.rows)
    except ValueError as error:need('exact bytes at authenticated physical address' in str(error),'publisher explicit refused full prior audit')
    else:raise ValueError('publisher full predecessor audit accepted corrupt child')
    after,ir=published(corrupt,old,identity,b'',b'',fixture)
    label='unread-old-child-scope'
    raw,err,actual,code=observe(label,label,q,corrupt,0)
    need(code==0 and not err and raw==proof(0,identity,ir) and actual==after,
         'publisher exact selective prior audit scope')
    success.append({'label':label,'receipt':ir,'final':inventory(actual),'full_prior_audit_refused':True})
    label='actual-exclusive-writer-contention'
    held=lock_observe(label,before,query(2,old),good)
    need(held==before,'publisher actual two-process exclusive lock leaves state immutable')
    raw,err,after,code=observe(label+'-continue',label,good,held,0)
    need(code==0 and not err and raw==proof(0,next_,receipt) and after==expected_next,
         'publisher persistent lock file allows exact next publication after holder exits')
    success.append({'label':label,'receipt':receipt,'final':inventory(after),
                    'actual_simultaneous_contender_exit':2,'actual_holder_exit':0})
    need(len(refusals)==16 and len(success)==4,'publisher independent exact adverse/scope inventory')
    return refusals,success


def matrix(observe,lock_observe,*,verify_native_origin=True):
    cases,pin,fixture=native.pinned()
    native_pin=authenticated_native_origin(cases) if verify_native_origin else None
    ordinary=ordinary_cases(observe,cases,fixture)
    refusals,success=adverse_cases(observe,lock_observe,cases,fixture)
    need(len(ordinary)==27 and len(refusals)==16 and len(success)==4,
         'publisher exact complete historical crash and adverse inventory')
    # 3 ordinary + 24*(crash/recover/continue) + 16 refusals + 2 tail
    # recovery calls + 2 identity/scope calls + 2 simultaneous lock processes
    # + 1 post-contention successful publication.
    return {'status':'verified-local-process-crash-exclusive-addressed-page-publication',
            'native_calls':98,'parent_page_model_report_sha256':pin,'parent_actual_native_report_sha256':native_pin,
            'historical_seed_transitions':3,'actual_process_crash_points':24,'actual_restart_recoveries':24,
            'actual_continued_publications_after_crash':24,'ordinary_and_crash':ordinary,'refusals':refusals,
            'additional_successes':success,'os_exclusive_writer_process_control_verified':True,
            'process_crash_old_or_new_pointer_recovery_verified':True,'power_loss_recovery_verified':False,
            'full_predecessor_authentication_at_reopen':False,'native_training_admission_verified':False,
            'untrusted_publisher_or_rollback_resistance_verified':False}
