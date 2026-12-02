"""Build the isolated literal full52 rank-census probe with the strict source closure."""
import argparse
import json
from pathlib import Path

from scripts import build_native_exact_four_street as engine
from scripts.run_opponent_action_study import git,need

TARGET = "full52-literal-rank-census"
SOURCES = (
    "tests/native/role_full52_literal_rank_census_probe.cpp",
    "native/exact_selected_kernel.hpp",
    "native/exact_binary64.hpp",
    "scripts/build_role_full52_literal_rank_census.py",
)
HELPER = "native-role-full52-literal-rank-census"
DEPENDENCIES=("scripts/build_native_exact_four_street.py",
              "third_party/boost-multiprecision-1.92.0/manifest.json",
              "third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt",
              "third_party/boost-multiprecision-1.92.0/headers.zip")

def register():
    entry = (HELPER, SOURCES)
    current = engine.TARGETS.get(TARGET)
    if current is not None and current != entry:
        raise ValueError("full52 literal-rank target identity changed")
    engine.TARGETS[TARGET] = entry

def build(output_directory: Path, *, sanitize: bool = False):
    register()
    root=engine.ROOT
    output=Path(output_directory).resolve()
    names=(*SOURCES,*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents
         and not git('status','--porcelain','--untracked-files=all','--',*names),
         'literal rank fresh committed build')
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
         'literal rank complete native source stability')
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sanitize", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir, sanitize=args.sanitize), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
