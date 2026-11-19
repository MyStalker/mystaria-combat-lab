# Spellcasting implementation audit — before implementation

Retrieved 2026-11-19 from observed main **bb7d5b84027820f4a8b88dad16c73d88471b02da**,
in index, changelog, subject-document, AGENTS order. Exact immutable reference bytes
and Git blobs: canon-magic/manifest.json. No authoritative repository is modified.

| Mechanic | Canon status | Implementation boundary |
|---|---|---|
| Initiative | Approved November 19 | Ordinary SPD + DEX/4, combined armor multiplier and legitimate shortfall/wounds; Hero, player, fixed DM ties; temporary Dash excluded |
| Initiative refresh | Open | Explicit fixed_initial or round_start experimental timing |
| Two actions / one offense | Approved | Physical and magical attacks share one offensive flag; no spell plus separate weapon attack |
| Natural MP | Approved general baseline | floor(natural effective END), less actual equipment Soul Strain; use declared ordinary mana-generating effective-sheet fixtures; no regeneration in combat |
| Racial resources | Exceptions approved, not generic | Moontouched, Drakyn, Thornguard, external Warlock supplies, Centaur strain discount and other special sources require dedicated support; reject them as caster source profiles |
| Channel Limit | Approved, later stat migration supersedes older direct INT | ceil(max(1, effective INT-10)/5). One action floor(applicable CL/2), two actions full. Shared turn budget including reserved defense; mixed physical/magical actions halve applicable CL first |
| Channel scheduling | Partially open | Explicit conservative halve-then-per-action policy for mixed turns; immediate casts only; no charging, interruption, sustained or upkeep fixtures |
| Implements | Approved equipment contribution | Quality I–V IR 26/30/35/40/48; independent IR squared contribution; one chosen implement per spell |
| Complete Spell Power / MP curve | Open | INT squared plus tuned implement contribution is a named **test formula** for nominal 1-MP spells; configurable attribute contribution multiplier is experimental; no universal extra energy multiplier |
| Offense / Defense / Utility | Approved | Each notch changes only implement Power portion by 25%; utilities have no supported active spell catalogue |
| Mana Efficiency | Approved adjustment, rounding open | Actual cost 1 minus .20 times tuning; nominal CL remains 1. Explicit fractional or ceil expenditure policy |
| Tuning economy | Approved | Zero starting budget, max two real downgrades/property; +1/+2/+3 cost 1/3/9 cumulative. Reach cannot fund points; reject nonzero Reach |
| Reservoir / dual implements | Approved principle, units unresolved | Quality-matched Medium Level 0–V, genuine replenishable matter, pool compatible quantities only. Explicit finite cast-unit stock/capacity fixtures; no inferred cups-to-waterskin conversion or free regeneration |
| Soul Strain tuning | Approved | neutral zero; negative S/2S, positive S/2S/3S capacity, S=1/2/4/6/8. Extra capacity is not free current MP or extra CL. Reserve capacity held at initial sheet under declared timing policy |
| Basic Pyromancy | Approved existing-flame prerequisite; skill tree and projectile undefined | Red, genuine flame fixture; basic offensive 1-MP **test spell**, not a newly approved Firebolt or learned skill; training qualification explicitly effective-sheet fixture |
| Basic Wakecraft | Approved Tidekin Hydrokinesis | Blue, genuine liquid water; innate skill free. Wakeforce/Longwake/Deepdraw/Mirrorwake/Reefcalling/Saltwake 5 SP/rank; ranks do not invent numerical Power bonuses |
| Wakecraft range | Approved migrated formula | 2+max(1, INT-10) meters; floor to complete 1.524-meter tiles in collinear geometry; Longwake range extensions unsupported |
| Pyromancy projectile range | Missing | Required explicit spell-reach fixture, recomputed/range-limited for Wakecraft; no free Reach tuning |
| Spell accuracy | Missing formal numeric attack procedure | Required fixed-category or Combat-Speed-based experimental targeting policy, explicitly chosen; never silently inherits weapon accuracy |
| Offensive magical injury / MR | Missing numeric pipeline | Explicit status-only or experimental strict base impact against END squared + MR squared; physical AR is not silently used as MR |
| Typed SR | END squared approved; MR and element resistance must improve it; equation open | Explicit configurable (END+w*MR)^2 or END^2+w*MR^2 test, times declared elemental-resistance fixture; MR weight positive |
| Shared magnitude | Approved | Actual eligible contact only; matching element adds and refreshes three turns; different elements separate; one delivery adds once |
| Fire | Approved | >=.5 SR one ongoing PP; >SR every second burning round one wound; >=4 SR two wounds/round. Refresh preserves cadence. Explicit end-target-turn tick policy |
| Water | Approved thresholds November 19 | >=1 SR MR minus15%; >=4 SR minus30% total. No half-SR PP; no AR erosion; snapshot un-eroded MR for Water thresholds, restore on status expiry, fractional percentages are experimental |
| Fire/Water simultaneous | Approved separate elements, cleansing costs open | Independent pools; offensive Water does not automatically cleanse Fire. No free extinguish action |
| Prepared magic | Approved declaration/expiry/shared CL, full procedure incomplete | One next-enemy-attack trigger declared before roll; expires next own turn; finite MP/medium paid on trigger, throughput reserved on preparation. Subtractive ward and compatible spell-seizure response timing explicitly experimental |
| Compatible seizure check | Approved November 18 odds | Average at equality, 2/4/12 ratios shift 1/2/3 clamped categories. Full takeover, resource priority and outgoing spell ownership remain unsupported |
| Magic shields | Approved ceramic interception and rating factors | Glassweave x1.75 or Nullporcelain x3 physical Rating before square. Absorption subtraction and no magical wear are explicit test policies; ordinary shields do not gain spell defense |
| Armor | Approved tables November 10 | Full Light/Medium/Heavy Boughsteel, Adamantite, Glassweave, Nullporcelain supported; ceramic physical shatter preserves burden; no invented armor enchantments |
| Physical shield routing | Approved November-15 Candidate A pilot supersedes November-13 automatic physical Guard | Both physical and magic encounter paths preserve the validated Candidate-A single-roll routing. Magical ceramic interception is separate, not an added physical block |
| Physical injury forms | Final adjustment open | Existing base_impact_test or unresolved policy preserved |
| Progression / equal investment | Attributes approved, character economy incomplete | Supplied effective-sheet fixtures and declared SP/equipment budgets, never automatically equally developed. No invented Pyromancy SP catalogue |
| Elemental coefficient | Unapproved candidates | 60/70/80% and other declared values; no default winning coefficient |
| Enchantments | Four existing modules supported | Preserve finite Leywell budgets/activation and elemental contact pathways. Unsupported enchantments rejected |
| Medium Levels I–VII | Approved corrected tripling | I cup/match, II waterskin/lantern, III tile, IV–VII 3/9/27/81 tiles; larger committed source consumes one-third. Subtile conversions not calibrated; offensive tests use declared finite Level-I cast units |
| Environment | Qualitative and some numeric rules approved, full pipeline missing | No environmental ignition damage, smoke generation, fire spread, ventilation, fuel physics, weather, or free medium gathering in this version |

Superseded: effective-SPD initiative; deterministic equal/double-Power seizure;
direct-INT channel/range examples; implement F multiplication; Control tuning;
4/12/36/108 medium tiles; four-puddle water spread; nine-step smoke opacity;
older elemental weapon Power ladders and Quality-based enchantment potency;
Water erosion listed as entirely undecided. Source history is preserved verbatim.

Unsupported configurations are rejected at submission where detectable; required
unresolved events stop with an unresolved reason. No test result or fixture is canon.
