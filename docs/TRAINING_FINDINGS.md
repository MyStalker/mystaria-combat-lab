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
