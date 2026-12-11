"""Independent full52 all-holding T32 composed resource forecast.

The closed sampled profile uses every distinct two-card holding at unit
weight per seat. The wider identity check is charged in the parent; no
previous cap, per-epoch bound or lifetime quota changes.
"""
from copy import deepcopy
from tests.role_full52_native_wire_reference import forecast as shared_forecast
from tests.role_proof11_expanded_wire_reference import forecast as fixed_forecast,header_for as fixed_header
from tests.role_proof9_budget32_reference import ROWS,SLOTS,ENCOUNTERS,QUANTIZED
from tests.virtual_role_walk_reference import need

HOLDINGS=1326
NORMALIZER=1_624_350
EPOCHS=32
BITMAP_WORD_DELTA=(HOLDINGS+63)//64-1
LOOKUP_DELTA=8*BITMAP_WORD_DELTA
CHANCE=65_536+16_384*2*HOLDINGS+EPOCHS*(12_288+64*HOLDINGS+256*HOLDINGS.bit_length())
CHANCE_DELTA=CHANCE-fixed_forecast()['chance_work']
IDENTITY_WORK=512+128*2*HOLDINGS
RECORD_WORK=16*296+512


def expanded(base,identity):
    result=deepcopy(base)
    rows=result['quotas']['rows']
    delta=LOOKUP_DELTA*rows
    words=BITMAP_WORD_DELTA*rows
    result['borrowed_catalog']+=delta
    result['catalog_work']+=delta
    result['catalog_entries']+=words
    result['entries']+=words
    result['payload_bits']+=64*words
    result['role_combined']+=delta
    result['role_headroom']-=delta
    result['chance_work']=CHANCE
    result['parent_work']+=identity
    result['work']+=delta+CHANCE_DELTA+identity
    return result


def forecast():
    model=expanded(shared_forecast(),IDENTITY_WORK)
    need((BITMAP_WORD_DELTA,LOOKUP_DELTA,CHANCE,CHANCE_DELTA,IDENTITY_WORK)==
         (20,160,46_714_880,46_135_296,339_968),'full-range exact dimensions')
    need((model['work'],model['role_combined'],model['component'],model['catalog_entries'],
          model['catalog_work'],model['entries'],model['payload_bits'],model['parent_work'])==
         (227_063_056,66_589_168,62_649_968,209_984,3_408_928,645_264,62_803_876,33_613_376),
         'full-range independent complete admission')
    caps=model['caps']
    need(model['work']<=caps['work'] and model['role_combined']<=caps['component'] and
         model['entries']<=caps['entries'] and model['payload_bits']<=caps['payload_bits'] and
         model['catalog_work']<=caps['catalog'] and model['chance_work']<=caps['chance'] and
         model['parent_work']<=caps['parent'],'full-range unchanged composed caps')
    return model


def virtual_fixed_forecast():
    """Internal exact fixed-record arithmetic comparison, without identity adjustment."""
    return expanded(fixed_forecast(),0)


def header_for(*limits,shared=True,identity=True):
    h=list(fixed_header(*limits))
    rows=limits[0] if limits else ROWS
    catalog=LOOKUP_DELTA*rows;words=BITMAP_WORD_DELTA*rows
    extra=IDENTITY_WORK if identity else 0
    released=rows*RECORD_WORK if shared else 0
    h[1]=6 if shared else 4
    h[4]+=catalog+CHANCE_DELTA+extra-released
    h[5]+=words;h[6]+=64*words
    h[9]+=catalog;h[11]+=CHANCE_DELTA
    h[12]-=released;h[13]+=extra
    return tuple(h)


if __name__=='__main__':
    import json
    print(json.dumps(forecast(),indent=2))
