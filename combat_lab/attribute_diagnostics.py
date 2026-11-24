"""Explicit paired attribute comparisons, preserving budgets and causal boundaries."""
from copy import deepcopy
from .spatial_schema import obj,num,enum,array,ID
from .training_rules import ATTRIBUTES,resolve_fighter,damage

COMPARISONS=array(obj(dict(label=ID,baseline_matchup=ID,variant_matchup=ID,side=enum(0,1),
    attribute=enum(*ATTRIBUTES),scope=enum('direct_only','natural_income','equipment_eligibility'))),1,32)


def validate_comparisons(cfg):
    matches={m['name']:m for m in cfg['matchups']}
    for item in cfg.get('attribute_comparisons',[]):
        if item['baseline_matchup'] not in matches or item['variant_matchup'] not in matches:
            raise ValueError('Attribute comparison references an unknown matchup')
        base=matches[item['baseline_matchup']];variant=matches[item['variant_matchup']];side=item['side']
        a=base['combatants'][side];b=variant['combatants'][side]
        def without_name(f):return {k:v for k,v in f.items() if k not in ('name','build')}
        if without_name(base['combatants'][1-side])!=without_name(variant['combatants'][1-side]):
            raise ValueError('Attribute comparisons require an identical opponent')
        if a['hero']!=b['hero'] or a['level']!=b['level']:
            raise ValueError('Attribute comparisons require identical level and Hero status')
        for key in ('classification','encounter_kind','monster_modifiers','tp_budget_limit','hp_purchase_history','temporary_modifiers'):
            if a.get(key)!=b.get(key):
                raise ValueError('Attribute comparisons require identical non-attribute combat policies')
        for key in ('multipliers','hero_bonus','extra_earned_sp','budget','racial_rebase'):
            if a['progression'].get(key)!=b['progression'].get(key):
                raise ValueError('Attribute comparisons require identical progression policy')
        for stat in ATTRIBUTES:
            if stat!=item['attribute'] and any(a['progression'][k][stat]!=b['progression'][k][stat] for k in ('starting_base','allocated')):
                raise ValueError('Attribute comparison changes an unrelated attribute')
        if a['sp_purchases']!=b['sp_purchases'] or a['attack']!=b['attack'] or a['resources']!=b['resources']:
            raise ValueError('Attribute comparison cannot silently change abilities or resources')
        if item['scope']=='direct_only' and a['training']!=b['training']:
            raise ValueError('Direct-only comparison must hold training fixed')
        if item['scope']!='equipment_eligibility' and a['equipment']!=b['equipment']:
            raise ValueError('Attribute comparison must hold equipment fixed')


def summarize(cfg,results):
    matches={m['name']:m for m in cfg['matchups']};observed={m['name']:m for m in results};out=[]
    for item in cfg['attribute_comparisons']:
        side=item['side'];bm=matches[item['baseline_matchup']];vm=matches[item['variant_matchup']]
        a=bm['resolved'][side];b=vm['resolved'][side];opponent=bm['resolved'][1-side]
        # Fixed baseline training/equipment isolates direct attribute effects. Eligibility
        # changes are measured separately rather than inventing a legal counterfactual.
        counterfactual=deepcopy(vm['combatants'][side])
        counterfactual['training']=deepcopy(bm['combatants'][side]['training'])
        counterfactual['equipment']=deepcopy(bm['combatants'][side]['equipment'])
        counterfactual.pop('tp_budget_limit',None)
        try:
            direct=resolve_fighter(counterfactual,cfg['parameters'])
            direct_damage=damage(direct,opponent,cfg['parameters'])['normal']-damage(a,opponent,cfg['parameters'])['normal']
            direct_error=None
        except ValueError as e:
            direct=None;direct_damage=None;direct_error=str(e)
        points=b['attributes'][item['attribute']]-a['attributes'][item['attribute']]
        out.append(dict(**item,effective_attribute_delta=points,
            direct_derived_deltas={k:direct[k]-a[k] for k in ('max_hp','physical_accuracy','magical_accuracy','evasion','weight_capacity')} if direct else None,
            direct_post_armor_damage_delta=direct_damage,direct_counterfactual_limitation=direct_error,
            total_post_armor_damage_delta=damage(b,opponent,cfg['parameters'])['normal']-damage(a,opponent,cfg['parameters'])['normal'],
            additional_earned_tp=b['ledger']['total_tp']-a['ledger']['total_tp'],
            additional_earned_sp=b['ledger']['total_sp']-a['ledger']['total_sp'],
            training_effect_deltas={k:float(b['effects_exact'][k])-float(a['effects_exact'][k]) for k in a['effects_exact']},
            equipment_changed=bm['combatants'][side]['equipment']!=vm['combatants'][side]['equipment'],
            baseline_ledger=a['ledger'],variant_ledger=b['ledger'],
            observed_win_rate_delta=observed[item['variant_matchup']]['combatants'][side]['win_rate']-observed[item['baseline_matchup']]['combatants'][side]['win_rate'],
            scope_note='Conditional legal fixtures; direct attribute effects separated from training income and equipment. No balance winner selected.'))
    return out
