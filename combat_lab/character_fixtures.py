"""Explicit numerical research controls, not complete campaign equipment builds."""
from .character_rules import default_policy
from .character_schema import ATTRIBUTES
from .expressions import ref as R

SOURCE = dict(status='experimental', source='M2 diagnostic fixture; no catalogue or learned-ability certification')


def build(identifier='hero', level=25, race='untouched_serpentari'):
    return dict(config_version=1, mode='numerical', policy=default_policy(), build=dict(
        id=identifier, name=identifier, hero=True, level=level, race=race,
        allocated=dict.fromkeys(ATTRIBUTES,0),
        grants=dict(attribute_points=0,sp=0,tp=0,provenance=dict(SOURCE)),
        enhancements=[], equipment=[], sp_purchases=[], ranks={},
        permissions=[dict(id='physical_means',kind='physical',source='innate',source_id='declared_body',
                          effects=['damage','physical_control','feint','utility'],provenance=dict(SOURCE))],
        profiles=[dict(id='diagnostic_str_attack',kind='physical',accuracy_basis='physical_accuracy',
            accuracy_bonus=0,inherent_damage=0,attribute_damage=R('stat.str_damage'),fixed_ap=0,
            permission_ids=['physical_means'],provenance=dict(SOURCE))]))


def enhancement(identifier='implant', kind='cybernetic', **attributes):
    return dict(id=identifier,kind=kind,attributes={k:attributes.get(k,0) for k in ATTRIBUTES},
        qualification=dict.fromkeys((*ATTRIBUTES,'weight_capacity','handling'),0),
        initiative_bonus=0,reflex_bonus=0,provenance=dict(SOURCE))


def equipment(identifier='sword', governing='weight', burden=0):
    return dict(id=identifier,governing=governing,burden=burden,armor=0,energy_resistance=0,
                accuracy_bonus=0,agility_bonus=0,defense_bonus=0,requirements=[],provenance=dict(SOURCE))


def action(identifier='strike', actor='hero', target='target', **changes):
    a = dict(id=identifier,turn=0,actor=actor,target=target,profile='diagnostic_str_attack',
        permission='physical_means',effect='damage',actions=1,geometry_confirmed=True,
        mana_source='none',mana_investment=0,full_channel_limit=0,minimum_one_mp_eligible=False)
    a.update(changes)
    return a


def actions_payload(actions=None, actor=None, target=None):
    return dict(config_version=1,mode='numerical',characters=[actor or build(),target or build('target')],
                actions=actions if actions is not None else [action()])
