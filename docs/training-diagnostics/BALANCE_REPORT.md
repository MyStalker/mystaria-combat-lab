# Training economy — initial diagnostic balance report

**Experimental evidence only. Numerical balance is incomplete; no winning configuration is approved.**

The full input, seed, paired uncertainty, metrics and simulation digest for every condition are in baseline.json and calibration.json. roster.json contains every legal L10/50/100 attribute-only, balanced and extreme fixture in both populations. The neutral starting fixture and explicit equal-budget non-Hero progression are experimental comparison assumptions, not automatic mortal leveling or a converted racial table.

Completed 252 controlled conditions × 400 encounters = 100,800 encounters. Seed 42, mirrored sides, 200 independent seed clusters per condition.

## Findings and limits

The baseline physical coefficient is **0.5**, HP training **40 per rank**, and
damage training **8 per rank**, each with the escalating rank-cost ladder. These
are candidates. They do not establish balance. In equivalent generalist controls,
Heroes win **98.25%** at levels 10, 50 and 100 (400 encounters each). That measures
the reserve advantage under these supplied fixtures, not all Hero matchups.

At L100, a Hero trained entirely in damage loses **every sampled duel** to the
non-Hero DEX/evasion specialist. Its initial hit chance is **zero**. The END/HP
specialist has the same access problem. An accuracy-specialist Hero wins **60.75%**
against that evasion build; the comparable non-Hero accuracy specialist wins
**23%**. Accuracy restores hit access, but sacrificing damage and defense still
has costs. These are different quantities from attack hit rates.

Equivalent DEX/evasion mirrors at L50 and L100 have no static offensive route
on either side. Equivalent END/HP mirrors at L100 all reach the **100-round
timeout**, and L50 END/HP controls mostly time out. Count these as draws/timeouts,
not losses and not balanced 50/50 duels. Zero sampled wins do not prove zero
probability; intervals use independent seed-pair clusters, with conservative
nonzero uncertainty bounds at observed 0%/100%.

The orthogonal **HP20 / damage32** candidate supplies an instructive one-hit
region at L100 with coefficient 0.5: damage-trained STR deals **770** ordinary
post-armor damage against an ordinary trained soldier with **682 HP**; the same
STR allocation without damage training deals only **98**. Against the dedicated
END/HP defender it deals **820**, below that defender's **1,410 HP**. A confirmed
critical deals **1,640**, so critical survival is a separate problem. This meets
the ordinary-hit numerical example without any damage cap or immunity. The
damage specialist still wins only **6.5%** against the trained soldier: an enormous
landed hit is not the same as good hit access, initiative or overall victory.

The 50/60/75/100% agile comparisons include both contribution-only and whole-output
reductions. Subtractive armor can turn a modest raw reduction into zero delivered
damage; examine each opponent row, not just the average. The whole-output policy
also reduces WR and damage training; the contribution-only policy does not.

Potential counterplay to the current zero-hit interactions includes reallocating
some TP to accuracy, using existing public-state weak-point/Pressure/setup tools
after their conversion is approved, and credible allies or area attacks. Only the
first is presently represented in training-1. Do not silently grant an automatic
natural-20 hit, free Pressure, unowned spells or an unapproved evasion nerf.

Finite linear-INT damage and pure Sleep diagnostics are **conditional models**.
The neutral opponent armor has **zero MR**, the 2-SP spell-access purchase is a
candidate, and channel/implement/Craft conversion is incomplete. Their results
cannot establish mage balance against real equipment. Sleep has HP-based
thresholds, the Hero quarter-HP floor, three-round buildup expiry, standard
penalties and a declared automatic dormant status-Break policy. Full Binding,
Freeze, status rescue, healing and multi-creature encounters are not simulated.

