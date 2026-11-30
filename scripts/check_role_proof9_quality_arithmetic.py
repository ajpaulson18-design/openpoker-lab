"""Cross-check the integer visible-information evaluator against the Fraction oracle."""
import json

from tests.role_proof9_quality_reference import Reference, SEEDS, integer_quality
from tests.virtual_role_walk_reference import need


def run():
    reference=Reference(SEEDS[0])
    results=[]
    for epoch,average in ((0,False),(5,True)):
        if epoch:
            for i in range(epoch):
                reference.step(i)
        grid=reference.grid(average)
        integer,receipt=integer_quality(reference.fixture,grid)
        rational=reference.fixture.quality(grid)
        need(integer==rational,'proof9 independent integer and Fraction evaluators exact agreement')
        results.append({'epoch':epoch,'average':average,'metrics':{k:str(v) for k,v in integer.items()},'receipt':receipt})
    return {'status':'two-exact-quality-arithmetic-comparisons-passed','results':results,'native_calls':0}


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
