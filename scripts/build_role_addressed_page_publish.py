"""Build the named exclusive addressed page publication and crash-control probe."""
import argparse
import json
from pathlib import Path

from scripts import build_native_exact_four_street as engine
from scripts.run_opponent_action_study import git,need

TARGET='role-addressed-page-publish'
SOURCES=('tests/native/virtual_role_addressed_page_publish_probe.cpp','native/virtual_role_authenticated_pages.hpp',
         'native/virtual_role_authenticated_page_cow.hpp',
         'native/virtual_role_addressed_page_log.hpp',
         'native/virtual_role_addressed_page_publish.hpp',
         'native/dyadic_policy.hpp','native/dyadic_policy_division.hpp','native/exact_binary64.hpp',
         'native/virtual_role_cold_rows.hpp','native/virtual_role_cold_compact_frame.hpp',
         'native/role_ticket_stream.hpp','scripts/build_role_addressed_page_publish.py')
DEPENDENCIES=('scripts/build_native_exact_four_street.py',
              'third_party/boost-multiprecision-1.92.0/manifest.json',
              'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
              'third_party/boost-multiprecision-1.92.0/headers.zip')

def register():
    entry=('native-'+TARGET,SOURCES)
    need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==entry,'addressed page publisher named native target identity')
    engine.TARGETS[TARGET]=entry

def build(output,sanitize=False):
    register()
    root=engine.ROOT;output=Path(output).resolve()
    names=(*SOURCES,*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'addressed page publisher fresh committed build')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
          for line in git('ls-tree','-r',head).decode().splitlines()}
    code={name:engine._bounded_read(root/name,2<<20) for name in names}
    output.mkdir()
    for name,raw in code.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (output/'source-identity.json').write_bytes((json.dumps({'head':head,
        'raw_sha256':{n:engine._hash(b) for n,b in code.items()},'committed_blobs':{n:tree[n] for n in code}},indent=2)+'\n').encode())
    result=engine.build(output,target=TARGET,sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in code.items()),
         'addressed page publisher exact native source stability')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--sanitize',action='store_true')
    a=p.parse_args();print(json.dumps(build(a.output_dir,a.sanitize),indent=2))
