"""Menu-weighted role census and reduce-only future checkpoint projections."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT, closure, git, need


def bounds():
    from scripts.matrix_free_certificate_budget import Budget
    from tests.virtual_betting_template_reference import build_reference_template
    from tests.virtual_frozen_update_reference import _template_case
    # Re-use the fixed independent betting-rule allowance. Only the numeric
    # template and its bounded literal occurrences are built, without cards.
    source_budget=Budget({'work':43000000,'entries':131072,'created_bits':1000000000,'integer_bits':4096})
    tree=build_reference_template(_template_case(),rule_budget=source_budget)
    need(len(tree.nodes)==388 and sum(len(n.edges) for n in tree.nodes)==410,'role census source geometry')
    memo={}

    def score(source,target):
        key=(source,target)
        if key in memo:return memo[key]
        node=tree.nodes[source]
        children=tuple(score(e.child,target) for e in node.edges)
        if node.phase in ('fold','showdown'):result=(0,0,0)
        elif node.phase=='reveal':
            need(len(children)==1,'role census reveal shape')
            result=children[0]
        else:
            need(node.phase=='decision' and 2<=len(children)<=4,'role census decision shape')
            own=node.state.player==target
            combine=sum if own else max
            rows,slots,tickets=map(combine,zip(*children))
            result=(rows+1,slots+len(children),tickets+int(not own))
        memo[key]=result
        return result

    maxima=tuple(score(tree.root,target) for target in (0,1))
    # Different formulation on the literal occurrence tree. Select the
    # optimizing opponent edge for each objective separately, then count
    # the selected occurrences in a forward pass as concrete witnesses.
    sources=[tree.root]
    children=[]
    for source in sources:
        edges=tree.nodes[source].edges
        begin=len(sources)
        sources.extend(edge.child for edge in edges)
        children.append(tuple(range(begin,len(sources))))
        need(len(sources)<=1105,'role census literal allocation bound')
    need(len(sources)==1105,'role census complete literal tree')
    witnesses=[]
    for target in (0,1):
        for objective in range(3):
            values=[0]*len(sources)
            choices={}
            for path in reversed(range(len(sources))):
                node=tree.nodes[sources[path]]
                edges=children[path]
                if node.phase!='decision':
                    values[path]=sum(values[c] for c in edges)
                elif node.state.player==target:
                    values[path]=(1,len(edges),0)[objective]+sum(values[c] for c in edges)
                else:
                    best=max(edges,key=values.__getitem__)
                    choices[path]=best
                    values[path]=(1,len(edges),1)[objective]+values[best]
            agenda=[0];census=[0,0,0];opponent_choices=[]
            for path in agenda:
                node=tree.nodes[sources[path]]
                edges=children[path]
                if node.phase!='decision':
                    agenda.extend(edges)
                    continue
                opposite=node.state.player!=target
                census[0]+=1;census[1]+=len(edges);census[2]+=int(opposite)
                if opposite:
                    opponent_choices.append((path,choices[path]))
                    agenda.append(choices[path])
                else:
                    agenda.extend(edges)
            need(census[objective]==values[0]==maxima[target][objective],'role census literal maximizing witness')
            witnesses.append({'target':target,'objective':('rows','slots','tickets')[objective],
                              'census':census,'opponent_path_choices':opponent_choices})
    root=tree.nodes[tree.root]
    need(root.phase=='decision' and len(root.edges)==4,'role census shared root menu')
    combined=tuple(sum(x) for x in zip(*maxima))
    union=(combined[0]-1,combined[1]-len(root.edges),combined[2])
    need(maxima==((86,238,57),(118,312,72)) and union==(203,546,129),'role census fixed-template bounds')
    return {'source_nodes':len(tree.nodes),'literal_paths':len(sources),'target_component_maxima':maxima,
            'combined_before_union':combined,'union_rows_slots_and_ticket_bound':union,'witnesses':witnesses}


def project(census):
    from tests.virtual_role_walk_reference import INPUT, OUTPUT, SAMPLE, SUMMARY, plan
    rows,slots,tickets=census['union_rows_slots_and_ticket_bound']
    baseline=plan(0,((0,0),(0,0)),'first')['complete']
    old_io=16*(OUTPUT+INPUT+SUMMARY)
    ref_source_work=baseline['work']-SAMPLE['work']-old_io
    ref_source_bits=baseline['created_bits']-SAMPLE['created_bits']-old_io
    # Candidate bit reservation for the unchanged literal arithmetic. The
    # path ceiling 15 bounds any reach numerator/denominator by 781 bits.
    # Conditional values, signed deltas and partial weighted centers have
    # magnitude <=16, with at most eight Q52 factors and a half-unit
    # denominator. 425 bounds both their normalized numerator and denominator.
    reach, value, policy = 781, 425, 53
    def product_bits(left,right):
        return 4*(left+right)

    def same_width_sum(bits):
        return 12*bits+2

    visited_slots=census['combined_before_union'][1]
    reach_product=product_bits(reach,policy)
    value_product=product_bits(value,policy)
    value_sum=same_width_sum(value)
    reach_division=8*reach
    one_value_product=product_bits(value,1)
    per_world_bits={
        'target_initial_and_terminal_inputs':8+127*2*value,
        'frozen_probabilities':visited_slots*2*policy,
        'actual_reach_updates':327*reach_product,
        'own_mixture_and_native_view':327*(value_product+value_sum+3*423),
        'own_regret_prefix_cancel':76*reach_division,
        'own_regret_centering':327*(value_sum+one_value_product+value_product+value_sum),
        'opponent_ticket_and_cdf':129*2*policy+visited_slots*(same_width_sum(policy)+8*policy),
        'opponent_average_prefix_cancel':visited_slots*(reach_division+product_bits(policy,1)),
        'opponent_proposal_bookkeeping':129*(reach_product+8*policy+one_value_product),
        'raw_to_retained_state_reservations':rows*4*sum((704,704,1408,1408,1408,1408,704,704)),
    }
    out=[]
    for epochs in (2,3,4,5,6):
        regret_bits=365+(16*epochs).bit_length()
        average_bits=52+epochs.bit_length()
        slot_bytes=8*((regret_bits+1+63)//64+(average_bits+63)//64+1)
        # At an assumed future one-shot envelope. Restoring a checkpoint and
        # starting from its retained rows would require its own input model.
        # The source receipt adds two chance and two action block words per
        # epoch. Its fixed magic and two aggregate words stay in the header.
        output=816+epochs*(32+432+48*rows+72*slots+64*tickets+32+40*rows+slot_bytes*slots)
        blocks=epochs*rows
        catalog=1024+16*blocks+4*blocks*(512+256*20+32*(blocks+1).bit_length()+8*21)
        source=1024+(1+epochs*(16+(tickets+14)//8))*2048+epochs*tickets*16
        io=16*(output+72+SUMMARY)
        sample_pairs=(epochs+1)//2
        ref_work=ref_source_work+sample_pairs*SAMPLE['work']+io
        ref_bits=ref_source_bits+sample_pairs*SAMPLE['created_bits']+io
        refined_bits=ref_source_bits+epochs*sum(per_world_bits.values())+io
        out.append({'epochs':epochs,'rows_upper':blocks,'slots_upper':epochs*slots,'wire_bytes_upper':output,
                    'catalog_work_projection':catalog,'seed_source_work_upper':source,
                    'generic_store_geometry_fits':blocks<=1060 and epochs*slots<=2564,
                    'old_output_reservation_fits':output<=OUTPUT,'old_catalog_ceiling_fits':catalog<=42000000,
                    'regret_bits':regret_bits,'average_bits':average_bits,'reference_projected_work':ref_work,
                    'reference_projected_created_bits':ref_bits,'reference_old_work_fits':ref_work<=500000000,
                    'reference_old_bits_fit':ref_bits<=16000000000,
                    'reference_candidate_created_bits':refined_bits,
                    'reference_candidate_bits_fit':refined_bits<=16000000000,'complete_native_admission':False})
    four=out[2]
    need((four['rows_upper'],four['slots_upper'],four['wire_bytes_upper'])==(812,2184,404304) and
         four['generic_store_geometry_fits'] and not out[3]['generic_store_geometry_fits'] and
         four['reference_old_work_fits'] and not four['reference_old_bits_fit'] and four['reference_candidate_bits_fit'],
         'role census checked T4 frontier')
    return {'per_world_reference_bits':per_world_bits,'per_world_bits_total':sum(per_world_bits.values()),
            'rows':out}


def report():
    census=bounds()
    return {'status':'fixed-template-menu-weighted-role-census','census':census,'frontier':project(census),
            'native_calls':0,'chance_rank_calls':0,'rng_calls':0,'quality_gate':None,
            'scope':'Componentwise upper bounds and witnesses for the frozen public template. No longer native lifetime or raised resource limit.'}


def study(output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'role census fresh external study')
    names=closure(('scripts/forecast_role_menu_bounds.py','tests/virtual_frozen_run_control.py'))
    for name in ('native/virtual_opponent_role_walk.hpp','native/virtual_sparse_strategy_epoch.hpp',
                 'native/virtual_role_seeded_tickets.hpp','tests/native/virtual_role_final_checkpoint_probe.cpp'):
        names[name]=(ROOT/name).read_bytes()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'role census frozen source closure')
    head=git('rev-parse','HEAD').decode().strip()
    blobs={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()
    def write(name,data):
        (output/name).write_bytes((json.dumps(data,indent=2)+'\n').encode())
    executable=Path(sys.executable).resolve()
    digest=lambda data:sha256(data).hexdigest()
    python_sha=digest(executable.read_bytes())
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    write('source-identity.json',{'head':head,'python_version':sys.version,'python_executable':str(executable),
          'python_executable_sha256':python_sha,'raw_sha256':{n:digest(b) for n,b in names.items()},
          'committed_blobs':{n:blobs[n] for n in names}})
    from tests.virtual_frozen_run_control import run_bounded_child
    bootstrap="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
    processes=[]
    for mode,flags in (('normal',[]),('optimized',['-O'])):
        command=[sys.executable,'-I','-S','-B',*flags,'-c',bootstrap,str(ROOT),'scripts.forecast_role_menu_bounds']
        write(mode+'-invocation.json',{'argv':command,'cwd':str(ROOT),'source_head':head,'python_executable_sha256':python_sha,
              'inherited_environment_captured':False})
        receipt=run_bounded_child(command,b'',output/mode,stdout_limit=131072,timeout=90)
        processes.append(receipt)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,0,[]) and (output/mode/'stderr.bin').read_bytes()==b'','role census actual successful no-retry child')
    raw=(output/'normal/stdout.bin').read_bytes()
    need(raw==(output/'optimized/stdout.bin').read_bytes() and git('rev-parse','HEAD').decode().strip()==head and
         digest(executable.read_bytes())==python_sha and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'role census paired outputs and frozen complete sources')
    summary={'status':'role-menu-bound-study-complete','source_head':head,'source_files':len(names),
             'stdout_sha256':digest(raw),'processes':processes,'native_calls':0,'quality_gate':None}
    write('result.json',summary)
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study',type=Path)
    args=parser.parse_args()
    print(json.dumps(study(args.study) if args.study else report(),indent=2))
