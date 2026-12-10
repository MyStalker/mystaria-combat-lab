# Linked team target coordination - 4.3-M2b

`hp-team-1` adds a bounded team policy over `hp-links-1`. A reactive attacker
carrying an actual Cipherlight Transmitter or Transceiver announces the current
position of the target it attacks or plans to attack. Same-team geometric planners
carrying a Receiver or Transceiver can weigh that mark: **focus** prefers the
marked target, **spread** prefers an unmarked one. Delivery uses the approved
sender broadcast Range and Line of Light from `hp-links-1`.

This is AI-policy research, not tactics canon. Every weight, the mark content and
the selection rule are research preferences.

## Selection

A coordinator first computes its frozen `hp-planning-1` default plan. If it holds
at least one current mark, has more than one visible hostile and its focus and
spread weights differ, it computes one more plan with the same selector:

- focus (focus > spread): only marked visible hostiles stay targetable;
- spread (spread > focus): only unmarked visible hostiles stay targetable.

Non-targeted bodies stay on the map as obstacles. Each plan's score gains `focus`
if its target is marked and loses `spread` if its target is marked. The higher
adjusted score wins and the default wins ties. Both plans count toward the
geometry ceiling; twice the planner ceiling must stay within 250,000 steps.

## Information boundary

A mark is a target position and the round it was sent. It carries no identity,
team, HP, defenses, damage, hit chance or future roll. Marks are usable only in
the round they were sent and are never stored or forwarded, so the result depends
on initiative order. A mark never grants an attack: the coordinator still needs
its own current sight and a legal delivery, and native combat still resolves
everything. With no coordinators the trial is byte-identical to `hp-links-1`.

## Canon applied

Only the Cipherlight rules already applied by `hp-links-1` (sender-owned approved
broadcast Range by Quality and size factor, Line of Light wall limit, negligible
text Throughput). See [HP_LINKS.md](HP_LINKS.md) and
[the manifest](hp-team-canon-manifest.json).

## Research policies (not canon)

- Content: the sender's recorded attack target, or the target of a recorded
  planned attack, at its current position.
- Channel: the actual sender Range and closed delivery ray, same round only.
- Selection: default plan against one restricted plan; higher adjusted score;
  default on ties.
- Tariff: zero actions and zero in-encounter MP.
- A coordinator must be a declared planner without its own sensor or contact link.

## Interface and limits

Actions: `hp.team.specification`, `.templates`, `.query`, `.prepare` and
`.job.submit`. Four templates: `focus`, `spread`, `silent` (no signal) and
`blocked_signal` (wall between the attackers). Five schemas in
`schemas/hp-team-v1-*`, eight complete requests in `examples/hp-team-4.3/`. At
most 8 coordinators, 8 signals, 7 recipients per signal and 8 marks per
observation. In the fixture `foe2` is moved to the red team so two attackers face
two targets; both use 60-ft conventional physical deliveries.

Not supported: lookahead, enemy-response forecasts, role assignment, formations,
a shared team planner, voice or gesture channels, relays and encryption. No
installation, resource, saved-record or canon changes.
