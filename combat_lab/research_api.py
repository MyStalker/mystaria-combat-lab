"""Stable research command API carried through the existing discovery envelope."""
from copy import deepcopy
import json
import time
from uuid import UUID
from . import VERSION,store
from .engine import canonical
from .expressions import ARITY,LANGUAGE,MAX_DEPTH,MAX_NODES,MAX_STEPS,fail
from .research_rules import default_ruleset,validate_ruleset,shape,number
from .research_builds import construct,standard_build
from .research_jobs import digest,patch,expand_plan,TYPE

API_VERSION=1
ACTIONS=('capabilities','specification','expression.operations','ruleset.validate','ruleset.create','ruleset.clone',
    'ruleset.patch','ruleset.get','ruleset.compare','ruleset.export','ruleset.import','ruleset.history',
    'checkpoint.set','checkpoint.get','checkpoint.history','checkpoint.restore','build.construct',
    'job.submit','job.status','job.cancel','job.resume','job.results','job.compare',
    'engineering.specification','engineering.evaluate',
    'character.specification','character.construct','actions.evaluate',
    'powered.specification','powered.resolve','powered.job.submit',
    'technology.specification','technology.construct','technology.matrix',
    'machine.specification','machine.evaluate','machine.structure_check','runtime.status',
    'technology.combat.specification','technology.combat.resolve','technology.combat.job.submit',
    'machine.combat.specification','machine.combat.resolve','machine.combat.job.submit',
    'implants.specification','implants.construct','body.interface.specification','body.interface.resolve','body.interface.job.submit',
    'shared.status.specification','shared.status.resolve','shared.status.job.submit',
    'shared.burning.specification','shared.burning.resolve','shared.burning.job.submit',
    'encounter.specification','encounter.prepare','encounter.job.submit',
    'component.search.specification','component.search.prepare','component.search.job.submit',
    'hp.spatial.specification','hp.spatial.query','hp.spatial.prepare','hp.spatial.job.submit',
    'hp.area.specification','hp.area.query','hp.area.prepare','hp.area.job.submit',
    'hp.launcher.specification','hp.launcher.query','hp.launcher.prepare','hp.launcher.job.submit',
    'hp.barrier.specification','hp.barrier.query','hp.barrier.prepare','hp.barrier.job.submit',
    'hp.projection.specification','hp.projection.query','hp.projection.prepare','hp.projection.job.submit',
    'hp.interception.specification','hp.interception.query','hp.interception.prepare','hp.interception.job.submit',
    'hp.collimation.specification','hp.collimation.query','hp.collimation.prepare','hp.collimation.job.submit',
    'hp.hostile.specification','hp.hostile.query','hp.hostile.prepare','hp.hostile.job.submit',
    'hp.projector.specification','hp.projector.query','hp.projector.prepare','hp.projector.job.submit',
    'hp.hardlight.specification','hp.hardlight.query','hp.hardlight.prepare','hp.hardlight.job.submit',
    'hp.defense.specification','hp.defense.query','hp.defense.prepare','hp.defense.job.submit',
    'hp.environment.specification','hp.environment.query','hp.environment.prepare','hp.environment.job.submit',
    'hp.scenario.specification','hp.scenario.templates','hp.scenario.query','hp.scenario.prepare','hp.scenario.job.submit',
    'hp.tactics.specification','hp.tactics.templates','hp.tactics.query','hp.tactics.prepare','hp.tactics.job.submit',
    'hp.awareness.specification','hp.awareness.templates','hp.awareness.query','hp.awareness.prepare','hp.awareness.job.submit',
    'hp.planning.specification','hp.planning.templates','hp.planning.query','hp.planning.prepare','hp.planning.job.submit',
    'hp.sensors.specification','hp.sensors.templates','hp.sensors.query','hp.sensors.prepare','hp.sensors.job.submit',
    'hp.countersensors.specification','hp.countersensors.templates','hp.countersensors.query','hp.countersensors.prepare','hp.countersensors.job.submit',
    'hp.links.specification','hp.links.templates','hp.links.query','hp.links.prepare','hp.links.job.submit',
    'hp.team.specification','hp.team.templates','hp.team.query','hp.team.prepare','hp.team.job.submit',
    'hp.mission.specification','hp.mission.templates','hp.mission.query','hp.mission.prepare','hp.mission.job.submit')


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS research_rulesets (hash TEXT PRIMARY KEY, config TEXT NOT NULL, parent TEXT, created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS research_commands (id TEXT PRIMARY KEY, request TEXT NOT NULL, response TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS research_checkpoints (name TEXT NOT NULL, revision INTEGER NOT NULL, hash TEXT NOT NULL, tags TEXT NOT NULL, PRIMARY KEY(name,revision));
        CREATE TABLE IF NOT EXISTS research_batches (job_id TEXT NOT NULL, task INTEGER NOT NULL, aggregate TEXT NOT NULL, PRIMARY KEY(job_id,task));
    ''')


def put(db,r,parent=None):
    validate_ruleset(r);h=digest(r)
    db.execute('INSERT OR IGNORE INTO research_rulesets VALUES (?,?,?,?)',(h,canonical(r),parent,time.time()))
    return h


def get(db,h):
    row=db.execute('SELECT config FROM research_rulesets WHERE hash=?',(h,)).fetchone()
    if row is None:fail('$.ruleset_id','existing immutable content hash')
    return json.loads(row[0])


def snapshot(db,payload):
    if ('ruleset' in payload)==('ruleset_id' in payload):fail('$','exactly one ruleset or ruleset_id')
    return get(db,payload['ruleset_id']) if 'ruleset_id' in payload else deepcopy(payload['ruleset'])


def specification():
    return dict(api_version=1,transport=dict(tool='submit_experiment',experiment_type='hp_d20_duel_v1',
        seed=0,trials=1,configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='capabilities',payload={}))),
        actions={
            'capabilities':{},'specification':{},'expression.operations':{},
            'engineering.specification':{},
            'engineering.evaluate':{'payload':'engineering-1 config_version 1, mode numerical; discover engineering.specification'},
            'character.specification':{'section':'optional construct/actions'},
            'character.construct':{'payload':'character-1 numerical constructor; discover character.specification'},
            'actions.evaluate':{'payload':'numerical commitment/check sequence; no fuel/effect resolution'},
            'powered.specification':{'section':'optional scene/script/plan'},
            'powered.resolve':{'payload':'scripted powered-1 construction/resource/damage trace'},
            'powered.job.submit':{'plan':'bounded paired-duel powered-1 study; requires matching installed extension'},
            'technology.combat.specification':{'section':'optional scene/script/plan'},
            'technology.combat.resolve':{'payload':'explicit-turn sourced Sonic/Disruptor/ammunition script'},
            'technology.combat.job.submit':{'plan':'bounded technology-combat-1 paired study'},
            'implants.specification':{},
            'implants.construct':{'payload':'actual installed systems plus M2 body and engineering inventory'},
            'hp.mission.specification':{'section':'optional scene/plan/query/template'},
            'hp.mission.templates':{'name':'optional patrol/service_stop/hard_road/forced_march fixture'},
            'hp.mission.query':{'scene':'qualified mission','query':'deterministic step schedule, travel days and party start state; zero trials'},
            'hp.mission.prepare':{'plan':'bounded mission-sequence study; zero trials'},
            'hp.mission.job.submit':{'plan':'paired protected-worker mission-sequence study'},
            'hp.team.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.team.templates':{'name':'optional focus/spread/silent/blocked_signal fixture'},
            'hp.team.query':{'scene':'qualified scenario','query':'restricted coordinator observation with linked target marks or decision preview; zero actions'},
            'hp.team.prepare':{'plan':'bounded linked team-coordination study; zero trials'},
            'hp.team.job.submit':{'plan':'paired protected-worker linked team-coordination study'},
            'hp.links.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.links.templates':{'name':'optional linked_contact/blocked_link/out_of_range/concealed_source fixture'},
            'hp.links.query':{'scene':'qualified scenario','query':'restricted observation with own and relayed sensor contacts or decision preview; zero actions'},
            'hp.links.prepare':{'plan':'bounded Cipherlight contact-link study; zero trials'},
            'hp.links.job.submit':{'plan':'paired protected-worker Cipherlight contact-link study'},
            'hp.countersensors.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.countersensors.templates':{'name':'optional mana_concealed/mana_outmatched/equal_tier/wrong_modality/echo_concealed fixture'},
            'hp.countersensors.query':{'scene':'qualified scenario','query':'restricted observation with filtered sensor contacts or decision preview; zero actions'},
            'hp.countersensors.prepare':{'plan':'bounded countersensor concealment study; zero trials'},
            'hp.countersensors.job.submit':{'plan':'paired protected-worker countersensor concealment study'},
            'hp.sensors.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.sensors.templates':{'name':'optional mana_contact/mana_wall/echo_contact/echo_low_quality fixture'},
            'hp.sensors.query':{'scene':'qualified scenario','query':'restricted observation with sensor contacts or decision preview; zero actions'},
            'hp.sensors.prepare':{'plan':'bounded handheld sensor contact study; zero trials'},
            'hp.sensors.job.submit':{'plan':'paired protected-worker handheld sensor contact study'},
            'hp.planning.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.planning.templates':{'name':'optional goal/firing_position/dash_attack/conserve/hidden/report_budget fixture'},
            'hp.planning.query':{'scene':'qualified scenario','query':'restricted observation or decision preview; zero actions'},
            'hp.planning.prepare':{'plan':'bounded bounded geometric action plans; zero trials'},
            'hp.planning.job.submit':{'plan':'paired protected-worker bounded geometric action plans'},
            'hp.awareness.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.awareness.templates':{'name':'optional memory/expiry/report/blocked_report/blind_sender fixture'},
            'hp.awareness.query':{'scene':'qualified scenario','query':'restricted observation or decision preview; zero actions'},
            'hp.awareness.prepare':{'plan':'bounded sight memory and paid reports; zero trials'},
            'hp.awareness.job.submit':{'plan':'paired protected-worker sight memory and paid reports'},
            'hp.tactics.specification':{'section':'optional scene/plan/query/template/observation'},
            'hp.tactics.templates':{'name':'optional visible/hidden/waypoint/approach/retreat fixture'},
            'hp.tactics.query':{'scene':'qualified scenario','query':'restricted observation or decision preview; zero actions'},
            'hp.tactics.prepare':{'plan':'bounded reactive tactics; zero trials'},
            'hp.tactics.job.submit':{'plan':'paired protected-worker reactive tactics'},
            'hp.scenario.specification':{'section':'optional scene/plan/query/template'},
            'hp.scenario.templates':{'name':'optional open/corridor/urban/fort/escort/retreat fixture'},
            'hp.scenario.query':{'scene':'qualified scenario','query':'zone/objectives preview; no progress/action mutation'},
            'hp.scenario.prepare':{'plan':'bounded objective scenario; zero trials'},
            'hp.scenario.job.submit':{'plan':'paired protected-worker objective scenarios'},
            'hp.environment.specification':{'section':'optional scene/plan/query'},
            'hp.environment.query':{'scene':'one actual environmental manifest','query':'fall, hazard or burial preview'},
            'hp.environment.prepare':{'plan':'bounded environmental study; zero trials'},
            'hp.environment.job.submit':{'plan':'paired protected-worker environmental encounters'},
            'hp.defense.specification':{'section':'optional scene/plan/query'},
            'hp.defense.query':{'scene':'one actual combined-defense manifest','query':'field, loadout, area, launcher or packet preview'},
            'hp.defense.prepare':{'plan':'bounded combined-defense study; zero trials'},
            'hp.defense.job.submit':{'plan':'paired protected-worker combined-defense encounters'},
            'hp.hardlight.specification':{'section':'optional scene/plan/query'},
            'hp.hardlight.query':{'scene':'qualified Hardlight loadout scene','query':'read-only loadout selection and exact fuel preview'},
            'hp.hardlight.prepare':{'plan':'bounded Hardlight equipment study; zero trials'},
            'hp.hardlight.job.submit':{'plan':'paired protected-worker Hardlight encounters'},
            'hp.projector.specification':{'section':'optional scene/plan/query'},
            'hp.projector.query':{'scene':'actual enhanced projector scene','query':'field, projection, hostile_check, cover, packet or status_cover'},
            'hp.projector.prepare':{'plan':'bounded qualified enhancement study; zero trials'},
            'hp.projector.job.submit':{'plan':'paired protected-worker enhanced direct packets'},
            'hp.hostile.specification':{'section':'optional scene/plan/query'},
            'hp.hostile.query':{'scene':'contested creature-anchor scene','query':'field, projection, hostile_check, cover, packet or status_cover preview'},
            'hp.hostile.prepare':{'plan':'bounded contested incoming/outgoing direct-packet study; zero trials'},
            'hp.hostile.job.submit':{'plan':'paired protected-worker contested direct-packet encounters'},
            'hp.collimation.specification':{'section':'optional scene/plan/query'},
            'hp.collimation.query':{'scene':'Collimated wall scene','query':'wall, projection, crossing, cover, packet or status_cover preview'},
            'hp.collimation.prepare':{'plan':'bounded fixed one-way direct-packet wall study; zero trials'},
            'hp.collimation.job.submit':{'plan':'paired protected-worker Collimated direct-packet encounters'},
            'hp.interception.specification':{'section':'optional scene/plan/query'},
            'hp.interception.query':{'scene':'typed interception scene','query':'field, projection, cover, packet, status_cover or area preview'},
            'hp.interception.prepare':{'plan':'bounded qualified status/hybrid/physical-burst study; zero trials'},
            'hp.interception.job.submit':{'plan':'paired protected-worker typed interception encounters'},
            'hp.projection.specification':{'section':'optional scene/plan/query'},
            'hp.projection.query':{'scene':'projected-field/cover scene','query':'field, projection or cover preview'},
            'hp.projection.prepare':{'plan':'bounded direct-weapon projected-field/cover study; zero trials'},
            'hp.projection.job.submit':{'plan':'paired protected-worker projected-field/cover encounters'},
            'hp.barrier.specification':{'section':'optional scene/plan/query'},
            'hp.barrier.query':{'scene':'self-projector scene','query':'actual hardware/cost/state preview'},
            'hp.barrier.prepare':{'plan':'bounded direct-weapon self-barrier study; zero trials'},
            'hp.barrier.job.submit':{'plan':'paired protected-worker self-barrier encounters'},
            'hp.launcher.specification':{'section':'optional scene/plan/query'},
            'hp.launcher.query':{'scene':'conditional QI launcher scene','query':'actual ready slot and center; preview only'},
            'hp.launcher.prepare':{'plan':'bounded stock/mount/delivery study; zero trials'},
            'hp.launcher.job.submit':{'plan':'paired launcher encounters on the protected worker'},
            'hp.area.specification':{'section':'optional scene/plan/query'},
            'hp.area.query':{'scene':'conditional physical grenade/Stonewall scene','query':'grenade and center; preview only'},
            'hp.area.prepare':{'plan':'qualified bounded blast study; zero trials'},
            'hp.area.job.submit':{'plan':'paired physical grenade encounters on the protected worker'},
            'hp.spatial.specification':{'section':'optional scene/plan/query'},
            'hp.spatial.query':{'scene':'qualified current-HP spatial scene','query':'path, delivery or visibility preview; no action/trials'},
            'hp.spatial.prepare':{'plan':'qualified bounded map/encounter study; zero trials'},
            'hp.spatial.job.submit':{'plan':'paired current-HP spatial encounters on the protected worker'},
            'component.search.specification':{'section':'optional plan/dimension'},
            'component.search.prepare':{'plan':'typed component/training search qualification; zero trials','offset':'optional page offset','limit':'optional page size'},
            'component.search.job.submit':{'plan':'bounded paired training and independent validation'},
            'encounter.specification':{'section':'optional scenario/plan'},
            'encounter.prepare':{'plan':'validate real team/sequence state and bounded work, without trials'},
            'encounter.job.submit':{'plan':'paired stationary team/sequence study'},
            'shared.burning.specification':{'section':'optional scene/script/plan'},
            'shared.burning.resolve':{'payload':'ordinary fire, proper body ticks and qualified counters'},
            'shared.burning.job.submit':{'plan':'bounded ongoing-body condition study'},
            'shared.status.specification':{'section':'optional scene/script/plan'},
            'shared.status.resolve':{'payload':'shared Freeze/Binding/Sonic and qualified counters'},
            'shared.status.job.submit':{'plan':'bounded physical/condition strategies with explicit outcome policy'},
            'body.interface.specification':{'section':'optional construct/scene/script/plan'},
            'body.interface.resolve':{'payload':'actual implants and occupied Sleep script'},
            'body.interface.job.submit':{'plan':'bounded body-interface paired physical study'},
            'machine.combat.specification':{'section':'optional scene/script/plan'},
            'machine.combat.resolve':{'payload':'stationary structural combat, actual controllers and shared resources'},
            'machine.combat.job.submit':{'plan':'bounded paired machine-combat-1 study; explicit preparation policy'},
            'technology.specification':{'section':'optional case/matrix; sourced profiles and explicit research controls'},
            'technology.construct':{'payload':'technology-research-1 case compiler; outputs ordinary powered-1 scene'},
            'technology.matrix':{'payload':'bounded source-pinned matrix page; outputs a validated powered-1 plan'},
            'machine.specification':{},
            'machine.evaluate':{'payload':'mixed-material numerical machine recipe; discover machine.specification'},
            'machine.structure_check':{'construction':'machine recipe','kind':'sustained/burst','roll':'flat d20','override':False,'rounding':'floor_test/ceil_test'},
            'runtime.status':{},
            'ruleset.validate':{'ruleset':'complete ruleset OR ruleset_id'},
            'ruleset.create':{'ruleset':'optional full config; omitted creates default experimental control'},
            'ruleset.clone':{'ruleset_id':'source hash','name':'new name'},
            'ruleset.patch':{'ruleset_id':'source hash','changes':[{'op':'set','path':['formulas','natural_hp'],'value':{'op':'add','args':[75,{'op':'mul','args':[3.5,{'ref':'attr.end'}]}]}}]},
            'ruleset.get':{'ruleset_id':'hash'},'ruleset.export':{'ruleset_id':'hash'},'ruleset.import':{'config_json':'JSON ruleset string'},
            'ruleset.compare':{'left':'hash','right':'hash'},'ruleset.history':{'offset':0,'limit':20},
            'checkpoint.set':{'name':'name','ruleset_id':'hash','expected_revision':0,'tags':['label']},
            'checkpoint.get':{'name':'name'},'checkpoint.history':{'name':'name'},
            'checkpoint.restore':{'name':'name','revision':1,'expected_revision':2},
            'build.construct':{'ruleset_id':'hash OR ruleset','build':'see standard_builds','level':25},
            'job.submit':{'plan':'see plan','ruleset_id':'optional substitute for plan.ruleset'},
            'job.status':{'job_id':'UUID'},'job.cancel':{'job_id':'UUID'},'job.resume':{'job_id':'UUID'},
            'job.results':{'job_id':'UUID','view':'summary | matchups | builds | full','offset':0,'limit':10},
            'job.compare':{'job_id':'UUID','baseline_id':'completed baseline UUID'}},
        default_ruleset=default_ruleset(),standard_builds=[standard_build(a) for a in ('damage','accuracy','evasion','health','armor','generalist')],
        plan=dict(kind='tournament',ruleset='complete ruleset (or outer ruleset_id)',levels=[25,100],trials=200,seed=42,max_rounds=100,max_encounters=100000,
            optional_fields=['builds','variants:[{label,changes}]','sweep:[{path,values}]','aggregate_levels','max_work','trace_trials',
                'objectives:[{metric,archetype?,min?,max?,target?,weight}]',
                'optimization:{base,candidates?,sample?:[{path,values}],max_candidates,allow_single_opponent?}','validation_seed']),
        documentation='docs/PROGRAMMABLE_RESEARCH.md',limits=dict(max_message_bytes=262144,max_variants=32,max_builds=16,max_levels=16,max_encounters=2000000),
        no_discovery_refresh='This API is nested in the 0.13.1 extensible configuration envelope; adding formulas/properties/triggers does not change discovery.')


def handle(db,args):
    shape(args,('experiment_id','experiment_type','seed','trials','configuration'),('experiment_id','experiment_type','seed','trials','configuration'))
    command_id=str(UUID(args['experiment_id']))
    number(args['seed'],0,2**32-1,'$.seed',True);number(args['trials'],1,2000000,'$.trials',True)
    if args['experiment_type']!='hp_d20_duel_v1':fail('$.experiment_type','hp_d20_duel_v1 research transport')
    cfg=args['configuration'];shape(cfg,('schema_version','ruleset','request'),('schema_version','ruleset','request'),'$.configuration')
    if cfg['schema_version']!=4 or cfg['ruleset']!='research-1':fail('$.configuration','schema_version 4/ruleset research-1')
    req=cfg['request'];shape(req,('api_version','action','payload'),('api_version','action','payload'),'$.request')
    if req['api_version']!=1 or req['action'] not in ACTIONS:fail('$.request','api_version 1 and action '+str(ACTIONS))
    if len(canonical(args).encode())>262144:fail('$','request <=262144 bytes')
    initialize(db);action=req['action'];p=req['payload']
    read_only=action in ('capabilities','specification','expression.operations','ruleset.validate','ruleset.get','ruleset.compare','ruleset.export','ruleset.history',
        'checkpoint.get','checkpoint.history','build.construct','job.status','job.results','job.compare',
        'engineering.specification','engineering.evaluate',
        'character.specification','character.construct','actions.evaluate',
        'powered.specification','powered.resolve',
        'technology.specification','technology.construct','technology.matrix',
        'machine.specification','machine.evaluate','machine.structure_check','runtime.status',
        'technology.combat.specification','technology.combat.resolve',
        'machine.combat.specification','machine.combat.resolve',
        'implants.specification','implants.construct','body.interface.specification','body.interface.resolve',
        'shared.status.specification','shared.status.resolve',
        'shared.burning.specification','shared.burning.resolve',
        'encounter.specification','encounter.prepare',
        'component.search.specification','component.search.prepare',
        'hp.spatial.specification','hp.spatial.query','hp.spatial.prepare',
        'hp.area.specification','hp.area.query','hp.area.prepare',
        'hp.launcher.specification','hp.launcher.query','hp.launcher.prepare',
        'hp.barrier.specification','hp.barrier.query','hp.barrier.prepare',
        'hp.projection.specification','hp.projection.query','hp.projection.prepare',
        'hp.interception.specification','hp.interception.query','hp.interception.prepare',
        'hp.collimation.specification','hp.collimation.query','hp.collimation.prepare',
        'hp.hostile.specification','hp.hostile.query','hp.hostile.prepare',
        'hp.projector.specification','hp.projector.query','hp.projector.prepare',
        'hp.environment.specification','hp.environment.query','hp.environment.prepare',
        'hp.scenario.specification','hp.scenario.templates','hp.scenario.query','hp.scenario.prepare',
        'hp.mission.specification','hp.mission.templates','hp.mission.query','hp.mission.prepare',
        'hp.team.specification','hp.team.templates','hp.team.query','hp.team.prepare',
        'hp.links.specification','hp.links.templates','hp.links.query','hp.links.prepare',
        'hp.countersensors.specification','hp.countersensors.templates','hp.countersensors.query','hp.countersensors.prepare',
        'hp.sensors.specification','hp.sensors.templates','hp.sensors.query','hp.sensors.prepare',
        'hp.planning.specification','hp.planning.templates','hp.planning.query','hp.planning.prepare',
        'hp.awareness.specification','hp.awareness.templates','hp.awareness.query','hp.awareness.prepare',
        'hp.tactics.specification','hp.tactics.templates','hp.tactics.query','hp.tactics.prepare',
        'hp.hardlight.specification','hp.hardlight.query','hp.hardlight.prepare',
        'hp.defense.specification','hp.defense.query','hp.defense.prepare')
    if not read_only:
        prior=db.execute('SELECT request,response FROM research_commands WHERE id=?',(command_id,)).fetchone()
        if prior:
            if prior[0]!=canonical(req):fail('$.experiment_id','new UUID for a different command')
            return json.loads(prior[1])
    if action=='hp.mission.job.submit':
        # Slow multi-encounter preparation runs before the queue write lock.
        from .hp_mission_jobs import preflight
        preflight(p)
    if action=='job.submit':
        # Building every variant's fighters can take seconds on a busy host; do it
        # before BEGIN IMMEDIATE so a running job's checkpoints are never starved.
        submit_preflight(db,p)
    with db:
        if not read_only:db.execute('BEGIN IMMEDIATE')
        result=dispatch(db,action,p,command_id)
        result=dict(result,api_version=1,action=action)
        if not read_only:db.execute('INSERT INTO research_commands VALUES (?,?,?)',(command_id,canonical(req),canonical(result)))
    return result


_SUBMIT={}

def submit_preflight(db,p):
    """Validate and expand a research plan once, outside the queue write lock.

    The result is cached by the canonical payload and resolved ruleset, so the
    transaction reuses it instead of rebuilding every fighter while holding
    BEGIN IMMEDIATE. Failures are never cached.
    """
    shape(p,('plan','ruleset_id'),('plan',));plan=deepcopy(p['plan'])
    if 'ruleset_id' in p:
        if 'ruleset' in plan:fail('$.plan','only ruleset_id or plan.ruleset')
        plan['ruleset']=get(db,p['ruleset_id'])
    key=digest(plan)
    if key not in _SUBMIT:
        variants,_,_,total=expand_plan(plan);_SUBMIT.clear();_SUBMIT[key]=(variants,total)
    variants,total=_SUBMIT[key]
    return plan,variants,total


def dispatch(db,action,p,command_id):
    if action=='hp.mission.specification':
        shape(p,('section',))
        from .hp_mission_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_mission import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_MISSION.md')
    if action=='hp.mission.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_mission import Mission
        from .hp_mission_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query')
        return dict(engine='hp-mission-1',preview=Mission(p['scene']).schedule(),executed_trials=0,committed_actions=0)
    if action=='hp.mission.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_mission import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-mission-1',executed_trials=0,planned_sequences=len(rows)*p['plan']['trials'],
            planned_encounters=sum(p['plan']['trials']*len(r['template'].legs) for r in rows),total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller mission preparation page <=1 MiB')
        return out
    if action=='hp.mission.job.submit':
        from .hp_mission_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.mission.templates':
        from .hp_mission_schema import TEMPLATE
        from .hp_mission_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-mission-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.team.specification':
        shape(p,('section',))
        from .hp_team_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_team import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_TEAM.md')
    if action=='hp.team.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_team import Session
        from .hp_team_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.team_observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-team-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.team.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_team import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-team-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller team preparation page <=1 MiB')
        return out
    if action=='hp.team.job.submit':
        from .hp_team_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.team.templates':
        from .hp_team_schema import TEMPLATE
        from .hp_team_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-team-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.links.specification':
        shape(p,('section',))
        from .hp_links_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_links import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_LINKS.md')
    if action=='hp.links.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_links import Session
        from .hp_links_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.sensor_observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-links-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.links.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_links import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-links-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller link preparation page <=1 MiB')
        return out
    if action=='hp.links.job.submit':
        from .hp_links_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.links.templates':
        from .hp_links_schema import TEMPLATE
        from .hp_links_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-links-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.countersensors.specification':
        shape(p,('section',))
        from .hp_countersensors_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_countersensors import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_COUNTERSENSORS.md')
    if action=='hp.countersensors.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_countersensors import Session
        from .hp_countersensors_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.sensor_observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-countersensors-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.countersensors.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_countersensors import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-countersensors-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller countersensor preparation page <=1 MiB')
        return out
    if action=='hp.countersensors.job.submit':
        from .hp_countersensors_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.countersensors.templates':
        from .hp_countersensors_schema import TEMPLATE
        from .hp_countersensors_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-countersensors-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.sensors.specification':
        shape(p,('section',))
        from .hp_sensors_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_sensors import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_SENSORS.md')
    if action=='hp.sensors.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_sensors import Session
        from .hp_sensors_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.sensor_observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-sensors-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.sensors.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_sensors import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-sensors-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller sensor contact preparation page <=1 MiB')
        return out
    if action=='hp.sensors.job.submit':
        from .hp_sensors_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.sensors.templates':
        from .hp_sensors_schema import TEMPLATE
        from .hp_sensors_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-sensors-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.planning.specification':
        shape(p,('section',))
        from .hp_planning_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_planning import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_PLANNING.md')
    if action=='hp.planning.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_planning import Session
        from .hp_planning_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.planning_observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-planning-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.planning.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_planning import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-planning-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller geometric planning preparation page <=1 MiB')
        return out
    if action=='hp.planning.job.submit':
        from .hp_planning_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.planning.templates':
        from .hp_planning_schema import TEMPLATE
        from .hp_planning_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-planning-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.awareness.specification':
        shape(p,('section',))
        from .hp_awareness_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_awareness import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_AWARENESS.md')
    if action=='hp.awareness.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_awareness import Session
        from .hp_awareness_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.awareness_observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-awareness-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.awareness.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_awareness import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-awareness-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller awareness preparation page <=1 MiB')
        return out
    if action=='hp.awareness.job.submit':
        from .hp_awareness_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.awareness.templates':
        from .hp_awareness_schema import TEMPLATE
        from .hp_awareness_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-awareness-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.tactics.specification':
        shape(p,('section',))
        from .hp_tactics_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_tactics import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_TACTICS.md')
    if action=='hp.tactics.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_tactics import Session
        from .hp_tactics_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.observe(q['actor']) if q['kind']=='observation' else s.decision(q['actor'],q['phase'],False)
        return dict(engine='hp-tactics-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.tactics.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_tactics import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-tactics-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller reactive-tactics preparation page <=1 MiB')
        return out
    if action=='hp.tactics.job.submit':
        from .hp_tactics_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.tactics.templates':
        from .hp_tactics_schema import TEMPLATE
        from .hp_tactics_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-tactics-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.scenario.specification':
        shape(p,('section',))
        from .hp_scenario_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_scenario import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_SCENARIO.md')
    if action=='hp.scenario.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_scenario import Session
        from .hp_scenario_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.zone_preview(q['zone']) if q['kind']=='zone' else dict(objectives=s.evaluate_objectives(False),round=s.round)
        return dict(engine='hp-scenario-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.scenario.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_scenario import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-scenario-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller objective-scenario preparation page <=1 MiB')
        return out
    if action=='hp.scenario.job.submit':
        from .hp_scenario_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.scenario.templates':
        from .hp_scenario_schema import TEMPLATE
        from .hp_scenario_fixtures import catalogue,scene
        from .spatial_schema import check
        check(p,TEMPLATE,'$.payload')
        return dict(engine='hp-scenario-1',templates=catalogue(),scene=scene(p['name']) if 'name' in p else None,executed_trials=0,committed_actions=0)
    if action=='hp.environment.specification':
        shape(p,('section',))
        from .hp_environment_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_environment import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_ENVIRONMENT.md')
    if action=='hp.environment.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_environment import Session
        from .hp_environment_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        from .hp_environment import fall_damage
        if q['kind']=='fall':result=dict(damage=float(fall_damage(q['distance_feet'],q['deep_water'])),avoidance_roll=False)
        elif q['kind']=='hazard':result=s.hazard_preview(q['hazard'])
        else:result=s.burial_receipt(q['body'])
        return dict(engine='hp-environment-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.environment.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_environment import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-environment-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller environmental preparation page <=1 MiB')
        return out
    if action=='hp.environment.job.submit':
        from .hp_environment_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.defense.specification':
        shape(p,('section',))
        from .hp_defense_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_defense import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_DEFENSE.md')
    if action=='hp.defense.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_defense import Session
        from .hp_defense_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        if q['kind']=='field':result=s.preview_barrier(q['barrier'])
        elif q['kind']=='loadout':result=s.preview(q['rig'],q['selections'])
        elif q['kind']=='area':result=s.preview_area(q['grenade'],q['center'])
        elif q['kind']=='launcher':result=s.preview_launcher(q['launcher'],q['slot'],q['center'])
        else:result=s.preview_packet(q['source'])
        return dict(engine='hp-defense-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.defense.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_defense import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-defense-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller combined-defense preparation page <=1 MiB')
        return out
    if action=='hp.defense.job.submit':
        from .hp_defense_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.hardlight.specification':
        shape(p,('section',))
        from .hp_hardlight_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_hardlight import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_HARDLIGHT.md')
    if action=='hp.hardlight.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_hardlight import Session
        from .hp_hardlight_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.preview(q['rig'],q['selections'])
        return dict(engine='hp-hardlight-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.hardlight.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_hardlight import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-hardlight-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller hostile-anchor preparation page <=1 MiB')
        return out
    if action=='hp.hardlight.job.submit':
        from .hp_hardlight_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.projector.specification':
        shape(p,('section',))
        from .hp_projector_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_projector import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_PROJECTOR.md')
    if action=='hp.projector.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_projector import Session
        from .hp_projector_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        if q['kind']=='field':result=s.preview_field(q['barrier'])
        elif q['kind']=='projection':result=s.projection(s.barrier(q['barrier']),q['target'])
        elif q['kind']=='packet':result=s.preview_packet(q['source'])
        elif q['kind']=='status_cover':result=s.status_cover(q['source'],q['target'])
        elif q['kind']=='hostile_check':result=s.hostile_check(q['barrier'],q['target'],q['reflex_rolls'])
        else:result=s.cover(q['body'],q['weapon'],q['target'])
        return dict(engine='hp-projector-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.projector.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_projector import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-projector-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller hostile-anchor preparation page <=1 MiB')
        return out
    if action=='hp.projector.job.submit':
        from .hp_projector_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.hostile.specification':
        shape(p,('section',))
        from .hp_hostile_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_hostile import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_HOSTILE.md')
    if action=='hp.hostile.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_hostile import Session
        from .hp_hostile_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        if q['kind']=='field':result=s.preview_field(q['barrier'])
        elif q['kind']=='projection':result=s.projection(s.barrier(q['barrier']),q['target'])
        elif q['kind']=='packet':result=s.preview_packet(q['source'])
        elif q['kind']=='status_cover':result=s.status_cover(q['source'],q['target'])
        elif q['kind']=='hostile_check':result=s.hostile_check(q['barrier'],q['target'],q['reflex_rolls'])
        else:result=s.cover(q['body'],q['weapon'],q['target'])
        return dict(engine='hp-hostile-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.hostile.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_hostile import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-hostile-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller hostile-anchor preparation page <=1 MiB')
        return out
    if action=='hp.hostile.job.submit':
        from .hp_hostile_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.collimation.specification':
        shape(p,('section',))
        from .hp_collimation_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_collimation import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_COLLIMATION.md')
    if action=='hp.collimation.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_collimation import Session
        from .hp_collimation_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        if q['kind']=='wall':result=s.preview_wall(q['barrier'])
        elif q['kind']=='projection':result=s.wall_projection(s.barrier(q['barrier']),q['placement'])
        elif q['kind']=='packet':result=s.preview_packet(q['source'])
        elif q['kind']=='status_cover':result=s.status_cover(q['source'],q['target'])
        elif q['kind']=='crossing':result=s.crossing(q['body'],q['delivery'],q['source'],q['target'],q['placement'])
        else:result=s.cover(q['body'],q['weapon'],q['target'])
        return dict(engine='hp-collimation-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.collimation.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_collimation import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-collimation-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller wall preparation page <=1 MiB')
        return out
    if action=='hp.collimation.job.submit':
        from .hp_collimation_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.interception.specification':
        shape(p,('section',))
        from .hp_interception_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_interception import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_INTERCEPTION.md')
    if action=='hp.interception.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_interception import Session
        from .hp_interception_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        if q['kind']=='field':result=s.preview_barrier(q['barrier'])
        elif q['kind']=='projection':result=s.projection(s.barrier(q['barrier']),q['target'])
        elif q['kind']=='packet':result=s.preview_packet(q['source'])
        elif q['kind']=='status_cover':result=s.status_cover(q['source'],q['target'])
        elif q['kind']=='area':result=s.preview(q['grenade'],q['center'])
        else:result=s.cover(q['body'],q['weapon'],q['target'])
        return dict(engine='hp-interception-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.interception.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_interception import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-interception-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller interception preparation page <=1 MiB')
        return out
    if action=='hp.interception.job.submit':
        from .hp_interception_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.projection.specification':
        shape(p,('section',))
        from .hp_projection_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_projection import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_PROJECTION.md')
    if action=='hp.projection.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_projection import Session
        from .hp_projection_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        if q['kind']=='field':result=s.preview_barrier(q['barrier'])
        elif q['kind']=='projection':result=s.projection(s.barrier(q['barrier']),q['target'])
        else:result=s.cover(q['body'],q['weapon'],q['target'])
        return dict(engine='hp-projection-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.projection.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_projection import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-projection-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller projection preparation page <=1 MiB')
        return out
    if action=='hp.projection.job.submit':
        from .hp_projection_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.barrier.specification':
        shape(p,('section',))
        from .hp_barrier_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_barrier import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_BARRIER.md')
    if action=='hp.barrier.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_barrier import Session
        from .hp_barrier_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.preview_barrier(q['barrier'])
        return dict(engine='hp-barrier-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.barrier.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_barrier import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-barrier-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],
            total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller spatial preparation page <=1 MiB')
        return out
    if action=='hp.barrier.job.submit':
        from .hp_barrier_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.launcher.specification':
        shape(p,('section',))
        from .hp_launcher_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_launcher import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_LAUNCHER.md')
    if action=='hp.launcher.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_launcher import Session
        from .hp_launcher_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.preview_launcher(q['launcher'],q['slot'],q['center'])
        return dict(engine='hp-launcher-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.launcher.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_launcher import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-launcher-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],
            total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller spatial preparation page <=1 MiB')
        return out
    if action=='hp.launcher.job.submit':
        from .hp_launcher_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.area.specification':
        shape(p,('section',))
        from .hp_area_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_area import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_AREA.md')
    if action=='hp.area.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_area import Session
        from .hp_area_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.preview(q['grenade'],q['center'])
        return dict(engine='hp-area-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.area.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_area import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-area-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],
            total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller spatial preparation page <=1 MiB')
        return out
    if action=='hp.area.job.submit':
        from .hp_area_jobs import submit
        return submit(db,p,command_id)
    if action=='hp.spatial.specification':
        shape(p,('section',))
        from .hp_spatial_schema import schema,ENGINE,MILESTONE,LIMITS
        from .hp_spatial import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/HP_SPATIAL.md')
    if action=='hp.spatial.query':
        shape(p,('scene','query'),('scene','query'))
        from .hp_spatial import Session
        from .hp_spatial_schema import QUERY
        from .spatial_schema import check
        check(p['query'],QUERY,'$.query');q=p['query'];s=Session(p['scene'])
        result=s.preview_move(q['body'],q['destination'],q['mode']) if q['kind']=='path' else s.geometry(q['body'],q['delivery'],q['source'],q['target'],q['kind']=='visibility')
        return dict(engine='hp-spatial-1',preview=result,geometry_steps=s.board.steps,executed_trials=0,committed_actions=0)
    if action=='hp.spatial.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .hp_spatial import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work=prepare(p['plan'])
        out=dict(engine='hp-spatial-1',executed_trials=0,planned_encounters=len(rows)*p['plan']['trials'],
            total_cases=len(rows),offset=offset,conservative_work=work,
            cases=[dict(label=r['label'],receipts=r['receipts']) for r in rows[offset:offset+limit]],unsupported=UNSUPPORTED)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller spatial preparation page <=1 MiB')
        return out
    if action=='hp.spatial.job.submit':
        from .hp_spatial_jobs import submit
        return submit(db,p,command_id)
    if action=='component.search.specification':
        shape(p,('section',))
        from .component_search_schema import schema,ENGINE,MILESTONE,LIMITS
        from .component_search import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/COMPONENT_SEARCH.md')
    if action=='component.search.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .component_search import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,32,'$.offset',True);number(limit,1,4,'$.limit',True)
        prepared=prepare(p['plan']);rows=prepared['rows']
        output=dict(engine='component-search-1',executed_trials=0,total_candidates=len(rows),offset=offset,
            candidates=[dict(candidate_id=r['id'],configuration_sha256=r['configuration_sha256'],choices=r['choices'],receipts=r['receipts']) for r in rows[offset:offset+limit]],
            search=dict(raw_expansions=prepared['raw_expansions'],rejected=prepared['rejected'],aliases=prepared['aliases']),
            conservative_work=prepared['conservative_work'],worst_case_encounters=prepared['worst_case_encounters'],
            planned_sequences=prepared['planned_sequences'],unsupported=UNSUPPORTED)
        if len(canonical(output).encode())>1048576:fail('$.limit','smaller preparation page <=1 MiB')
        return output
    if action=='component.search.job.submit':
        from .component_search_jobs import submit
        return submit(db,p,command_id)
    if action=='encounter.specification':
        shape(p,('section',))
        from .encounter_schema import schema,ENGINE,MILESTONE,LIMITS
        from .encounters import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','plan')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/TEAM_ENCOUNTERS.md')
    if action=='encounter.prepare':
        shape(p,('plan','offset','limit'),('plan',))
        from .encounters import prepare,UNSUPPORTED
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,4,'$.offset',True);number(limit,1,4,'$.limit',True)
        rows,work,worst=prepare(p['plan'])
        out=dict(engine='encounter-1',conservative_work=work,worst_case_encounters=worst,sequence_trials=p['plan']['trials']*len(rows),total_cases=len(rows),offset=offset,cases=[dict(label=c['label'],teams=c['data']['teams'],phases=c['data']['phases'],receipts=c['receipts']) for c in rows[offset:offset+limit]],unsupported=UNSUPPORTED,executed_trials=0)
        if len(canonical(out).encode())>1048576:fail('$.limit','smaller preparation receipt page <=1 MiB')
        return out
    if action=='encounter.job.submit':
        from .encounter_jobs import submit
        return submit(db,p,command_id)
    if action=='shared.burning.specification':
        shape(p,('section',))
        from .shared_burning_schema import schema,ENGINE,MILESTONE,LIMITS
        from .shared_burning import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','script')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/SHARED_BURNING.md')
    if action=='shared.burning.resolve':
        from .shared_burning import resolve_script
        return resolve_script(p)
    if action=='shared.burning.job.submit':
        from .shared_burning_jobs import submit
        return submit(db,p,command_id)
    if action=='shared.status.specification':
        shape(p,('section',))
        from .shared_status_schema import schema,ENGINE,MILESTONE,LIMITS
        from .shared_status import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','script')),limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/SHARED_STATUS.md')
    if action=='shared.status.resolve':
        from .shared_status import resolve_script
        return resolve_script(p)
    if action=='shared.status.job.submit':
        from .shared_status_jobs import submit
        return submit(db,p,command_id)
    if action in ('implants.specification','body.interface.specification'):
        shape(p,('section',))
        from .implant_schema import schema,ENGINE,MILESTONE,LIMITS
        from .body_interface import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','construct' if action=='implants.specification' else 'script')),
            limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/BODY_INTERFACE.md')
    if action=='implants.construct':
        from .implants import evaluate
        return evaluate(p)
    if action=='body.interface.resolve':
        from .body_interface import resolve_script
        return resolve_script(p)
    if action=='body.interface.job.submit':
        from .body_interface_jobs import submit
        return submit(db,p,command_id)
    if action=='machine.combat.specification':
        shape(p,('section',))
        from .machine_combat_schema import schema,ENGINE,MILESTONE,LIMITS
        from .machine_combat import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','script')),limits=LIMITS,
            unsupported=UNSUPPORTED,documentation='docs/MACHINE_COMBAT.md')
    if action=='machine.combat.resolve':
        from .machine_combat import resolve_script
        return resolve_script(p)
    if action=='machine.combat.job.submit':
        from .machine_jobs import submit
        return submit(db,p,command_id)
    if action=='technology.combat.specification':
        shape(p,('section',))
        from .technology_combat_schema import schema,ENGINE,MILESTONE,LIMITS
        from .technology_combat import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(p.get('section','script')),
                    limits=LIMITS,unsupported=UNSUPPORTED,documentation='docs/TECHNOLOGY_COMBAT.md')
    if action=='technology.combat.resolve':
        from .technology_combat import resolve_script
        return resolve_script(p)
    if action=='technology.combat.job.submit':
        from .technology_combat_jobs import submit
        return submit(db,p,command_id)
    if action=='runtime.status':
        shape(p,())
        from .runtime_diagnostics import report
        return report(db)
    if action=='machine.specification':
        shape(p,())
        from .machine_construction import schema,ENGINE,LIMITS,UNSUPPORTED,SOURCE
        return dict(engine=ENGINE,schema=schema(),limits=LIMITS,source=SOURCE,unsupported=UNSUPPORTED,
                    queued=False,documentation='docs/MACHINE_CONSTRUCTION.md')
    if action=='machine.evaluate':
        from .machine_construction import evaluate
        return evaluate(p)
    if action=='machine.structure_check':
        shape(p,('construction','kind','roll','override','rounding'),('construction','kind','roll','override','rounding'))
        if type(p['override']) is not bool:fail('$.override','Boolean limiter override')
        from .machine_construction import evaluate,structure_check
        return structure_check(evaluate(p['construction']),p['kind'],p['roll'],p['override'],p['rounding'])
    if action=='technology.specification':
        shape(p,('section',))
        from .technology_research import schema as technology_schema,SHAPES,ARMOR,control,ENGINE as TECH_ENGINE,MILESTONE as TECH_MILESTONE,BOUNDARIES,LIMITS as TECH_LIMITS
        return dict(engine=TECH_ENGINE,milestone=TECH_MILESTONE,schema=technology_schema(p.get('section','case')),
            shapes=deepcopy(SHAPES),armor=deepcopy(ARMOR),experimental_control=control(),limits=dict(TECH_LIMITS),
            unsupported=list(BOUNDARIES),documentation='docs/TECHNOLOGY_M3B.md')
    if action in ('technology.construct','technology.matrix'):
        from .technology_research import compile_case,matrix_page
        return (compile_case if action=='technology.construct' else matrix_page)(p)
    if action=='powered.specification':
        shape(p,('section',))
        from .powered_schema import schema as powered_schema,ENGINE as POWERED_ENGINE,MILESTONE as POWERED_MILESTONE,LIMITS as POWERED_LIMITS
        from .powered_combat import UNSUPPORTED as POWERED_UNSUPPORTED
        return dict(engine=POWERED_ENGINE,milestone=POWERED_MILESTONE,schema=powered_schema(p.get('section','script')),
            limits=dict(POWERED_LIMITS),unsupported=list(POWERED_UNSUPPORTED),documentation='docs/POWERED_M3.md')
    if action=='powered.resolve':
        from .powered_combat import resolve_script
        return resolve_script(p)
    if action=='powered.job.submit':
        from .powered_jobs import submit as powered_submit
        return powered_submit(db,p,command_id)
    if action=='character.specification':
        shape(p,('section',))
        from .character_schema import schema as character_schema,ENGINE as CHARACTER_ENGINE,MILESTONE
        from .character_rules import default_policy,RACES,UNSUPPORTED as CHARACTER_UNSUPPORTED,LIMITS as CHARACTER_LIMITS
        return dict(engine=CHARACTER_ENGINE,milestone=MILESTONE,schema=character_schema(p.get('section','construct')),
            races=deepcopy(RACES),default_experimental_policy=default_policy(),limits=dict(CHARACTER_LIMITS),
            unsupported=list(CHARACTER_UNSUPPORTED),documentation='docs/CHARACTER_M2.md')
    if action in ('character.construct','actions.evaluate'):
        from .character_rules import report
        return report(p,action)
    if action=='engineering.specification':
        shape(p,())
        from .engineering_schema import schema,ENGINE,VERSION as MILESTONE,LIMITS
        from .engineering import UNSUPPORTED
        return dict(engine=ENGINE,milestone=MILESTONE,schema=schema(),limits=dict(LIMITS),
            modes=['numerical'],queued=False,unsupported=list(UNSUPPORTED),documentation='docs/ENGINEERING_M1.md')
    if action=='engineering.evaluate':
        from .engineering import evaluate
        return evaluate(p)
    if action in ('capabilities','specification','expression.operations'):
        shape(p,('section',) if action=='specification' else ())
        if action=='specification':
            if 'section' in p:
                from .research_schema import schema
                return dict(schema=schema(p['section']))
            return specification()
        if action=='expression.operations':return dict(language=LANGUAGE,operations={k:list(v) for k,v in ARITY.items()},
            special_operations=['marginal:{value,bands:[[end,rate],...,[null,rate]]}','curve:{value,points:[[x,y],...]}','lookup:{value,points,default}'],
            max_depth=MAX_DEPTH,max_nodes=MAX_NODES,max_steps=MAX_STEPS,rounding='round: ties-to-even; floor,ceil,trunc explicit')
        worker=db.execute('SELECT engine_version FROM worker_runtime WHERE id=1').fetchone()
        return dict(adapter_version=VERSION,engine='research-1',worker_online=store.online(db),worker_version=worker[0] if worker else None,
            actions=list(ACTIONS),status='experimental',discovery_refresh_required=False,source_execution=False)
    if action=='ruleset.create':
        shape(p,('ruleset',));r=deepcopy(p.get('ruleset',default_ruleset()));return dict(ruleset_id=put(db,r),ruleset=r)
    if action in ('ruleset.validate','build.construct'):
        shape(p,('ruleset','ruleset_id','build','level') if action=='build.construct' else ('ruleset','ruleset_id'),('build','level') if action=='build.construct' else ())
        r=snapshot(db,p);report=validate_ruleset(r)
        if action=='ruleset.validate':return report
        number(p['level'],1,100,'$.level',True);return dict(build=construct(p['build'],p['level'],r))
    if action in ('ruleset.clone','ruleset.patch'):
        shape(p,('ruleset_id','name') if action=='ruleset.clone' else ('ruleset_id','changes'),('ruleset_id','name') if action=='ruleset.clone' else ('ruleset_id','changes'))
        r=get(db,p['ruleset_id'])
        if action=='ruleset.clone':r['name']=p['name']
        else:r=patch(r,p['changes'])
        return dict(ruleset_id=put(db,r,p['ruleset_id']),parent=p['ruleset_id'],ruleset=r)
    if action in ('ruleset.get','ruleset.export'):
        shape(p,('ruleset_id',),('ruleset_id',));r=get(db,p['ruleset_id'])
        return dict(ruleset_id=p['ruleset_id'],**({'ruleset':r} if action=='ruleset.get' else {'config_json':canonical(r)}))
    if action=='ruleset.import':
        shape(p,('config_json',),('config_json',))
        if not isinstance(p['config_json'],str) or len(p['config_json'])>200000:fail('$.config_json','bounded JSON string')
        try:r=json.loads(p['config_json'])
        except (ValueError,RecursionError):fail('$.config_json','valid JSON')
        return dict(ruleset_id=put(db,r))
    if action=='ruleset.compare':
        shape(p,('left','right'),('left','right'));a,b=get(db,p['left']),get(db,p['right'])
        changes=[]
        def walk(x,y,path):
            if isinstance(x,dict) and isinstance(y,dict):
                for k in sorted(set(x)|set(y)):
                    if k not in x:changes.append(dict(path=path+[k],before=None,after=y[k]))
                    elif k not in y:changes.append(dict(path=path+[k],before=x[k],after=None))
                    else:walk(x[k],y[k],path+[k])
            elif x!=y:changes.append(dict(path=path,before=x,after=y))
        walk(a,b,[]);return dict(changes=changes)
    if action=='ruleset.history':
        shape(p,('offset','limit'));limit=p.get('limit',20);offset=p.get('offset',0)
        number(limit,1,100,'$.limit',True);number(offset,0,1000000,'$.offset',True)
        rows=db.execute('SELECT hash,parent,created FROM research_rulesets ORDER BY created,hash LIMIT ? OFFSET ?',(limit,offset)).fetchall()
        return dict(history=[dict(x) for x in rows])
    if action.startswith('checkpoint.'):
        allowed={'checkpoint.set':('name','ruleset_id','expected_revision','tags'),'checkpoint.restore':('name','revision','expected_revision'),
            'checkpoint.get':('name',),'checkpoint.history':('name',)}[action];shape(p,allowed,allowed)
        from .research_rules import text
        text(p['name'],'$.name')
        rows=db.execute('SELECT revision,hash,tags FROM research_checkpoints WHERE name=? ORDER BY revision',(p['name'],)).fetchall()
        if action=='checkpoint.history':return dict(history=[dict(x) for x in rows])
        if action=='checkpoint.get':
            if not rows:fail('$.name','existing checkpoint')
            return dict(checkpoint=dict(rows[-1]))
        current=rows[-1]['revision'] if rows else 0
        if p['expected_revision']!=current:fail('$.expected_revision',f'current revision {current}; re-read before writing')
        if action=='checkpoint.restore':
            old=next((x for x in rows if x['revision']==p['revision']),None)
            if old is None:fail('$.revision','existing historical revision')
            h,tags=old['hash'],old['tags']
        else:
            get(db,p['ruleset_id']);h=p['ruleset_id']
            if not isinstance(p['tags'],list) or len(p['tags'])>16 or any(not isinstance(x,str) or len(x)>80 for x in p['tags']):fail('$.tags','<=16 short strings')
            tags=canonical(p['tags'])
        db.execute('INSERT INTO research_checkpoints VALUES (?,?,?,?)',(p['name'],current+1,h,tags))
        return dict(name=p['name'],revision=current+1,ruleset_id=h)
    if action=='job.submit':
        plan,variants,total=submit_preflight(db,p)
        for v in variants:put(db,v['ruleset'])
        cap=db.execute('SELECT version FROM worker_capabilities WHERE id=1').fetchone()
        if not store.online(db) or not cap or cap[0]!='research-1':fail('$.worker','online research-1 worker; install/restart validated Upgrade 4.0')
        existing=db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone()
        if existing:fail('$.experiment_id','unused UUID')
        counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
        if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','available bounded queue/storage capacity')
        from .training_batch import source_provenance
        spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],plan=plan,seed=plan['seed'],trials=total)
        db.execute("INSERT INTO jobs (id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
        return dict(job_id=command_id,state='queued',planned_encounters=total,planned_batches=(total+15)//16)
    if action in ('job.status','job.cancel','job.resume','job.results','job.compare'):
        allowed=('job_id','view','offset','limit') if action=='job.results' else ('job_id','baseline_id') if action=='job.compare' else ('job_id',)
        shape(p,allowed,('job_id','baseline_id') if action=='job.compare' else ('job_id',));str(UUID(p['job_id']))
        job=db.execute('SELECT * FROM jobs WHERE id=?',(p['job_id'],)).fetchone()
        if not job:fail('$.job_id','existing experiment UUID')
        if action in ('job.cancel','job.resume'):
            if json.loads(job['spec']).get('experiment_type') not in (TYPE,'powered_job_v1','technology_job_v1','machine_job_v1','interface_job_v1','shared_status_job_v1','shared_burning_job_v1','encounter_job_v1','component_search_job_v1','hp_spatial_job_v1','hp_area_job_v1','hp_launcher_job_v1','hp_barrier_job_v1','hp_projection_job_v1','hp_interception_job_v1','hp_collimation_job_v1','hp_hostile_job_v1','hp_projector_job_v1','hp_hardlight_job_v1','hp_defense_job_v1','hp_environment_job_v1','hp_scenario_job_v1','hp_tactics_job_v1','hp_awareness_job_v1','hp_planning_job_v1','hp_sensors_job_v1','hp_countersensors_job_v1','hp_links_job_v1','hp_team_job_v1','hp_mission_job_v1'):fail('$.job_id','research, powered, technology or machine job')
            if action=='job.cancel':db.execute("UPDATE jobs SET state='cancelled' WHERE id=? AND state IN ('queued','running')",(p['job_id'],))
            else:
                counts=db.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]
                if counts>=store.MAX_PENDING:fail('$.queue','available queue capacity')
                if job['state'] not in ('cancelled','failed'):fail('$.job.state','cancelled/failed for resume')
                from .training_batch import source_provenance
                if json.loads(job['spec'])['engine_version']!=VERSION or json.loads(job['spec']).get('engine_source_sha256')!=source_provenance()['engine_source_sha256']:fail('$.engine_version','same version for resume; replay snapshot as new job after engine upgrades')
                if json.loads(job['spec']).get('experiment_type')=='powered_job_v1':
                    from .powered_jobs import require_worker
                    require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='technology_job_v1':
                    from .technology_combat_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']))
                    require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_mission_job_v1':
                    from .hp_mission_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_team_job_v1':
                    from .hp_team_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_links_job_v1':
                    from .hp_links_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_countersensors_job_v1':
                    from .hp_countersensors_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_sensors_job_v1':
                    from .hp_sensors_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_planning_job_v1':
                    from .hp_planning_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_awareness_job_v1':
                    from .hp_awareness_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_tactics_job_v1':
                    from .hp_tactics_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_scenario_job_v1':
                    from .hp_scenario_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_environment_job_v1':
                    from .hp_environment_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_environment_job_v1':
                    from .hp_environment_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_defense_job_v1':
                    from .hp_defense_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_hardlight_job_v1':
                    from .hp_hardlight_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_projector_job_v1':
                    from .hp_projector_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_hostile_job_v1':
                    from .hp_hostile_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_collimation_job_v1':
                    from .hp_collimation_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_interception_job_v1':
                    from .hp_interception_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_projection_job_v1':
                    from .hp_projection_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_barrier_job_v1':
                    from .hp_barrier_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_launcher_job_v1':
                    from .hp_launcher_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_area_job_v1':
                    from .hp_area_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='hp_spatial_job_v1':
                    from .hp_spatial_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='component_search_job_v1':
                    from .component_search_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='encounter_job_v1':
                    from .encounter_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)

                if json.loads(job['spec']).get('experiment_type')=='shared_burning_job_v1':
                    from .shared_burning_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)

                if json.loads(job['spec']).get('experiment_type')=='shared_status_job_v1':
                    from .shared_status_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)

                if json.loads(job['spec']).get('experiment_type')=='interface_job_v1':
                    from .body_interface_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                if json.loads(job['spec']).get('experiment_type')=='machine_job_v1':
                    from .machine_jobs import require_worker,validate_snapshot
                    validate_snapshot(json.loads(job['spec']));require_worker(db)
                db.execute("UPDATE jobs SET state='queued',error=NULL WHERE id=?",(p['job_id'],))
            job=db.execute('SELECT * FROM jobs WHERE id=?',(p['job_id'],)).fetchone()
        output=dict(job_id=p['job_id'],state=job['state'],completed_encounters=job['progress'],worker_online=store.online(db),error=job['error'])
        if json.loads(job['spec']).get('experiment_type')=='hp_mission_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='mission_sequences')
        if json.loads(job['spec']).get('experiment_type')=='hp_team_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='team_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_links_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='link_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_countersensors_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='countersensor_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_sensors_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='sensor_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_planning_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='planning_encounters')

        if json.loads(job['spec']).get('experiment_type')=='hp_awareness_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='awareness_encounters')

        if json.loads(job['spec']).get('experiment_type')=='hp_tactics_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='tactics_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_scenario_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='scenario_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_environment_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='environment_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_defense_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='defense_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_hardlight_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='hardlight_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_projector_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='projector_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_hostile_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='hostile_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_collimation_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='collimation_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_interception_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='interception_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_projection_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='projection_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_barrier_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='barrier_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_launcher_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='launcher_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_area_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='area_encounters')
        if json.loads(job['spec']).get('experiment_type')=='hp_spatial_job_v1':
            output.update(completed_sequences=job['progress'],progress_unit='spatial_encounters')
        if json.loads(job['spec']).get('experiment_type')=='component_search_job_v1':
            output.pop('completed_encounters',None);output.update(completed_sequences=job['progress'],progress_unit='sequence_evaluations')
        if json.loads(job['spec']).get('experiment_type')=='encounter_job_v1':
            output.pop('completed_encounters',None);output.update(completed_sequences=job['progress'],progress_unit='sequence_trials')
        if action in ('job.status','job.cancel','job.resume'):return output
        if not job['result']:return output
        result=json.loads(job['result'])
        if json.loads(job['spec']).get('experiment_type')=='hp_mission_job_v1':
            if action=='job.compare':fail('$.action','within-case mission intervals; explicit study required across modes')
            from .hp_mission_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_team_job_v1':
            if action=='job.compare':fail('$.action','within-case team intervals; explicit study required across modes')
            from .hp_team_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_links_job_v1':
            if action=='job.compare':fail('$.action','within-case link intervals; explicit study required across modes')
            from .hp_links_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_countersensors_job_v1':
            if action=='job.compare':fail('$.action','within-case countersensor intervals; explicit study required across modes')
            from .hp_countersensors_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_sensors_job_v1':
            if action=='job.compare':fail('$.action','within-case sensor contact intervals; explicit study required across modes')
            from .hp_sensors_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_planning_job_v1':
            if action=='job.compare':fail('$.action','within-case geometric planning intervals; explicit study required across modes')
            from .hp_planning_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_awareness_job_v1':
            if action=='job.compare':fail('$.action','within-case awareness intervals; explicit study required across modes')
            from .hp_awareness_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_tactics_job_v1':
            if action=='job.compare':fail('$.action','within-case reactive tactics intervals; explicit study required across modes')
            from .hp_tactics_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_scenario_job_v1':
            if action=='job.compare':fail('$.action','within-case scenario intervals; explicit study required across modes')
            from .hp_scenario_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_environment_job_v1':
            if action=='job.compare':fail('$.action','within-case environmental intervals; explicit study required across modes')
            from .hp_environment_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_defense_job_v1':
            if action=='job.compare':fail('$.action','within-case combined-defense intervals; explicit study required across modes')
            from .hp_defense_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_hardlight_job_v1':
            if action=='job.compare':fail('$.action','within-case Hardlight intervals; explicit study required for cross-mode comparison')
            from .hp_hardlight_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_projector_job_v1':
            if action=='job.compare':fail('$.action','within-case hostile-anchor intervals; cross-mode comparison requires an explicit study')
            from .hp_projector_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_hostile_job_v1':
            if action=='job.compare':fail('$.action','within-case hostile-anchor intervals; cross-mode comparison requires an explicit study')
            from .hp_hostile_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_collimation_job_v1':
            if action=='job.compare':fail('$.action','within-case Collimated wall intervals; cross-mode comparison requires an explicit study')
            from .hp_collimation_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_interception_job_v1':
            if action=='job.compare':fail('$.action','within-case typed interception intervals; cross-mode comparison requires an explicit study')
            from .hp_interception_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_projection_job_v1':
            if action=='job.compare':fail('$.action','within-case projected-field intervals; cross-mode comparison requires an explicit study')
            from .hp_projection_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_barrier_job_v1':
            if action=='job.compare':fail('$.action','within-case self-barrier intervals; cross-mode comparison requires an explicit study')
            from .hp_barrier_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_launcher_job_v1':
            if action=='job.compare':fail('$.action','within-case paired launcher intervals; cross-mode comparison requires an explicit study')
            from .hp_launcher_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_area_job_v1':
            if action=='job.compare':fail('$.action','within-case paired spatial intervals; cross-mode comparison requires an explicit study')
            from .hp_area_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='hp_spatial_job_v1':
            if action=='job.compare':fail('$.action','within-case paired spatial intervals; cross-mode comparison requires an explicit study')
            from .hp_spatial_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='component_search_job_v1':
            if action=='job.compare':fail('$.action','use source-pinned training/holdout selection; cross-study comparison unsupported')
            from .component_search_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='encounter_job_v1':
            if action=='job.compare':fail('$.action','within-case paired team intervals; cross-study comparison unsupported')
            from .encounter_jobs import results
            return results(output,result,p)

        if json.loads(job['spec']).get('experiment_type')=='shared_burning_job_v1':
            if action=='job.compare':fail('$.action','within-case paired intervals; separate ongoing-body comparison unsupported')
            from .shared_burning_jobs import results
            return results(output,result,p)

        if json.loads(job['spec']).get('experiment_type')=='shared_status_job_v1':
            if action=='job.compare':fail('$.action','within-case paired intervals; separate shared-status comparison unsupported')
            from .shared_status_jobs import results
            return results(output,result,p)

        if json.loads(job['spec']).get('experiment_type')=='interface_job_v1':
            if action=='job.compare':fail('$.action','within-case paired body-interface intervals; separate comparison unsupported')
            from .body_interface_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='machine_job_v1':
            if action=='job.compare':fail('$.action','machine studies expose within-case paired intervals; separate comparison unsupported')
            from .machine_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='technology_job_v1':
            if action=='job.compare':fail('$.action','within-case paired intervals; separate technology job.compare unsupported')
            from .technology_combat_jobs import results
            return results(output,result,p)
        if json.loads(job['spec']).get('experiment_type')=='powered_job_v1':
            if action=='job.compare':fail('$.action','powered studies report within-case paired intervals; separate job.compare is not supported')
            from .powered_jobs import results as powered_results
            return powered_results(output,result,p)
        if action=='job.compare':
            baseline=db.execute('SELECT result,spec FROM jobs WHERE id=?',(p['baseline_id'],)).fetchone()
            if not baseline or not baseline['result']:fail('$.baseline_id','completed baseline')
            base=json.loads(baseline['result']);deltas=[]
            # Explicitly disclose policy differences instead of treating unlike rosters as a matched comparison.
            for g in result['ladders']:
                bg=next((x for x in base['ladders'] if x['level']==g['level'] and x['phase']==g['phase'] and x['variant']=='baseline'),None)
                if bg is None:continue
                for b in g['ladder']:
                    old=next((x for x in bg['ladder'] if x['name']==b['name']),None)
                    if old:deltas.append(dict(variant=g['variant'],level=g['level'],name=b['name'],delta_pp=100*(b['universal_win_rate']-old['universal_win_rate'])))
            return dict(deltas=deltas,matched_roster=base['plan'].get('builds')==result['plan'].get('builds'),matched_seed=base['plan']['seed']==result['plan']['seed'],
                uncertainty='No paired delta interval asserted across separate jobs; inspect per-job intervals')
        view=p.get('view','summary');limit=p.get('limit',10);offset=p.get('offset',0)
        number(limit,1,100,'$.limit',True);number(offset,0,1000000,'$.offset',True)
        if view=='summary':return dict(**output,simulation_sha256=result['simulation_sha256'],ladders=result['ladders'],
            recommendations=result.get('recommendations',[]),consistency_valid=all(x['totals_valid'] for x in result['consistency_checks']),optimization=result['optimization'],objective_scores=result['objective_scores'],limitations=result['limitations'])
        if view in ('builds','matchups'):return dict(**output,items=result[view][offset:offset+limit],total=len(result[view]))
        if view=='full':return dict(**output,result=result)
        fail('$.view','summary/builds/matchups/full')
    fail('$.action','documented action')
