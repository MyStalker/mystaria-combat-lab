"""Streaming encounter aggregates, paired uncertainty, bounded optional traces."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import platform
import time

from .duel_engine import encounter, METRICS
from .duel_random import EventRolls, SAMPLER
from .duel_rules import RULESET
from .duel_schema import validate
from .engine import canonical

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "docs/canon-magic/manifest.json").read_text(encoding="utf-8"))


def wilson(wins, total):
    if not total:
        return None
    z, p = 1.959963984540054, wins / total
    center = (p + z*z/(2*total)) / (1 + z*z/total)
    radius = z * sqrt(p*(1-p)/total + z*z/(4*total*total)) / (1 + z*z/total)
    return [max(0, center-radius), min(1, center+radius)]


class Moments:
    def __init__(self):
        self.n, self.total, self.squares = 0, 0.0, 0.0

    def add(self, value):
        self.n += 1
        self.total += value
        self.squares += value * value

    def result(self, low=0, high=1):
        if not self.n:
            return {"clusters": 0, "mean": None, "ci95": None}
        mean = self.total / self.n
        if self.n < 2:
            ci = None
        else:
            variance = max(0, (self.squares - self.total * mean) / (self.n - 1))
            error = 1.959963984540054 * sqrt(variance / self.n)
            ci = [max(low, mean-error), min(high, mean+error)]
        return {"clusters": self.n, "mean": mean, "ci95": ci,
                "method": "normal interval on independent seed-cluster means; descriptive for small samples"}


def quantile(hist, count, position):
    cumulative = 0
    for value, n in sorted(hist.items()):
        cumulative += n
        if cumulative > position:
            return value
    return None


class Aggregate:
    def __init__(self):
        self.outcomes, self.reasons, self.rounds = Counter(), Counter(), Counter()
        self.wins = [0, 0]
        self.metrics = [Counter(), Counter()]
        self.remaining = [Counter(), Counter()]
        self.wounds = [Counter(), Counter()]
        self.shield_losses = [Counter(), Counter()]
        self.mp = [Counter(), Counter()]
        self.first = [Counter(), Counter()]
        self.traces = []
        self.ci = [Moments(), Moments()]

    def add(self, result):
        self.outcomes[result["outcome"]] += 1
        self.reasons[result["reason"]] += 1
        self.rounds[result["rounds"]] += 1
        winner = result["winner"]
        if winner is not None:
            self.wins[winner] += 1
        for i, c in enumerate(result["combatants"]):
            self.metrics[i].update(c["metrics"])
            self.remaining[i][c["remaining_stages"]] += 1
            self.wounds[i][c["injury_stage"]] += 1
            self.shield_losses[i][c["shield_losses"]] += 1
            self.mp[i][c["remaining_mp"]] += 1
            key = "starts_first" if result["first_actor"] == i else "starts_second"
            self.first[i][key] += 1
            if winner == i:
                self.first[i][key + "_wins"] += 1
        if "trace" in result:
            self.traces.append(result)

    def result(self, matchup):
        n = sum(self.outcomes.values())
        half = n // 2
        median = quantile(self.rounds, n, half)
        if n % 2 == 0:
            median = (median + quantile(self.rounds, n, half-1)) / 2
        decisive = sum(self.wins)
        return {"name": matchup["name"], "encounters": n,
                "outcomes": {key: self.outcomes[key] for key in ("victory", "draw", "timeout", "unresolved")},
                "outcome_rates": {key: self.outcomes[key] / n for key in ("victory", "draw", "timeout", "unresolved")},
                "termination_reasons": dict(self.reasons),
                "rounds": {"mean": sum(k*v for k, v in self.rounds.items()) / n, "median": median,
                           "histogram": dict(self.rounds)},
                "combatants": [{"name": c["name"], "wins": self.wins[i], "win_rate_all_encounters": self.wins[i] / n,
                                "win_rate_decisive_only": self.wins[i] / decisive if decisive else None,
                                "uncertainty": self.ci[i].result(),
                                "decisive_win_rate_wilson95": wilson(self.wins[i], decisive) if not matchup["swap_sides"] else None,
                                "metric_totals": dict(self.metrics[i]),
                                "metric_means": {k: self.metrics[i][k] / n for k in METRICS},
                                "remaining_stage_distribution": dict(self.remaining[i]),
                                "injury_stage_distribution": dict(self.wounds[i]),
                                "shield_loss_distribution": dict(self.shield_losses[i]),
                                "remaining_mp_distribution": dict(self.mp[i]),
                                "initiative": dict(self.first[i])} for i, c in enumerate(matchup["combatants"])],
                "traces": self.traces}


def simulate(spec, checkpoint, *, validator=validate, encounter_function=encounter,
             aggregate_class=Aggregate, ruleset=RULESET, model="warrior_duel_v1", moment_class=Moments,
             comparison_pairs=None):
    raw, config = validator(deepcopy(spec))
    started, last = time.monotonic(), time.monotonic()
    waiting = 0.0
    completed = 0
    aggregates = [aggregate_class() for _ in config["matchups"]]
    pairs = comparison_pairs if comparison_pairs is not None else [(j, 0) for j in range(1, len(aggregates))]
    comparisons = [moment_class() for _ in pairs]
    prior = [None] * len(aggregates)
    previous_deltas = [None] * len(comparisons)
    # Check at most 100ms of compute apart, including inside long encounters.
    def pulse(force=False):
        nonlocal last, waiting
        now = time.monotonic()
        if force or now - last >= .1:
            before = time.monotonic()
            ok = checkpoint(completed)
            waiting += time.monotonic() - before
            last = time.monotonic()
            return ok
        return True

    for trial in range(config["trials"]):
        scores = []
        for j, m in enumerate(config["matchups"]):
            sample = trial // 2 if m["swap_sides"] else trial
            result = encounter_function(m, EventRolls(config["seed"], sample), trial, trial < config["trace_trials"], pulse)
            if result is None:
                return None
            aggregates[j].add(result)
            score = [int(result["winner"] == i) for i in (0, 1)]
            scores.append(score[0])
            if m["swap_sides"]:
                if trial % 2 == 0:
                    prior[j] = score
                else:
                    for i in (0, 1):
                        aggregates[j].ci[i].add((score[i] + prior[j][i]) / 2)
            else:
                for i in (0, 1):
                    aggregates[j].ci[i].add(score[i])
            completed += 1
        for j, moment in enumerate(comparisons):
            target, control = pairs[j]
            delta = scores[target] - scores[control]
            paired = config["matchups"][0]["swap_sides"]
            if not paired:
                moment.add(delta)
            elif trial % 2 == 0:
                previous_deltas[j] = delta
            else:
                moment.add((delta + previous_deltas[j]) / 2)
        if not pulse():
            return None
    if not pulse(True):
        return None
    outputs = [a.result(m) for a, m in zip(aggregates,config["matchups"])]
    for output, matchup in zip(outputs,config["matchups"]):
        if "targeting" in matchup:
            output["targeting_policy"] = matchup["targeting"]
            for c, fixture in zip(output["combatants"],matchup["combatants"]):
                zeros = {kind+"_"+metric:0 for kind in ("ordinary","exposed","armor_gap","head_gap")
                         for metric in ("attempts","hits","misses_or_interceptions","wounds")}
                zeros.update(no_legal_opening_attempts=0,power_precision_combinations=0,ar_prevented_stages=0,mr_prevented_stages=0)
                c["targeting"] = {"strategy":fixture["targeting"]["strategy"],
                    "totals":{**zeros,**{k.removeprefix("targeting_"):v for k,v in c["metric_totals"].items() if k.startswith("targeting_")}}}
    simulation = {"input": raw, "resolved_configuration": config,
                  "ruleset": ruleset, "sampler": SAMPLER, "canon_commit": MANIFEST["commit"],
                  "matchups": outputs,
                  "comparisons_to_first_matchup": [
                      {"matchup": config["matchups"][pairs[j][0]]["name"],
                       **({"control": config["matchups"][pairs[j][1]]["name"]} if comparison_pairs is not None else {}),
                       "measure": "combatant_0_all_encounter_win_rate_delta",
                       **moment.result(-1, 1)} for j, moment in enumerate(comparisons)]}
    elapsed = time.monotonic() - started
    return {**simulation, "simulation_sha256": sha256(canonical(simulation).encode()).hexdigest(),
            "provenance": {"model": model, "engine_version": "0.2.1", "output_schema": 1, "python": platform.python_version(),
                           "rules_status": "CONDITIONAL EXPERIMENT; final weapon-form injuries and listed policies are not approved canon",
                           "canon": MANIFEST,
                           "experimental_configuration": [{"name": m["name"], "assumptions": m["assumptions"],
                               "fixture_fields": "movement_tiles; supplied effective sheet attributes/bonuses; armor mobility/support; enchantment cost/activation and slot eligibility"}
                               for m in config["matchups"]],
                           "interpretations": ["collinear open grid; no terrain or rear weak points",
                               "first incoming melee attempt consumes the chosen prepared Parry trigger regardless of outcome",
                               "Parry PP expires at end of next own turn; refresh uses maximum",
                               "no automatic ordinary offhand or reach Pressure; only named supported sources",
                               "remaining initiative ties use a fixed seeded DM coin; side-pairs reverse that tie decision",
                               "initiative uses ordinary Combat Speed; temporary Dash excluded even on round-start refresh",
                               "no auto-draw or forced winner on round limit; missing required procedure yields unresolved",
                               "body contacts only for elemental delivery; shield heat transmission unsupported",
                               "per-weapon effect duration is five own turns under explicit activation timing policy"]},
            "performance": {"wall_seconds": elapsed, "checkpoint_wait_seconds": waiting,
                            "compute_seconds": max(0, elapsed-waiting), "encounters": completed,
                            "encounters_per_wall_second": completed / elapsed,
                            "encounters_per_compute_second": completed / max(.000001, elapsed-waiting)}}
