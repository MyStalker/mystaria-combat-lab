"""Bounded physical HP experiments using the existing semantic RNG and CI tools."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import time

from . import VERSION
from .duel_batch import Moments, wilson
from .duel_random import EventRolls, SAMPLER
from .engine import canonical
from .hp_d20_v2_rules import RULESET, coordination_eligible, mitigate, probabilities, raw_damage, resolve
from .hp_d20_v2_schema import TYPES, validate

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT/"docs/hp-d20-2-canon-manifest.json").read_text(encoding="utf-8"))


def source_provenance():
    """Read source refs only; never spawn a child inside the protected worker."""
    git = ROOT/".git"
    commit = None
    try:
        if git.is_file():
            git = (ROOT/git.read_text().strip().removeprefix("gitdir: ")).resolve()
        head = (git/"HEAD").read_text().strip()
        if head.startswith("ref: "):
            ref = head[5:]
            if (git/ref).is_file():
                commit = (git/ref).read_text().strip()
            else:
                commit = next((line.split()[0] for line in (git/"packed-refs").read_text().splitlines()
                               if line.endswith(" "+ref)), None)
        else:
            commit = head
    except (OSError, StopIteration):
        pass
    if commit and (len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit)):
        commit = None
    sources = sorted((ROOT/"combat_lab").rglob("*.py"))
    digest = sha256(b"".join(str(p.relative_to(ROOT)).replace("\\", "/").encode()+b"\0"+
                            p.read_bytes().replace(b"\r\n", b"\n") for p in sources)).hexdigest()
    return dict(source_commit=commit,
        source_commit_scope="checkout ref, possibly with local edits; source SHA256 identifies executed code",
        engine_source_sha256=digest, engine_source_base_commit=MANIFEST["engine_base_commit"])


def distribution(hist):
    n = sum(hist.values())
    return dict(count=n, mean=sum(k*v for k, v in hist.items())/n if n else None,
                histogram={str(k): hist[k] for k in sorted(hist)})


def analysis(attacker, defender):
    raw = raw_damage(attacker["mode"], attacker["attributes"], attacker["temporary_raw_damage_bonus"])
    ap, armor = attacker["fixed_ap"], defender["armor"]
    normal = mitigate(raw, ap, armor)
    chances = probabilities(attacker["attack"]["total"], defender["evasion"]["total"])
    hist = Counter()
    hist[0] += chances['miss']
    hist[normal] += chances['normal_hit']
    hist[2*normal] += chances['critical_success']
    hp = defender["max_hp"]
    return dict(raw_damage=raw, fixed_ap=ap, applicable_armor=armor,
        effective_armor=max(0, armor-ap), normal_landed_hp_damage=normal,
        critical_landed_hp_damage=2*normal, target_max_hp=hp,
        normal_landed_hits_to_hp_exhaustion=(hp+normal-1)//normal if normal else None,
        all_critical_landed_hits_to_hp_exhaustion=(hp+2*normal-1)//(2*normal) if normal else None,
        probabilities=chances,
        analytic_hp_damage_per_attempt=dict(mean=sum(k*v for k,v in hist.items()),
            probability_mass={str(k): v for k,v in sorted(hist.items())}),
        no_mitigation_chip_damage=True,
        probability_scope="declared base and temporary totals before dynamic Coordination; inspect turn traces")


def active_bonus(fighter, stance):
    cfg = fighter['coordination']
    return cfg['strength'] if (cfg['strategy'] != 'none' and stance != 'none'
                               and coordination_eligible(fighter['attributes'])) else 0


def totals(fighters, stances, actor):
    target = 1-actor
    attack = fighters[actor]['attack']['total']
    evasion = fighters[target]['evasion']['total']
    if stances[actor] == 'attack':
        attack += active_bonus(fighters[actor], stances[actor])
    if stances[target] == 'evasion':
        evasion += active_bonus(fighters[target], stances[target])
    return attack, evasion


def damage_pmf(normal, attack, evasion):
    p = probabilities(attack, evasion)
    pmf = Counter()
    pmf[0] += p['miss']
    pmf[normal] += p['normal_hit']
    pmf[2*normal] += p['critical_success']
    return pmf


def choose_stance(fighters, stances, actor, hp, damages, study):
    cfg = fighters[actor]['coordination']
    eligible = coordination_eligible(fighters[actor]['attributes'])
    if not eligible or cfg['strategy'] == 'none':
        return 'none', eligible, {}
    if cfg['strategy'] != 'adaptive':
        return cfg['strategy'].removeprefix('always_'), eligible, {}
    scores = {}
    for candidate in ('attack','evasion'):
        proposed = list(stances)
        proposed[actor] = candidate
        outgoing = damage_pmf(damages[actor]['normal_landed_hp_damage'],
                              *totals(fighters, proposed, actor))
        incoming = damage_pmf(damages[1-actor]['normal_landed_hp_damage'],
                              *totals(fighters, proposed, 1-actor))
        kill = sum(p for damage,p in outgoing.items() if damage >= hp[1-actor])
        survive = 1 if study else sum(p for damage,p in incoming.items() if damage < hp[actor])
        progress = sum(min(damage,hp[1-actor])*p for damage,p in outgoing.items())/hp[1-actor]
        risk = 0 if study else sum(min(damage,hp[actor])*p for damage,p in incoming.items())/hp[actor]
        # Explicit experimental one-exchange policy; no hidden rolls or future stance oracle.
        scores[candidate] = kill + (1-kill)*survive*.5 + .001*(progress-risk)
    return ('attack' if scores['attack'] >= scores['evasion'] else 'evasion'), eligible, scores


def encounter(matchup, rolls, trial, study, trace, pulse):
    fighters = matchup['resolved']
    hp = [f['max_hp'] for f in fighters]
    stances = [f['coordination']['initial_stance'] if active_bonus(f, f['coordination']['initial_stance'])
               else 'none' for f in fighters]
    metrics = [Counter(),Counter()]
    histograms = [{k:Counter() for k in ('raw_damage','hp_damage_per_attempt','hp_damage_per_landed_hit')}
                  for _ in fighters]
    damages = [analysis(fighters[i],fighters[1-i]) for i in (0,1)]
    swapped = not study and matchup['swap_sides'] and trial%2 == 1
    seats = [1,0] if swapped else [0,1]
    if study:
        order = [0]
    else:
        first_seat = int(matchup['turn_order_policy'] == 'seeded_coin_fixed_test' and rolls.d20(0,0,0)>10)
        order = [seats[first_seat],seats[1-first_seat]]
    events = []
    bound = matchup['max_attempts' if study else 'max_rounds']
    winner, outcome, reason, rounds = None,'timeout','declared_round_limit',0
    # Check the best permitted offensive stance, so dynamic bonuses cannot cause a false draw.
    if not study and all(damages[i]['normal_landed_hp_damage'] == 0 or
            probabilities(fighters[i]['attack']['total'] +
                (active_bonus(fighters[i],'attack') if fighters[i]['coordination']['strategy'] in
                 ('adaptive','always_attack') else 0),
                fighters[1-i]['evasion']['total'])['hit_including_critical'] == 0 for i in (0,1)):
        outcome, reason, bound = 'draw','analytic_mutual_stalemate',0
    for round_number in range(1,bound+1):
        rounds = round_number
        for actor in order:
            if not pulse():
                return None
            target, seat = 1-actor,seats.index(actor)
            previous = stances[actor]
            stances[actor], eligible, scores = choose_stance(fighters,stances,actor,hp,damages,study)
            attack, evasion = totals(fighters,stances,actor)
            roll = rolls.d20(round_number,seat,1)
            threat = roll == 20 and roll+attack >= 10+evasion
            confirmation = rolls.d20(round_number,seat,2) if threat else None
            result = resolve(roll,attack,evasion,confirmation)
            damage = damages[actor]['critical_landed_hp_damage' if result['critical'] else 'normal_landed_hp_damage'] if result['hit'] else 0
            stats = metrics[actor]
            stats.update(attempts=1,landed_hits=int(result['hit']),
                normal_hits=int(result['hit'] and not result['critical']),
                critical_successes=int(result['critical']),critical_failures=int(result['critical_failure']),
                critical_threats=int(threat),failed_confirmations=int(threat and not result['critical']),
                coordination_switches=int(previous != 'none' and previous != stances[actor]), hp_damage=damage)
            stats['coordination_'+stances[actor]+'_turns'] += 1
            histograms[actor]['raw_damage'][damages[actor]['raw_damage']] += 1
            histograms[actor]['hp_damage_per_attempt'][damage] += 1
            if result['hit']:
                histograms[actor]['hp_damage_per_landed_hit'][damage] += 1
            before = list(hp)
            hp[target] = max(0,hp[target]-damage)
            if trace and len(events)<128:
                events.append(dict(round=round_number,actor=actor,roll=roll,**result,
                    hp_damage=damage,target_remaining_hp=hp[target],hp_before=before,
                    coordination=dict(eligible=eligible,previous_stance=previous,stance=stances[actor],
                        strength=active_bonus(fighters[actor],stances[actor]),scores=scores,
                        defender_stance=stances[target])))
            if hp[target] == 0:
                winner,outcome,reason = actor,'hp_exhaustion','ordinary_hp_exhausted'
                break
        if winner is not None:
            break
    return dict(outcome=outcome,reason=reason,winner=winner,rounds=rounds,
        first_actor=order[0],remaining_hp=hp,metrics=metrics,histograms=histograms,
        **(dict(trace=events,trace_truncated=sum(m['attempts'] for m in metrics)>len(events)) if trace else {}))


class Aggregate:
    def __init__(self):
        self.outcomes, self.reasons = Counter(), Counter()
        self.rounds = Counter()
        self.metrics = [Counter(), Counter()]
        self.histograms = [{k: Counter() for k in ("raw_damage", "hp_damage_per_attempt", "hp_damage_per_landed_hit")}
                           for _ in range(2)]
        self.remaining = [Counter(), Counter()]
        self.endpoints = [{k: Counter() for k in ("attempts", "landed_hits", "rounds")} for _ in range(2)]
        self.wins, self.first, self.traces = [0, 0], [Counter(), Counter()], []
        self.ci = [Moments(), Moments()]

    def add(self, result):
        self.outcomes[result["outcome"]] += 1
        self.reasons[result["reason"]] += 1
        self.rounds[result["rounds"]] += 1
        for i in (0, 1):
            self.metrics[i].update(result["metrics"][i])
            self.remaining[i][result["remaining_hp"][i]] += 1
            for key, hist in result["histograms"][i].items():
                self.histograms[i][key].update(hist)
            key = "starts_first" if result["first_actor"] == i else "starts_second"
            self.first[i][key] += 1
            if result["winner"] == i:
                self.wins[i] += 1
                self.first[i][key+"_wins"] += 1
                for metric in ("attempts", "landed_hits"):
                    self.endpoints[i][metric][result["metrics"][i][metric]] += 1
                self.endpoints[i]["rounds"][result["rounds"]] += 1
        if "trace" in result:
            self.traces.append({k:result[k] for k in ("trace", "trace_truncated", "winner", "rounds")})

    def result(self, matchup, study, paired):
        n = sum(self.outcomes.values())
        combatants = []
        for i, fighter in enumerate(matchup["resolved"]):
            combatants.append(dict(name=fighter["name"], wins=self.wins[i], losses=self.wins[1-i],
                win_rate_all_trials=self.wins[i]/n,
                uncertainty=self.ci[i].result(),
                win_rate_wilson95=None if paired else wilson(self.wins[i], n),
                metrics={key:self.metrics[i][key] for key in
                    ("attempts","landed_hits","normal_hits","critical_successes","critical_failures","hp_damage","critical_threats","failed_confirmations",
                     "coordination_attack_turns","coordination_evasion_turns","coordination_none_turns","coordination_switches")},
                sampled_damage={key:distribution(hist) for key,hist in self.histograms[i].items()},
                remaining_hp=distribution(self.remaining[i]), first_actor_counts=dict(self.first[i]),
                to_opponent_hp_exhaustion={key:distribution(hist) for key,hist in self.endpoints[i].items()}))
        return dict(name=matchup["name"], trials=n,
            outcomes=dict(hp_exhaustion=self.outcomes["hp_exhaustion"], combatant_0_win=self.wins[0],
                combatant_1_win=self.wins[1], draw=self.outcomes["draw"],
                timeout=self.outcomes["timeout"], unsupported=0),
            outcome_count_note="hp_exhaustion equals the sum of wins; it is not an additional disjoint outcome",
            termination_reasons=dict(self.reasons), rounds_all_outcomes=distribution(self.rounds),
            analytic=[analysis(matchup["resolved"][i], matchup["resolved"][1-i]) for i in ([0] if study else [0,1])],
            combatants=combatants, traces=self.traces)


def simulate(spec, checkpoint):
    raw, config = validate(spec)
    study = config["experiment_type"] == TYPES[0]
    paired = not study and config["matchups"][0]["swap_sides"]
    aggregates = [Aggregate() for _ in config["matchups"]]
    comparisons = [Moments() for _ in aggregates[1:]]
    previous = None
    completed, waiting = 0, 0.0
    started = last = time.monotonic()

    def pulse(force=False):
        nonlocal last, waiting
        if force or time.monotonic()-last >= .1:
            before = time.monotonic()
            ok = checkpoint(completed)
            waiting += time.monotonic()-before
            last = time.monotonic()
            return ok
        return True

    if not pulse(True):
        return None
    for trial in range(config["trials"]):
        scores = []
        for j, matchup in enumerate(config["matchups"]):
            sample = trial//2 if paired else trial
            result = encounter(matchup, EventRolls(config["seed"], sample), trial, study,
                               trial < config["trace_trials"], pulse)
            if result is None:
                return None
            aggregates[j].add(result)
            scores.append([int(result["winner"] == i) for i in (0,1)])
            completed += 1
        if not paired or trial % 2:
            for j, score in enumerate(scores):
                for i in (0,1):
                    aggregates[j].ci[i].add((score[i]+previous[j][i])/2 if paired else score[i])
            for j, moment in enumerate(comparisons, 1):
                delta = scores[j][0]-scores[0][0]
                moment.add((delta+previous[j][0]-previous[0][0])/2 if paired else delta)
        previous = scores
        if not pulse():
            return None
    if not pulse(True):
        return None
    outputs = [a.result(m, study, paired) for a,m in zip(aggregates,config["matchups"])]
    comparison = []
    for j, moment in enumerate(comparisons, 1):
        comparison.append(dict(matchup=outputs[j]["name"], control=outputs[0]["name"],
            measure="attacker_hp_exhaustion_rate_delta" if study else "combatant_0_win_rate_delta",
            normal_landed_damage_delta=outputs[j]["analytic"][0]["normal_landed_hp_damage"]-outputs[0]["analytic"][0]["normal_landed_hp_damage"],
            hit_probability_delta=outputs[j]["analytic"][0]["probabilities"]["hit_including_critical"]-outputs[0]["analytic"][0]["probabilities"]["hit_including_critical"],
            **moment.result(-1, 1)))
    simulation = dict(input=raw, resolved_configuration=config, ruleset=RULESET,
        sampler=SAMPLER, canon_commit=MANIFEST["commit"], matchups=outputs,
        comparisons_to_first_matchup=comparison)
    elapsed = time.monotonic()-started
    return dict(**simulation, simulation_sha256=sha256(canonical(simulation).encode()).hexdigest(),
        provenance=dict(model=config["experiment_type"], engine_version=VERSION, output_schema=2,
            python=platform.python_version(), canon=MANIFEST, **source_provenance(),
            rules_status="AUTHOR-APPROVED EXPERIMENTAL REPLACEMENT FOUNDATION; operative wound canon preserved",
            scope="Ordinary HP exhaustion only; no death, incapacitation, Shimmer, shields, magic or maneuvers",
            experimental_policies=dict(
                critical="initial natural 20 must land; independent event-2 confirmation with snapshotted attack and defense; no extra action",
                coordination="NOT FINAL CANON; explicit strength 1..4; full Attack OR Evasion; outside permanent cap",
                coordination_timing="eligibility at own turn start; initial stance explicit; replace until next own turn; effective stats fixed fixtures",
                adaptive="one-exchange public-HP kill/survival utility; frozen opponent current stance; scores in traces; Attack wins ties",
                temporary_effects="declared temporary modifiers persist for encounter and both rolls; no scheduled effects or attribute expiry inferred",
                status="confirmed crit multiplier 2 recorded; status delivery remains unsupported by physical HP engine",
                study="stationary one-way repeated attacks; one attempt per two-action turn; no retaliation" if study else None,
                turn_order="explicit fixed test order; paired swaps exchange physical seats and rolls" if not study else None,
                actions="two-action turn with at most one normal offensive attack; other actions unused",
                damage_bonus="explicit flat raw-damage fixture only; no mapping from a named maneuver",
                equipment="declared profile construction and weights; not a validated catalogue or wealth build",
                minimum_stats="existing hard minimum 1; fractional effective attributes retained",
                endpoint_statistics="attempts/landed hits/rounds to exhaustion condition on actual success; timeouts separate",
                unsupported="unknown mechanics reject at submission; never counted as losses")),
        performance=dict(wall_seconds=elapsed, checkpoint_wait_seconds=waiting,
            compute_seconds=max(0,elapsed-waiting), completed_trials=completed))