Technique's returned d20 contest is a **proficiency-scale diagnostic**, not the
older raw `max(STR,DEX)` ratio contest. Movement and Reflex training are derived
and reported; the default experiments are stationary with fixed seeded order.
Named maneuvers, physical sources, reach, shields, wealth and racial Skill mappings
remain conversion work. Additional dedicated MR/status-resistance fixtures and
non-Hero budget distributions are needed before adopting a campaign opponent pool.

No tested configuration satisfies all goals. Retain the restricted frontier in
`frontier.json` for follow-up; expand its opponent coverage and rerun other seeds
before selecting prices. Hero-vs-non-Hero is the principal next evaluation pool;
ordinary-duel specialist tradeoffs remain useful diagnostics. No coefficient or
frontier member is approved operative canon.


## Priority 1: Hero versus non-Hero

Uniform L50 common pool: soldier, STR/END generalist, DEX/evasion and END/HP. This includes specialist and civilian outliers; it is a diagnostic pool, not an asserted campaign encounter frequency.

| Hero build | Average win rate | Opponent range |
|---|---:|---:|
| pure_strength | 47.8% | 0.0%–100.0% |
| damage_strength | 24.2% | 0.0%–96.2% |
| dex_evasion | 46.4% | 0.0%–100.0% |
| end_hp | 0.9% | 0.0%–3.5% |
| precision | 66.4% | 26.2%–100.0% |
| generalist | 98.6% | 96.5%–100.0% |
| dex_skill | 86.1% | 67.2%–100.0% |
| int_skill | 100.0% | 100.0%–100.0% |
| noncombatant | 0.0% | 0.0%–0.0% |
| soldier | 97.6% | 95.8%–100.0% |
| accuracy | 27.7% | 0.0%–84.0% |
| armor | 25.0% | 0.0%–100.0% |
| status | 50.1% | 0.2%–100.0% |
| technique | 15.2% | 0.0%–61.0% |

Equivalent Hero/non-Hero controls (same supplied attributes, TP and equipment):

| Level / build | Hero win rate | Paired CI95 | Break frequency |
|---|---:|---|---:|
| equivalent-L10-generalist | 98.2% | [0.9697329888991816, 0.9952670111008185] | 0.0% |
| equivalent-L10-damage_strength | 89.5% | [0.8667046708590017, 0.9232953291409983] | 5.8% |
| equivalent-L10-dex_evasion | 88.8% | [0.8584909392542619, 0.916509060745738] | 0.0% |
| equivalent-L10-end_hp | 99.8% | [0.9926000900386499, 1] | 0.0% |
| equivalent-L50-generalist | 98.2% | [0.9697329888991816, 0.9952670111008185] | 0.0% |
| equivalent-L50-damage_strength | 92.5% | [0.9001945763033166, 0.9498054236966835] | 50.0% |
| equivalent-L50-dex_evasion | 0.0% | [0, 0.018275340355136227] | 0.0% |
| equivalent-L50-end_hp | 3.5% | [0.017275171105744423, 0.05272482889425559] | 0.0% |
| equivalent-L100-generalist | 98.2% | [0.9697329888991816, 0.9952670111008185] | 0.0% |
| equivalent-L100-damage_strength | 100.0% | [0.9817246596448638, 1] | 50.0% |
| equivalent-L100-dex_evasion | 0.0% | [0, 0.018275340355136227] | 0.0% |
| equivalent-L100-end_hp | 0.0% | [0, 0.018275340355136227] | 0.0% |

## Priority 2 and 3: ordinary duels and Hero duels

