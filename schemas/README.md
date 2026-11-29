As of 0.13.1, submit_experiment.schema.json is the compact MCP transport envelope.
Full strict validation stays in versioned engine schemas and runs before queueing.
See [discovery boundaries](../docs/MCP_DISCOVERY.md).

Upgrade 3.4 adds optional specialty equipment/mode policies, damage_identity,
and build_generation version 3 to the existing strict training schema. See
[Specialty weapons](../docs/SPECIALTY_WEAPONS.md). Frozen HP schemas are unchanged.

Current Upgrade 3.3 / 0.12.0 adds foundational progression; see
[complete configuration](../docs/FOUNDATIONAL_PROGRESSION.md). Requires
`foundational-progression-1` for its new optional fields. The older interfaces below
remain supported for reproducibility.

Upgrade 3.2 / 0.11.0 extends the schema-3 `training-1` exports below with optional
`attack_roll_policy`, `hp_training`, `weapon_rating_multiplier`, fighter
`temporary_modifiers`, and `build_generation` as an alternative to explicit matchups.
Requires `flexible-specialization-1`. See [complete configuration](../docs/FLEXIBLE_SPECIALIZATION.md).

# Experiment schemas

## HP/d20 schema 2

`hp-d20-v2.schema.json` exports `combat_lab.hp_d20_v2_schema.SCHEMA`.
It selects hp-d20-2 while retaining the two existing HP experiment names.
Every fighter declares its experimental Coordination strength, strategy,
initial stance and cap policy. Schema 1 remains frozen. Both versions appear
in the existing submission discovery export. See [Upgrade 2](../docs/HP_D20_2.md).

## HP/d20 schema 1

`hp-d20-v1.schema.json` is the complete strict worker specification from
`combat_lab.hp_d20_schema.SCHEMA`. It has separate attack-study and duel variants,
both selecting ruleset hp-d20-1. The transport discovery schema nests the HP
configuration variants alongside existing formats. Semantic validation additionally
checks equipment eligibility, shared Weight, proficiency ceilings, pairing and
existing work/trial ceilings. See [HP_D20.md](../docs/HP_D20.md).

## Spatial deterministic extension

`spatial-v1.schema.json` is exported from `combat_lab.spatial_schema.SCHEMA`.
The existing submission schema accepts `spatial_resolution_v1` with `trials: 1`;
its configuration is a separate strict variant, so old inputs need no migration.
See [spatial mechanics and limits](../docs/SPATIAL_COMBAT.md). Avoidance, partial
Power and blast policies are explicit experimental inputs, not canon defaults.

`targeting-v1.schema.json` describes the optional targeting extension for one
matchup. The strict executable `combat_lab/targeting_schema.py` also enforces
cross-field semantics and projects through the existing schemas. The extension
requires explicit policies and both combatants' targeting/location fixtures.
See `docs/PRECISION_TARGETING.md`; this is not a new canon approval.

submit_experiment.schema.json is the exact MCP discovery inputSchema exported
from combat_lab/mcp.py. It describes transport shape and supported experiment
names; it is not the complete semantic validator for nested combatants.

The authoritative strict executable schemas are combat_lab/duel_schema.py and
combat_lab/magic_schema.py, plus combat_lab/elemental_schema.py for opt-in schema 2,
called by combat_lab/mcp.py. They enforce prerequisites,
equipment, resources and mandatory experimental policies. Schema acceptance is
not certification of canonical or equal-development character builds.

Run `python scripts/validate_examples.py` to check every published example through
MCP validation and verify that the exported schema matches discovery. Add --smoke
on Windows for an isolated protected-worker test of both caster experiment types.
# Upgrade 3

`training-v1.schema.json` exports schema 3 / training-1. The existing HP attack
study and duel experiment names now accept this strictly separate configuration;
the connected worker must advertise training-1. All policies, progression,
equipment, SP purchases and TP ranks are explicit. See `docs/TRAINING_ECONOMY.md`.
# Upgrade 3.3

Schema 3 / training-1 adds optional foundational progression fields and build
generation version 2. The executable schema and both exports are synchronized by
`python scripts/export_training_schema.py`; see `docs/FOUNDATIONAL_PROGRESSION.md`.
Worker capability `foundational-progression-1` is required. Version 1 and frozen
HP schemas remain supported; no numerical candidate is promoted to operative canon.

## Engineering numerical milestone

`engineering-v1.schema.json` describes the opt-in `engineering.evaluate` payload
inside the unchanged research envelope. Discover it with `engineering.specification`.
See `docs/ENGINEERING_M1.md`; this is a numerical review milestone, not a combat release.

## Current character numerical milestone

`character-v1-construct.schema.json` and `character-v1-actions.schema.json` describe
the opt-in M2 constructor and commitment/check sequences. Discover both through
`character.specification` (section `construct` or `actions`). See
`docs/CHARACTER_M2.md`; no fuel/effect resolution or historical schema is replaced.
