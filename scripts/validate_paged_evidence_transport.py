"""Fail closed if Git checkout transport changes exact paged evidence bytes."""
import hashlib
import importlib
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PACKETS=(
    'scripts.replay_role_full52_authenticated_page_index_study',
    'scripts.replay_role_full52_authenticated_page_reader_native',
    'scripts.replay_role_full52_authenticated_page_cow_native',
    'scripts.replay_role_full52_addressed_page_log_study',
    'scripts.replay_role_full52_addressed_page_log_native',
    'scripts.replay_role_full52_addressed_page_publication_native',
    'scripts.replay_role_full52_root_trusted_admission_study',
    'scripts.replay_role_full52_root_trusted_snapshot_native',
)


def git(*args):
    return subprocess.run(['git',*args],cwd=ROOT,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout


def verify():
    for module in PACKETS:
        replay=importlib.import_module(module)
        path=replay.PACKET/'manifest.json'
        if not path.is_file() or path.is_symlink():
            raise ValueError('exact paged packet manifest missing or symlink: '+str(path))
        raw=path.read_bytes();pin=(len(raw),hashlib.sha256(raw).hexdigest())
        name=path.relative_to(ROOT).as_posix()
        if pin!=replay.PIN:
            raise ValueError('literal paged manifest pin changed: '+name)
        blob=git('show','HEAD:'+name)
        attribute=git('check-attr','text','--',name).decode().strip()
        if blob!=raw or attribute!=name+': text: unset':
            raise ValueError('paged manifest must be exact non-text committed blob: '+name)
        for setting in ('true','false','input'):
            candidate=git('-c','core.autocrlf='+setting,'cat-file','--filters','--path='+name,'HEAD:'+name)
            if candidate!=raw:
                raise ValueError('paged manifest Git checkout transport alters bytes: '+name+' '+setting)
        print(name,pin[0],pin[1])
    print('exact paged manifest Git transport verified for',len(PACKETS),'packets')


if __name__=='__main__':verify()
