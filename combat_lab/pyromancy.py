"""Public-state flame choice: no RNG, mutations, resource payments or hidden rolls."""
from . import targeting

MODES = ("ordinary_fire", "blue_flame", "white_flame")


def profile(policy, mode):
    if mode == "ordinary_fire":
        return 0, 1
    prefix = "blue" if mode == "blue_flame" else "white"
    return policy[prefix + "_mr_bypass"], policy[prefix + "_burning_multiplier"]


def effective_mr(enemy, target, bypass):
    """Reduce only the covered armor share, before squaring, exactly once.

    Existing Water erosion (including rounding) is preserved proportionally.
    Local coverage caps armor MR before penetration; independent MR survives.
    """
    local = targeting.local_mr(enemy, target)
    if bypass == 0:
        return local
    base = enemy.base_mr()
    armor = max(0, base - enemy.spec["magic_defense"]["fixture_extra_mr"])
    if target and target["kind"] != "ordinary" and enemy.targeting_policy["mr"] == "coverage_localized_test":
        armor = min(armor, target["fixture_armor_mr"])
    eroded_share = armor * (enemy.effective_mr()/base if base else 1)
    return max(0, local - bypass*eroded_share)


def burning_utility(enemy, packet, direct_stages):
    """Marginal three-target-turn Burning injury, capped at remaining stages.

    Hold current whole-body SR constant for this greedy forecast; no fabricated
    future attacks, rolls or retaliation. Positive delivery refreshes to three
    turns without resetting cadence. Zero delivery leaves expiry untouched.
    A bounded pressure utility breaks otherwise injury-equivalent choices.
    """
    b = enemy.board
    p = b.pools["fire"]
    sr = max(1e-12, b.sr("fire"))
    current = b.effective("fire")
    # Air's current amplification applies to newly delivered raw Fire too.
    amplified = b.pools["air"].remaining > 0 and b.pools["air"].magnitude > b.sr("air")
    factor = 2 if amplified else 1
    def ticks(amount, remaining):
        cadence, wounds = p.cadence, 0
        for turn in range(1, min(3, remaining)+1):
            if amount > sr:
                cadence += 1
                wounds += (2 if amount >= 4*sr else int(cadence % 2 == 0)) * .5**turn
        return wounds
    remaining = max(0, enemy.limit-enemy.wounds-direct_stages)
    old = min(remaining, ticks(current, p.remaining))
    new = min(remaining, ticks(current+factor*packet, 3 if packet > 0 else p.remaining))
    pressure = .03*int(remaining > 0 and current < .5*sr <= current+factor*packet)
    # Small capped accumulation term recognizes progress below the next tick.
    progress = .01*(min(4, (current+factor*packet)/sr)-min(4,current/sr)) if remaining else 0
    return new-old+pressure+progress


def select(actor, enemy, baseline, power):
    policy = actor.spec["pyromancy"]
    if policy["strategy"] == "ordinary_fire":
        if targeting.enabled(actor):
            target, _, available = targeting.select(actor,enemy,baseline,power,delivery="fire",
                element="fire",status_factor=actor.policy["elemental_coefficient"],
                direct=actor.policy["direct_damage"] != "status_only_test")
            return "ordinary_fire", target, available
        return "ordinary_fire", None, False
    modes = MODES if policy["strategy"] == "adaptive_flame" else (policy["strategy"],)
    enabled = targeting.enabled(actor)
    available = targeting.locations(actor, enemy, "fire") if enabled else []
    targets = [targeting.ORDINARY]
    if enabled and actor.spec["targeting"]["strategy"] == "precision":
        targets += available
    scored = []
    for mode in modes:
        bypass, multiplier = profile(policy, mode)
        for target in targets:
            score = targeting.preview(actor, enemy, target, baseline, power,
                element="fire", status_factor=actor.policy["elemental_coefficient"]*multiplier,
                direct=actor.policy["direct_damage"] != "status_only_test",
                mr_bypass=bypass, flame_forecast=True)
            scored.append((score, mode, target))
    # Stable ties: Ordinary, Blue, White; ordinary surface before listed gaps.
    _, mode, target = max(scored, key=lambda item: item[0])
    return mode, target if enabled else None, bool(available)
