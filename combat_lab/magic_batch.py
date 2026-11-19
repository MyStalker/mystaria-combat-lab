"""Magic metrics on the existing CRN/seed-cluster Monte Carlo batch runner."""
from collections import Counter
from math import log2, floor, log, sqrt

from .duel_batch import Aggregate, Moments, simulate as batch
from .duel_engine import METRICS
from .magic_engine import MAGIC_METRICS, encounter
from .magic_schema import validate

RULESET = "physical-magical-2026-11-19/magic-1/conditional"


def magnitude_bucket(value):
    # Bounded distribution, avoiding per-float keys across millions of trials.
    return "zero" if value <= 0 else "2^" + str(floor(log2(value)))


class BoundedMoments(Moments):
    def result(self, low=0, high=1):
        result = super().result(low, high)
        result["normal_ci95_diagnostic"] = result["ci95"]
        if self.n:
            # Independent seed-cluster means are bounded, not Bernoulli when
            # side-paired. Hoeffding remains valid at 0/1 with zero variance.
            error = (high-low) * sqrt(log(40) / (2*self.n))
            result["ci95"] = [max(low,result["mean"]-error),min(high,result["mean"]+error)]
        result["method"] = "distribution-free 95% Hoeffding interval on independent bounded seed-cluster means"
        return result


class MagicAggregate(Aggregate):
    def __init__(self):
        super().__init__()
        self.ci = [BoundedMoments(), BoundedMoments()]
        self.elements = [{e: {"final": Counter(), "peak": Counter(), "peak_moment": Moments()}
                          for e in ("fire", "water")} for _ in range(2)]
        self.resources = [{key: Moments() for key in ("mp_consumed", "medium_consumed", "personal_mp", "remaining_medium_units")}
                          for _ in range(2)]
        self.armor = [Counter(), Counter()]

    def add(self, result):
        super().add(result)
        for i, c in enumerate(result["combatants"]):
            for e, state in c["conditions"].items():
                self.elements[i][e]["final"][magnitude_bucket(state["magnitude"])] += 1
                self.elements[i][e]["peak"][magnitude_bucket(state["peak"])] += 1
                self.elements[i][e]["peak_moment"].add(state["peak"])
            for key in self.resources[i]:
                self.resources[i][key].add(c[key])
            self.armor[i][c["armor_condition"]] += 1

    def result(self, matchup):
        output = super().result(matchup)
        n = output["encounters"]
        for i, c in enumerate(output["combatants"]):
            c["metric_means"] = {k: self.metrics[i][k] / n for k in (*METRICS, *MAGIC_METRICS)}
            c["elemental_magnitude"] = {
                e: {"final_log2_histogram": dict(v["final"]), "peak_log2_histogram": dict(v["peak"]),
                    "peak_mean": v["peak_moment"].result(0, 1e30)["mean"]} for e, v in self.elements[i].items()}
            c["resources"] = {k: {"mean": v.total/v.n if v.n else None, "encounters": v.n} for k, v in self.resources[i].items()}
            c["armor_condition_distribution"] = dict(self.armor[i])
            c["strategy"] = matchup["combatants"][i]["caster"]["strategy"] if matchup["combatants"][i]["caster"] else matchup["combatants"][i]["strategy"]
            c["build_label"] = matchup["combatants"][i]["build_label"]
            for when in ("first", "second"):
                denominator = self.first[i]["starts_" + when]
                c["initiative"]["win_rate_when_" + when] = self.first[i]["starts_" + when + "_wins"] / denominator if denominator else None
            active = self.metrics[i]["water_active_turns"]
            c["mr_erosion"] = {"mean_rating_reduction_per_active_water_turn": self.metrics[i]["mr_erosion_turn_total"] / active if active else 0,
                                "turns_at_15_percent": self.metrics[i]["water_15_turns"], "turns_at_30_percent": self.metrics[i]["water_30_turns"]}
        output["balance_status"] = "CONDITIONAL EFFECTIVE-SHEET FIXTURES; equal level is not verified equal development"
        return output


def simulate(spec, checkpoint):
    result = batch(spec, checkpoint, validator=validate, encounter_function=encounter,
                   aggregate_class=MagicAggregate, ruleset=RULESET, model=spec["experiment_type"], moment_class=BoundedMoments)
    if result is not None:
        result["provenance"].update(engine_version="0.3.0", output_schema=2,
            rules_status="CONDITIONAL EXPERIMENT: basic nominal-1-MP test spells; complete spell Power, defenses, typed SR and medium units are not canon",
            magic_policies=[{"name": m["name"], "policies": m["magic"]} for m in result["resolved_configuration"]["matchups"]],
            build_scope="Declared effective-sheet fixtures; no assertion of equal SP/wealth/progression legality",
            resource_interval_scope="Resource outputs are descriptive means without confidence intervals; win-rate intervals use independent seed clusters",
            wounds_prevented_scope="defense_wounds_prevented is a raw unpenetrated body-impact counterfactual before shields; diagnostic only")
        result["provenance"]["interpretations"] = [
            "all numerical magic policies are explicit input fixtures; no new spell or canon approval",
            "fixed-category spell accuracy is the final fixture category, without implicit weapon Pressure/category modifiers",
            "instant nominal-1-MP casts; one or two actions subject to nominal channel caps and one total offense",
            "one full ordinary movement allowance per turn; a paid physical move/Dash halves applicable channel budget",
            "fixed initial usable MP; no natural regeneration, free matter creation or medium recovery",
            "finite declared Level-I aliquots pool compatible reservoirs, not implement Power or MP efficiency",
            "prepared next-enemy-attempt response declared before roll, expires next own start, pays MP/medium on trigger",
            "compatible seizure only denies the incoming medium; no full takeover, free stock or extra spell",
            "both warrior and magic encounters retain approved November-15 Candidate-A physical shield routing; magical interception is separate",
            "magic ceramic shield subtracts magical Shield Defense without wear under explicit test policy",
            "Water uses un-eroded SR snapshot for its three-turn condition, with no recursive threshold feedback",
            "Water does not cause Fire pressure or AR erosion, and offensive water grants no free Fire cleansing",
            "only the actual residual Power after defenses contributes elemental magnitude once",
            "physical ceramic armor shatters by resolved impact severity; direct energy alone does not damage armor",
            "both normal and paired win rates retain timeout and unresolved encounters in denominator",
            "95% win and paired-delta intervals are per comparison, not simultaneous family-wise claims; Hoeffding primary, normal diagnostic",
            "status activations and severity turns are measured on the receiving combatant",
            "temporary Dash never reorders initiative; mid-combat stat refresh remains declared experimental policy"]
    return result
