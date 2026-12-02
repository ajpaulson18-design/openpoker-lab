"""Independently measure persistent and active rows on the retained 32-epoch proof9 study."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
from scripts import replay_role_proof9_quality as historical
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.forecast_role_sparse_families import geometry
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.role_proof9_quality_reference import Reference,SEEDS,CHECKPOINTS

CAP=32
ROW_BOUND=203
SLOT_BOUND=546
PER_QUANTIZER=12000
ROW_EXPORT_COST=256+4*(23+13+8)


class ObservedReference(Reference):
    def transcript(self,world,target,epoch,frozen):
        result=super().transcript(world,target,epoch,frozen)
        self.observed_samples.append(result)
        return result

    def measured_step(self,epoch):
        old_numeric=self.numeric.copy()
        old_policy=self.policy.copy()
        self.observed_samples=[]
        step=super().step(epoch)
        samples=self.observed_samples
        need(len(samples)==2,'residency both observed roles')
        observed={}
        for sample in samples:
            for key,value in sample['observed'].items():
                need(key not in observed or observed[key]==value,'residency shared frozen row')
                observed[key]=value
        need(len(observed)==step['rows'] and sum(x[0][4] for x in observed.values())==step['slots'],
             'residency raw row census')
        no_op=set()
        regret_changed=0
        regret_slots=0
        average_changed=0
        average_slots=0
        for key,(meta,units) in observed.items():
            actor=meta[0]
            k=meta[4]
            rc=any(samples[actor]['regrets'].get(key,()))
            ac=any(samples[1-actor]['averages'].get(key,()))
            regret_changed+=rc
            regret_slots+=k*rc
            average_changed+=ac
            average_slots+=k*ac
            if not rc and not ac:
                no_op.add(key)
                need(self.numeric.get(key)==old_numeric.get(key) and
                     self.policy.get(key,uniform(k))==old_policy.get(key,uniform(k)),
                     'residency zero raw delta leaves row and cached policy unchanged')
        need(regret_slots<=198 and average_slots<=352,'residency exact family update geometry')
        old=set(old_numeric)
        new=set(self.numeric)
        need(old<=new and new-old<=observed.keys(),'residency retained state monotonic on frozen study')
        def cells(data,policy,keys):
            r=a=u=slots=0
            for key in keys:
                rr,aa=data[key];k=len(rr)
                need(len(aa)==k and 2<=k<=4,'residency legal stored row')
                r+=k*any(rr);a+=k*any(aa);slots+=k
                u+=k*(policy.get(key,uniform(k))!=uniform(k))
            return [r,a,u,slots]
        cold=old-observed.keys()
        pending=new&observed.keys()
        no_op_retained=old&no_op
        curr=cells(old_numeric,old_policy,old)
        committed=cells(self.numeric,self.policy,new)
        staged=cells(self.numeric,self.policy,pending)
        noop_cells=cells(old_numeric,old_policy,no_op_retained)
        return step,observed,{'epoch':epoch+1,'observed_rows':len(observed),'observed_slots':step['slots'],
            'prior_retained_rows':len(old),'retained_rows':len(new),'new_retained_rows':len(new-old),
            'cold_retained_rows':len(cold),'cold_retained_cells':cells(old_numeric,old_policy,cold),
            'retained_stage_rows':len(pending),'prior_cells':curr,'retained_cells':committed,
            'retained_stage_cells':staged,
            'current_plus_pending_cells':[x+y for x,y in zip(curr,staged)],
            'nonzero_regret_rows':regret_changed,'nonzero_regret_slots':regret_slots,
            'nonzero_average_rows':average_changed,'nonzero_average_slots':average_slots,
            'zero_delta_rows':len(no_op),'zero_delta_prior_retained_rows':len(no_op_retained),
            'zero_delta_prior_retained_cells':noop_cells,
            'zero_delta_numeric_copy_payload_bytes':48*noop_cells[0]+8*noop_cells[1]+8*noop_cells[2]}


def regret_geometry(fixture):
    nodes=fixture.nodes
    # Bound regret-producing decisions independently of nonzero numerical deltas.
    @lru_cache(None)
    def maximum(i,target):
        n=nodes[i]
        children=[maximum(e.child,target) for e in n.edges]
        if n.phase in ('fold','showdown'):
            need(not children,'residency terminal')
            return 0
        if n.phase=='reveal':
            need(len(children)==1,'residency unary reveal')
            return children[0]
        need(n.phase=='decision' and 2<=len(children)<=4,'residency target geometry')
        return 1+sum(children) if n.state.player==target else max(children)
    # Independent explicit occurrence expansion and maximizing witness.
    tape=[fixture.template.root]; edges=[]
    for source in tape:
        start=len(tape)
        tape.extend(e.child for e in nodes[source].edges)
        edges.append(tuple(range(start,len(tape))))
        need(len(tape)<=1105,'residency literal geometry bound')
    need(len(tape)==1105,'residency full literal tree')
    bounds=[]
    for target in (0,1):
        values=[0]*len(tape); selected={}
        for j in reversed(range(len(tape))):
            n=nodes[tape[j]]
            if n.phase!='decision':
                values[j]=sum(values[k] for k in edges[j])
            elif n.state.player==target:
                values[j]=1+sum(values[k] for k in edges[j])
            else:
                selected[j]=max(edges[j],key=values.__getitem__)
                values[j]=values[selected[j]]
        witness=[0]; row_count=0
        for j in witness:
            n=nodes[tape[j]]
            if n.phase!='decision': witness.extend(edges[j])
            elif n.state.player==target:
                row_count+=1;witness.extend(edges[j])
            else:witness.append(selected[j])
        need(row_count==values[0]==maximum(fixture.template.root,target),'residency independent exact regret-row maximum')
        bounds.append(row_count)
    need(2*sum(bounds)<=198,'residency regret row bound from action slots')
    return bounds


def saved_policy(ref,epoch):
    rows=[]
    for public,(key,source,k) in sorted(ref.transport.items()):
        if key not in ref.numeric:continue
        r,a=ref.numeric[key];u=ref.policy.get(key,uniform(k))
        need(u==allocate(r) and len(a)==len(r)==k,'residency independent checkpoint policy')
        rows.append([list(public),source,list(r),list(a),list(u),list(allocate(a))])
    need(len(rows)==len(ref.numeric),'residency all checkpoint rows')
    return (json.dumps({'epoch':epoch,'schema':'proof9-role-sparse-policy-v1','implicit_default':'uniform-Q52',
                       'rows':rows},separators=(',',':'))+'\n').encode()


def report():
    _,loaded,pins=archive.load(historical.PACKET,helper,pin=historical.PIN,version='role-proof9-quality',
        labels=('observations','builds','objects'),packager='package_role_proof9_quality2.py.txt')
    files=loaded['observations']
    # Compare the currently used mathematical closure with captured source
    # before deriving any metric from the archived/reference trajectories.
    identity=helper.decode(files['attempt2/0/normal/source-identity.json'])
    old_closure=closure(('scripts/run_role_proof9_quality.py',))
    obj=helper.GitObjects()
    need(set(old_closure)==set(identity['raw_sha256']) and identity['head']==historical.ORIGIN,
         'residency exact retained mathematical closure')
    for n,b in old_closure.items():
        raw=files['attempt2/0/normal/source/'+n]
        blob=obj.tree(historical.ORIGIN).get(n)
        need(sha256(raw).hexdigest()==identity['raw_sha256'][n] and blob==identity['committed_blobs'][n] and
             raw.replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n') and
             helper.source_bytes_match(raw,obj.body(historical.ORIGIN,n),n,blob),'residency retained source identity')
    names=closure(('scripts/forecast_role_proof9_row_residency.py',))
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'residency committed observation source')
    fixed_geometry=geometry()
    bounds=None
    all_results=[]
    for i,seed in enumerate(SEEDS):
        base=f'attempt2/{i}/normal'
        raw=files[base+'/result.json']
        need(sha256(raw).hexdigest()==historical.REPORTS[i] and raw==files[base.replace('/normal','/optimized')+'/result.json'],
             'residency paired pinned historical report')
        original=helper.decode(raw)
        ref=ObservedReference(seed)
        geom=regret_geometry(ref.fixture)
        need(bounds is None or bounds==geom,'residency seed-independent structural bound')
        bounds=geom
        data=[]
        seen=set()
        for e in range(CAP+1):
            if e:
                step,observed,row=ref.measured_step(e-1)
                need(step==original['steps'][e-1] and row['nonzero_regret_rows']<=sum(bounds),
                     'residency every captured historical step matches')
                keys=set(observed)
                row.update(first_observation_rows=len(keys-seen),repeated_observation_rows=len(keys&seen))
                seen|=keys
                row['distinct_ever_observed_rows']=len(seen)
                data.append(row)
            if e in CHECKPOINTS:
                body=saved_policy(ref,e)
                need(body==files[base+f'/policy-{e}.json'] and
                     body==files[base.replace('/normal','/optimized')+f'/policy-{e}.json'],
                     'residency complete exact historical checkpoint at '+str(e))
        total=lambda k:sum(row[k] for row in data)
        peak=lambda k:max(row[k] for row in data)
        all_results.append({'seed_index':i,'epochs':data,
            'total_row_visits':total('observed_rows'),'total_slot_visits':total('observed_slots'),
            'distinct_ever_observed_rows':len(seen),'final_retained_rows':data[-1]['retained_rows'],
            'final_retained_cells':data[-1]['retained_cells'],
            'total_first_observations':total('first_observation_rows'),
            'total_repeated_observations':total('repeated_observation_rows'),
            'total_zero_delta_rows':total('zero_delta_rows'),
            'total_zero_delta_prior_retained_rows':total('zero_delta_prior_retained_rows'),
            'total_zero_delta_numeric_copy_payload_bytes':total('zero_delta_numeric_copy_payload_bytes'),
            'total_quantized_rows':total('nonzero_regret_rows'),
            'peak_cold_retained_rows':peak('cold_retained_rows'),
            'peak_current_plus_pending_cells':[max(row['current_plus_pending_cells'][k] for row in data) for k in range(4)],
            'total_every_epoch_export_rows':total('retained_rows'),
            'total_checkpoint_export_rows':sum(row['retained_rows'] for row in data if row['epoch'] in CHECKPOINTS),
            'quality_gate':original['quality_gate']})
    horizons=CAP*(CAP+1)//2
    scheduled=sum(CHECKPOINTS)
    proposal={'status':'independent-proof9-row-residency-census-complete','source_head':head,
        'source_files':len(names),'historical_source':historical.ORIGIN,'seed_count':len(SEEDS),
        'epoch_count':CAP,'geometry':{'maximum_regret_action_slots':fixed_geometry['regret_slots']['combined_upper'],
            'maximum_quantized_rows_by_target':bounds,'maximum_quantized_rows_per_epoch':sum(bounds),
            'maximum_observed_rows_per_epoch':ROW_BOUND,'maximum_observed_slots_per_epoch':SLOT_BOUND},
        'unchanged_caps':{'store_work':75000000,'lifetime_row_visits':1060,'numeric_cells_per_family_per_image':2564},
        'forecast_comparison':{'old_unadmitted_T32_row_visits':CAP*ROW_BOUND,
            'old_unadmitted_T32_semantic_slot_visits':CAP*SLOT_BOUND,
            'old_unadmitted_T32_quantizer_work':CAP*ROW_BOUND*PER_QUANTIZER,
            'structurally_tighter_T32_quantizer_work':CAP*sum(bounds)*PER_QUANTIZER,
            'old_every_epoch_export_work':128*CAP+horizons*ROW_BOUND*ROW_EXPORT_COST,
            'scheduled_T5_T32_export_work':256+scheduled*ROW_BOUND*ROW_EXPORT_COST,
            'export_contract_implemented':False,'native_T32_admitted':False},
        'cell_order':['regret','average','nonuniform_policy','semantic_slots'],
        'results':all_results,'native_calls':0,'quality_gate':False}
    need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         archive.load(historical.PACKET,helper,pin=historical.PIN,version='role-proof9-quality',
             labels=('observations','builds','objects'),packager='package_role_proof9_quality2.py.txt')[2]==pins,
         'residency final source and packet drift')
    return proposal


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
