"""Schema-2 streaming diagnostics, independent seed-cluster intervals and provenance."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

from .duel_batch import simulate as batch, Moments
from .magic_batch import MagicAggregate, BoundedMoments
from .elemental_engine import encounter
from .elemental_schema import validate
from .elemental_status import ELEMENTS
from .engine import canonical

RULESET = "physical-magical-2026-11-19/elemental-2/conditional"
MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "docs/elemental-canon-manifest.json").read_text(encoding="utf-8"))


class ElementalAggregate(MagicAggregate):
    def __init__(self):
        super().__init__()
        self.elements = [{e: {"final": Counter(), "peak": Counter(), "peak_moment": Moments()} for e in ELEMENTS} for _ in range(2)]
        for resource in self.resources:
            for key in ("remaining_leywell_mp", "leywell_mp_consumed", "ar_peak_reduction"):
                resource[key] = Moments()
        self.outcome_ci = {o: BoundedMoments() for o in ("victory", "draw", "timeout", "unresolved")}
        self.outcome_pairs = {o: BoundedMoments() for o in self.outcome_ci}
        self.previous = None

    def add(self, result):
        super().add(result)
        for o in self.outcome_ci:
            self.outcome_ci[o].add(int(result["outcome"] == o))
        if self.previous is None:
            self.previous = result["outcome"]
        else:
            for o in self.outcome_pairs:
                self.outcome_pairs[o].add((int(result["outcome"] == o)+int(self.previous == o))/2)
            self.previous = None

    def result(self, matchup):
        output = super().result(matchup)
        for i, c in enumerate(output["combatants"]):
            c["metric_means"] = {key: value/output["encounters"] for key, value in self.metrics[i].items()}
            c["loss_rate_all_encounters"] = output["combatants"][1-i]["wins"]/output["encounters"]
            turns = self.metrics[i]["water_active_turns"]
            c["mr_erosion"] = {"mean_rating_reduction_per_active_water_turn": self.metrics[i]["mr_reduction_turn_total"]/turns if turns else 0,
                               "turns_at_15_percent":self.metrics[i]["water_erosion_15_turns"],
                               "turns_at_30_percent":self.metrics[i]["water_erosion_30_turns"]}
            c["armor_corrosion"] = {"mean_peak_ar_lost":self.resources[i]["ar_peak_reduction"].total/output["encounters"],
                                     "total_ar_reduction_over_turns":self.metrics[i]["ar_reduction_turn_total"]}
        output["outcome_uncertainty"] = {o: moment.result() for o, moment in (self.outcome_pairs if matchup["swap_sides"] else self.outcome_ci).items()}
        return output


def simulate(spec, checkpoint):
    names = [m["name"] for m in spec["matchups"]]
    pairs = [(i, names.index(m.get("control", names[0]))) for i, m in enumerate(spec["matchups"])
             if m.get("control", names[0]) != m["name"]]
    result = batch(spec, checkpoint, validator=validate, encounter_function=encounter,
                   aggregate_class=ElementalAggregate, ruleset=RULESET, model=spec["experiment_type"], moment_class=BoundedMoments,
                   comparison_pairs=pairs)
    if result is None:
        return None
    result["canon_commit"] = MANIFEST["commit"]
    result["paired_comparisons"] = result.pop("comparisons_to_first_matchup")
    result["provenance"].update(engine_version="0.4.0", output_schema=3, canon=MANIFEST,
        rules_status="CONDITIONAL ELEMENTAL EXPERIMENT; explicit numerical and timing policies are not canon approvals",
        elemental_policies=[{"name": m["name"], "policies": m["elemental_policies"]} for m in result["resolved_configuration"]["matchups"]],
        build_scope="Declared effective sheets. SP, wealth and full equipment parity are NOT verified.",
        source_attribution="Pool traces attribute received magnitude to sources; inflicted injury totals are credited to the sole opponent in these two-combatant encounters.")
    simulation = {k: v for k, v in result.items() if k not in ("provenance", "performance", "simulation_sha256")}
    result["simulation_sha256"] = sha256(canonical(simulation).encode()).hexdigest()
    return result
