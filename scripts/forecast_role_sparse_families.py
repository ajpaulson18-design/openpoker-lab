"""Independent exact layout census for the retained uninterrupted trajectories."""
from functools import lru_cache
import json

from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as packet
from scripts import replay_role_checkpoint_continuous as original
from scripts.matrix_free_certificate_budget import Budget
from tests.opponent_role_epoch_reference import uniform
from tests.role_checkpoint_continuous_reference import OUTPUT, Reader, cells, stage, take_world
from tests.virtual_betting_template_reference import build_reference_template
from tests.virtual_frozen_update_reference import _template_case
from tests.virtual_role_walk_reference import need


def geometry():
    budget = Budget({'work':43000000,'entries':131072,'created_bits':1000000000,'integer_bits':4096})
    template = build_reference_template(_template_case(),rule_budget=budget)
    nodes = template.nodes
    need(len(nodes)==388 and sum(len(n.edges) for n in nodes)==410,'fixed sparse-family source geometry')

    @lru_cache(None)
    def bound(node,target,regret,average):
        current = nodes[node]
        if current.phase in ('fold','showdown'):
            return 0
        children = [bound(e.child,target,regret,average) for e in current.edges]
        if current.phase=='reveal':
            need(len(children)==1,'role family unary public reveal')
            return children[0]
        need(current.phase=='decision' and 2<=len(children)<=4,'role family legal menu')
        if current.state.player==target:
            return regret*len(children)+sum(children)
        return average*len(children)+max(children)

    # The literal occurrence tree is a separate calculation. Select a local
    # maximizing branch from its leaves upward, then count that witness forward.
    occurrences = [template.root]
    children = []
    for source in occurrences:
        start = len(occurrences)
        occurrences.extend(e.child for e in nodes[source].edges)
        children.append(tuple(range(start,len(occurrences))))
        need(len(occurrences)<=1105,'role family literal allocation bound')
    need(len(occurrences)==1105,'role family complete literal occurrence tree')

    def witness(target,regret,average):
        values = [0]*len(occurrences)
        selected = {}
        for ordinal in reversed(range(len(occurrences))):
            node = nodes[occurrences[ordinal]]
            edges = children[ordinal]
            if node.phase!='decision':
                values[ordinal] = sum(values[child] for child in edges)
            elif node.state.player==target:
                values[ordinal] = regret*len(edges)+sum(values[child] for child in edges)
            else:
                chosen = max(edges,key=values.__getitem__)
                values[ordinal] = average*len(edges)+values[chosen]
                selected[ordinal] = chosen
        forward = [0]
        regret_slots = average_slots = 0
        for ordinal in forward:
            node = nodes[occurrences[ordinal]]
            edges = children[ordinal]
            if node.phase!='decision':
                forward.extend(edges)
            elif node.state.player==target:
                regret_slots += len(edges)
                forward.extend(edges)
            else:
                average_slots += len(edges)
                forward.append(selected[ordinal])
        score = regret*regret_slots+average*average_slots
        need(score==values[0]==bound(template.root,target,regret,average),'role family independent literal witness')
        return {'maximum':score,'regret_slots':regret_slots,'average_slots':average_slots}

    result = {}
    for name,r,a in (('regret_slots',1,0),('average_slots',0,1),
                     ('all_numeric_family_slots',1,1),('numeric_payload_bytes',48,8)):
        pair = [witness(target,r,a) for target in (0,1)]
        result[name] = {'targets':pair,'combined_upper':sum(x['maximum'] for x in pair)}
    need(tuple(x['combined_upper'] for x in result.values())==(198,352,550,12320),
         'role family proven fixed-template menu geometry')
    return result


def report():
    manifest, loaded, pins = archive.load(
        original.PACKET,packet,pin=original.PIN,version='role-checkpoint-continuous',
        labels=('observations','builds','objects'),packager='package_role_checkpoint_continuous1.py.txt')
    saved = loaded['observations']
    summary = saved['normal/result.json']
    need(summary==saved['optimized/result.json'] and archive.digest(summary)==original.REPORT,
         'role family authenticated uninterrupted result')
    data = packet.decode(summary)
    observations = []
    for case in data['cases']:
        label = case['case']
        path = label+'/continuous/stdout.bin'
        raw = saved['normal/'+path]
        need(raw==saved['optimized/'+path] and archive.digest(raw)==case['output_sha256'],
             'role family paired authentic uninterrupted trace')
        reader = Reader(raw,OUTPUT)
        reader.take(200)
        seen, owned = {}, {}
        visits = 0
        for epoch in range(1,5):
            nr,*_ = stage(take_world(reader,epoch),seen,owned)
            visits += nr
        final = cells(reader,4)
        need(final==owned and len(final)==case['final_rows'],'role family exact independently reconstructed final rows')
        census = {'case':label,'epoch_row_visits':visits,'cross_epoch_revisits':visits-len(seen),
                  'regret_only_rows':0,'average_only_rows':0,'both_families_rows':0,
                  'action_slots':0,'regret_slots':0,'average_slots':0,'implicit_uniform_slots':0}
        for desc,regrets,averages,units in final.values():
            regret,average = any(regrets),any(averages)
            k = desc[4]
            need(regret or average,'role family sparse image has at least one nonzero family')
            key = 'both_families_rows' if regret and average else 'regret_only_rows' if regret else 'average_only_rows'
            census[key] += 1
            census['action_slots'] += k
            census['regret_slots'] += k*regret
            census['average_slots'] += k*average
            census['implicit_uniform_slots'] += k*(units==uniform(k))
        need(census['action_slots']==case['final_slots'],'role family exact final menu census')
        census['dense_compact_regret_average_bytes'] = 56*census['action_slots']
        census['zero_family_omitted_regret_average_bytes'] = 48*census['regret_slots']+8*census['average_slots']
        observations.append(census)
    need(len(observations)==10,'role family full original case inventory')
    totals = {k:sum(x[k] for x in observations) for k in observations[0] if k!='case'}
    return {'status':'role-sparse-family-layout-forecast','parent_manifest_sha256':original.PIN[1],
            'parent_archive_sha256':pins,'parent_stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'geometry':geometry(),'cases':observations,'totals':totals,'native_calls':0,
            'scope':'Fixed full52 template and ten four-epoch trajectories. Numeric payload only. Metadata, caching, residency, runtime, and training admission require separate evidence.'}


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