| Matchup | Left win rate | Paired CI95 | Mean / median rounds |
|---|---:|---|---:|
| HN-L10-pure_strength-generalist | 0.2% | [0, 0.007399909961350135] | 10.55 / 10.0 |
| HN-L10-damage_strength-end_hp | 99.5% | [0.9880879136583763, 1] | 12.25 / 12.0 |
| HN-L10-damage_strength-dex_evasion | 87.8% | [0.846825250723569, 0.9081747492764309] | 8.91 / 8.0 |
| HN-L10-accuracy-dex_evasion | 98.0% | [0.9663868957829066, 0.9936131042170934] | 9.62 / 9.0 |
| HN-L10-end_hp-dex_evasion | 82.0% | [0.7852376826952048, 0.8547623173047951] | 53.73 / 54.0 |
| HN-L10-int_skill-soldier | 99.8% | [0.9926000900386499, 1] | 5.95 / 6.0 |
| HN-L10-status-end_hp | 100.0% | [0.9817246596448638, 1] | 9.25 / 9.0 |
| HN-L10-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 8.99 / 9.0 |
| NN-L10-pure_strength-generalist | 0.0% | [0, 0.018275340355136227] | 5.25 / 5.0 |
| NN-L10-damage_strength-end_hp | 77.5% | [0.7404395682918818, 0.8095604317081182] | 11.62 / 11.0 |
| NN-L10-damage_strength-dex_evasion | 56.2% | [0.5208547485968587, 0.6041452514031413] | 7.08 / 7.0 |
| NN-L10-accuracy-dex_evasion | 48.2% | [0.4489115015084883, 0.5160884984915117] | 8.38 / 8.0 |
| NN-L10-end_hp-dex_evasion | 14.2% | [0.10963774660813731, 0.17536225339186268] | 35.76 / 36.0 |
| NN-L10-int_skill-soldier | 99.0% | [0.9802743285820642, 0.9997256714179358] | 5.92 / 6.0 |
| NN-L10-status-end_hp | 97.8% | [0.9630987728738885, 0.9919012271261116] | 9.23 / 9.0 |
| NN-L10-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 5.16 / 5.0 |
| HH-L10-pure_strength-generalist | 0.0% | [0, 0.018275340355136227] | 10.55 / 10.0 |
| HH-L10-damage_strength-end_hp | 89.5% | [0.8667046708590017, 0.9232953291409983] | 22.39 / 22.0 |
| HH-L10-damage_strength-dex_evasion | 47.5% | [0.4323174817067419, 0.5176825182932581] | 14.62 / 15.0 |
| HH-L10-accuracy-dex_evasion | 35.0% | [0.31390280635660284, 0.3860971936433971] | 16.32 / 16.0 |
| HH-L10-end_hp-dex_evasion | 5.8% | [0.03533783863593592, 0.0796621613640641] | 72.63 / 72.0 |
| HH-L10-int_skill-soldier | 98.5% | [0.9712633783727557, 0.9987366216272443] | 10.57 / 10.0 |
| HH-L10-status-end_hp | 99.2% | [0.9840558623948823, 1] | 14.13 / 14.0 |
| HH-L10-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 8.99 / 9.0 |
| HN-L50-pure_strength-generalist | 0.0% | [0, 0.018275340355136227] | 5.38 / 5.0 |
| HN-L50-damage_strength-end_hp | 96.2% | [0.944202445254752, 0.980797554745248] | 10.46 / 10.0 |
| HN-L50-damage_strength-dex_evasion | 0.0% | [0, 0.018275340355136227] | 5.97 / 6.0 |
| HN-L50-accuracy-dex_evasion | 84.0% | [0.8075943301811109, 0.872405669818889] | 3.95 / 4.0 |
| HN-L50-end_hp-dex_evasion | 0.0% | [0, 0.018275340355136227] | 54.18 / 54.0 |
| HN-L50-int_skill-soldier | 100.0% | [0.9817246596448638, 1] | 4.81 / 5.0 |
| HN-L50-status-end_hp | 100.0% | [0.9817246596448638, 1] | 7.67 / 8.0 |
| HN-L50-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 3.00 / 3.0 |
| NN-L50-pure_strength-generalist | 0.0% | [0, 0.018275340355136227] | 3.47 / 3.0 |
| NN-L50-damage_strength-end_hp | 50.0% | [0.5, 0.5] | 8.96 / 9.0 |
| NN-L50-damage_strength-dex_evasion | 0.0% | [0, 0.018275340355136227] | 3.56 / 3.0 |
| NN-L50-accuracy-dex_evasion | 37.2% | [0.34222112160745943, 0.40277887839254056] | 3.21 / 3.0 |
| NN-L50-end_hp-dex_evasion | 0.0% | [0, 0.018275340355136227] | 28.02 / 28.0 |
| NN-L50-int_skill-soldier | 92.2% | [0.8973588140203603, 0.9476411859796396] | 4.73 / 5.0 |
| NN-L50-status-end_hp | 86.0% | [0.8258539853653935, 0.8941460146346065] | 7.55 / 8.0 |
| NN-L50-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 1.94 / 2.0 |
| HH-L50-pure_strength-generalist | 0.0% | [0, 0.018275340355136227] | 5.38 / 5.0 |
| HH-L50-damage_strength-end_hp | 39.0% | [0.36122268975453564, 0.4187773102454644] | 17.60 / 17.0 |
| HH-L50-damage_strength-dex_evasion | 0.0% | [0, 0.018275340355136227] | 5.97 / 6.0 |
| HH-L50-accuracy-dex_evasion | 16.2% | [0.1299624293545947, 0.1950375706454053] | 5.82 / 6.0 |
| HH-L50-end_hp-dex_evasion | 0.0% | [0, 0.018275340355136227] | 54.18 / 54.0 |
| HH-L50-int_skill-soldier | 97.5% | [0.9598595646896912, 0.9901404353103087] | 8.37 / 8.0 |
| HH-L50-status-end_hp | 99.2% | [0.9840558623948823, 1] | 11.52 / 12.0 |
| HH-L50-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 3.00 / 3.0 |
| HN-L100-pure_strength-generalist | 0.5% | [0, 0.011912086341623641] | 4.89 / 5.0 |
| HN-L100-damage_strength-end_hp | 87.5% | [0.844919005297169, 0.905080994702831] | 10.25 / 10.0 |
| HN-L100-damage_strength-dex_evasion | 0.0% | [0, 0.018275340355136227] | 3.00 / 3.0 |
| HN-L100-accuracy-dex_evasion | 60.8% | [0.5589324663951498, 0.6560675336048503] | 2.50 / 3.0 |
| HN-L100-end_hp-dex_evasion | 0.0% | [0, 0.018275340355136227] | 43.68 / 43.0 |
| HN-L100-int_skill-soldier | 99.8% | [0.9926000900386499, 1] | 5.16 / 5.0 |
| HN-L100-status-end_hp | 100.0% | [0.9817246596448638, 1] | 7.67 / 8.0 |
| HN-L100-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 2.00 / 2.0 |
| NN-L100-pure_strength-generalist | 0.2% | [0, 0.007399909961350135] | 3.21 / 3.0 |
| NN-L100-damage_strength-end_hp | 34.8% | [0.3155159188166753, 0.37948408118332466] | 8.04 / 8.0 |
| NN-L100-damage_strength-dex_evasion | 0.0% | [0, 0.018275340355136227] | 1.94 / 2.0 |
| NN-L100-accuracy-dex_evasion | 23.0% | [0.19537678816437448, 0.26462321183562554] | 1.91 / 2.0 |
| NN-L100-end_hp-dex_evasion | 0.0% | [0, 0.018275340355136227] | 22.78 / 22.0 |
| NN-L100-int_skill-soldier | 71.5% | [0.6736031883582064, 0.7563968116417935] | 4.85 / 5.0 |
| NN-L100-status-end_hp | 69.8% | [0.6525338596202246, 0.7424661403797754] | 7.26 / 8.0 |
| NN-L100-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 1.00 / 1.0 |
| HH-L100-pure_strength-generalist | 0.0% | [0, 0.018275340355136227] | 4.91 / 5.0 |
| HH-L100-damage_strength-end_hp | 18.2% | [0.14905548887590633, 0.21594451112409366] | 15.10 / 15.0 |
| HH-L100-damage_strength-dex_evasion | 0.0% | [0, 0.018275340355136227] | 3.00 / 3.0 |
| HH-L100-accuracy-dex_evasion | 2.0% | [0.006386895782906634, 0.03361310421709337] | 3.00 / 3.0 |
| HH-L100-end_hp-dex_evasion | 0.0% | [0, 0.018275340355136227] | 43.68 / 43.0 |
| HH-L100-int_skill-soldier | 80.2% | [0.7645152743122429, 0.8404847256877571] | 8.71 / 9.0 |
| HH-L100-status-end_hp | 93.8% | [0.9145252607991186, 0.9604747392008814] | 11.44 / 12.0 |
| HH-L100-noncombatant-soldier | 0.0% | [0, 0.018275340355136227] | 2.00 / 2.0 |

