"""Independent direct-stage verification against the full historical leased wire."""
from scripts.run_role_checkpoint_resume_matrix import sha
from tests.role_proof9_leased_catalog_reference import forecast,request as prior_request,verify as prior_verify
from tests.virtual_role_walk_reference import need


def request(seed,count=5,profile=2,start=0):
    return b'OPLR9I04'+prior_request(seed,count,profile,start)[8:]


def verify(raw,seed,leased_wire,scheduled_wire,old_wire,reference,policy):
    need(type(raw) is bytes and raw[:8]==b'OPLR9E04' and raw[-24:-16]==b'OPLR9F04',
         'direct stage exact distinct wire identity')
    normalized=b'OPLR9E03'+raw[8:-24]+b'OPLR9F03'+raw[-16:]
    need(normalized==leased_wire,'direct stage exact unchanged historical numerical and owner body')
    result,canonical=prior_verify(normalized,seed,scheduled_wire,old_wire,reference,policy)
    return {**result,'direct_normalized_sha256':sha(normalized)},canonical