## Candidate tradeoffs

| Condition | Left win | Left normal damage | Right normal damage |
|---|---:|---:|---:|
| restrained-c0.25-pure_strength-soldier | 0.0% | 39 | 100 |
| restrained-c0.25-damage_strength-soldier | 0.0% | 123 | 100 |
| restrained-c0.25-damage_strength-end_hp | 5.2% | 173 | 40 |
| restrained-c0.25-end_hp-dex_evasion | 0.0% | 40 | 89 |
| restrained-c0.5-pure_strength-soldier | 1.5% | 98 | 126 |
| restrained-c0.5-damage_strength-soldier | 0.0% | 182 | 126 |
| restrained-c0.5-damage_strength-end_hp | 20.2% | 232 | 49 |
| restrained-c0.5-end_hp-dex_evasion | 0.0% | 49 | 148 |
| restrained-c0.75-pure_strength-soldier | 4.0% | 157 | 152 |
| restrained-c0.75-damage_strength-soldier | 0.0% | 241 | 152 |
| restrained-c0.75-damage_strength-end_hp | 33.2% | 291 | 58 |
| restrained-c0.75-end_hp-dex_evasion | 0.0% | 58 | 206 |
| restrained-c1.0-pure_strength-soldier | 13.5% | 216 | 178 |
| restrained-c1.0-damage_strength-soldier | 0.0% | 300 | 178 |
| restrained-c1.0-damage_strength-end_hp | 14.5% | 350 | 68 |
| restrained-c1.0-end_hp-dex_evasion | 0.0% | 68 | 265 |
| balanced-c0.25-pure_strength-soldier | 0.0% | 39 | 144 |
| balanced-c0.25-damage_strength-soldier | 0.0% | 207 | 144 |
| balanced-c0.25-damage_strength-end_hp | 9.2% | 257 | 40 |
| balanced-c0.25-end_hp-dex_evasion | 0.0% | 40 | 89 |
| balanced-c0.5-pure_strength-soldier | 0.0% | 98 | 170 |
| balanced-c0.5-damage_strength-soldier | 0.0% | 266 | 170 |
| balanced-c0.5-damage_strength-end_hp | 34.8% | 316 | 49 |
| balanced-c0.5-end_hp-dex_evasion | 0.0% | 49 | 148 |
| balanced-c0.75-pure_strength-soldier | 2.0% | 157 | 196 |
| balanced-c0.75-damage_strength-soldier | 0.0% | 325 | 196 |
| balanced-c0.75-damage_strength-end_hp | 33.2% | 375 | 58 |
| balanced-c0.75-end_hp-dex_evasion | 0.0% | 58 | 206 |
| balanced-c1.0-pure_strength-soldier | 1.0% | 216 | 222 |
| balanced-c1.0-damage_strength-soldier | 0.0% | 384 | 222 |
| balanced-c1.0-damage_strength-end_hp | 14.5% | 434 | 68 |
| balanced-c1.0-end_hp-dex_evasion | 0.0% | 68 | 265 |
| generous-c0.25-pure_strength-soldier | 0.0% | 39 | 232 |
| generous-c0.25-damage_strength-soldier | 0.0% | 375 | 232 |
| generous-c0.25-damage_strength-end_hp | 20.2% | 425 | 40 |
| generous-c0.25-end_hp-dex_evasion | 0.0% | 40 | 89 |
| generous-c0.5-pure_strength-soldier | 0.0% | 98 | 258 |
| generous-c0.5-damage_strength-soldier | 0.0% | 434 | 258 |
| generous-c0.5-damage_strength-end_hp | 34.8% | 484 | 49 |
| generous-c0.5-end_hp-dex_evasion | 0.0% | 49 | 148 |
| generous-c0.75-pure_strength-soldier | 0.0% | 157 | 284 |
| generous-c0.75-damage_strength-soldier | 0.0% | 493 | 284 |
| generous-c0.75-damage_strength-end_hp | 33.2% | 543 | 58 |
| generous-c0.75-end_hp-dex_evasion | 0.0% | 58 | 206 |
| generous-c1.0-pure_strength-soldier | 0.0% | 216 | 310 |
| generous-c1.0-damage_strength-soldier | 0.0% | 552 | 310 |
| generous-c1.0-damage_strength-end_hp | 14.5% | 602 | 68 |
| generous-c1.0-end_hp-dex_evasion | 0.0% | 68 | 265 |
| agile-0.5-attribute_only-dex_evasion-soldier | 0.0% | 39 | 170 |
| agile-0.5-attribute_only-dex_evasion-armor | 0.0% | 0 | 99 |
| agile-0.5-attribute_only-dex_skill-damage_strength | 100.0% | 208 | 316 |
| agile-0.5-whole_output-dex_evasion-soldier | 0.0% | 1 | 170 |
| agile-0.5-whole_output-dex_evasion-armor | 0.0% | 0 | 99 |
| agile-0.5-whole_output-dex_skill-damage_strength | 100.0% | 98 | 316 |
| agile-0.6-attribute_only-dex_evasion-soldier | 2.5% | 51 | 170 |
| agile-0.6-attribute_only-dex_evasion-armor | 100.0% | 9 | 99 |
| agile-0.6-attribute_only-dex_skill-damage_strength | 100.0% | 215 | 316 |
| agile-0.6-whole_output-dex_evasion-soldier | 0.0% | 20 | 170 |
| agile-0.6-whole_output-dex_evasion-armor | 0.0% | 0 | 99 |
| agile-0.6-whole_output-dex_skill-damage_strength | 100.0% | 127 | 316 |
| agile-0.75-attribute_only-dex_evasion-soldier | 17.0% | 68 | 170 |
| agile-0.75-attribute_only-dex_evasion-armor | 100.0% | 26 | 99 |
| agile-0.75-attribute_only-dex_skill-damage_strength | 100.0% | 225 | 316 |
| agile-0.75-whole_output-dex_evasion-soldier | 1.2% | 49 | 170 |
| agile-0.75-whole_output-dex_evasion-armor | 46.5% | 7 | 99 |
| agile-0.75-whole_output-dex_skill-damage_strength | 100.0% | 170 | 316 |
| agile-1.0-attribute_only-dex_evasion-soldier | 62.3% | 98 | 170 |
| agile-1.0-attribute_only-dex_evasion-armor | 100.0% | 56 | 99 |
| agile-1.0-attribute_only-dex_skill-damage_strength | 100.0% | 242 | 316 |
| agile-1.0-whole_output-dex_evasion-soldier | 62.3% | 98 | 170 |
| agile-1.0-whole_output-dex_evasion-armor | 100.0% | 56 | 99 |
| agile-1.0-whole_output-dex_skill-damage_strength | 100.0% | 242 | 316 |
| hp20-damage8-pure_strength-soldier-extreme | 1.5% | 98 | 170 |
| hp20-damage8-damage_strength-soldier-extreme | 0.0% | 266 | 170 |
| hp20-damage8-damage_strength-end_hp-extreme | 50.0% | 316 | 49 |
| hp20-damage8-damage_strength-soldier-attribute_only | 69.5% | 266 | 82 |
| hp20-damage16-pure_strength-soldier-extreme | 0.0% | 98 | 258 |
| hp20-damage16-damage_strength-soldier-extreme | 0.5% | 434 | 258 |
| hp20-damage16-damage_strength-end_hp-extreme | 85.5% | 484 | 49 |
| hp20-damage16-damage_strength-soldier-attribute_only | 69.5% | 434 | 82 |
| hp20-damage32-pure_strength-soldier-extreme | 0.0% | 98 | 434 |
| hp20-damage32-damage_strength-soldier-extreme | 6.5% | 770 | 434 |
| hp20-damage32-damage_strength-end_hp-extreme | 96.5% | 820 | 49 |
| hp20-damage32-damage_strength-soldier-attribute_only | 95.8% | 770 | 82 |
| hp40-damage8-pure_strength-soldier-extreme | 0.0% | 98 | 170 |
| hp40-damage8-damage_strength-soldier-extreme | 0.0% | 266 | 170 |
| hp40-damage8-damage_strength-end_hp-extreme | 34.8% | 316 | 49 |
| hp40-damage8-damage_strength-soldier-attribute_only | 69.5% | 266 | 82 |
| hp40-damage16-pure_strength-soldier-extreme | 0.0% | 98 | 258 |
| hp40-damage16-damage_strength-soldier-extreme | 0.0% | 434 | 258 |
| hp40-damage16-damage_strength-end_hp-extreme | 66.8% | 484 | 49 |
| hp40-damage16-damage_strength-soldier-attribute_only | 69.5% | 434 | 82 |
| hp40-damage32-pure_strength-soldier-extreme | 0.0% | 98 | 434 |
| hp40-damage32-damage_strength-soldier-extreme | 0.5% | 770 | 434 |
| hp40-damage32-damage_strength-end_hp-extreme | 85.5% | 820 | 49 |
| hp40-damage32-damage_strength-soldier-attribute_only | 95.8% | 770 | 82 |
| hp80-damage8-pure_strength-soldier-extreme | 0.0% | 98 | 170 |
| hp80-damage8-damage_strength-soldier-extreme | 0.0% | 266 | 170 |
| hp80-damage8-damage_strength-end_hp-extreme | 5.2% | 316 | 49 |
| hp80-damage8-damage_strength-soldier-attribute_only | 69.5% | 266 | 82 |
| hp80-damage16-pure_strength-soldier-extreme | 0.0% | 98 | 258 |
| hp80-damage16-damage_strength-soldier-extreme | 0.0% | 434 | 258 |
| hp80-damage16-damage_strength-end_hp-extreme | 34.8% | 484 | 49 |
| hp80-damage16-damage_strength-soldier-attribute_only | 69.5% | 434 | 82 |
| hp80-damage32-pure_strength-soldier-extreme | 0.0% | 98 | 434 |
| hp80-damage32-damage_strength-soldier-extreme | 0.5% | 770 | 434 |
| hp80-damage32-damage_strength-end_hp-extreme | 66.8% | 820 | 49 |
| hp80-damage32-damage_strength-soldier-attribute_only | 95.8% | 770 | 82 |

## Restricted candidate frontier

These candidates are nondominated only on ordinary-soldier one-hit shortfall and damage-vs-HP duel deviation outside 45–55%. All survive the normal attack in the tested dedicated-HP fixture. This is a small follow-up set, not a full-pool balance ranking. See frontier.json for all nine candidates and exact objective values.

| HP per rank | Damage per rank | One-hit shortfall | Duel deviation |
|---:|---:|---:|---:|
| 20 | 8 | 61.0% | 0.0% |
| 20 | 32 | 0.0% | 41.5% |
| 40 | 32 | 14.6% | 30.5% |
| 80 | 32 | 42.6% | 11.7% |
