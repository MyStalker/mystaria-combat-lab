# Combat Speed initiative revision

Author approval retrieved from main at bb7d5b84027820f4a8b88dad16c73d88471b02da
on 2026-11-19. Exact source bytes and Git blobs are in canon-magic/manifest.json.
No canon repository writes were made.

warrior_duel_v1 now reports ruleset duel-2-combat-speed-initiative. It sorts by
ordinary Combat Speed, including DEX/4, armor, wounds and equipment shortfall.
Hero/Legend and player priorities and the fixed seeded DM tie decision survive.
Both fixed_initial and experimental round_start refresh exclude temporary Dash.
Ordinary movement still uses SPD. The refresh timing remains experimental.

The original attack model and its seed-42 digest are unchanged. Historical duel-1
records retain their original JSON, ruleset and digests in SQLite. The complete
old implementation is accessible at commit 6649cd9; no history migration occurs.
The 100-encounter symmetric golden changes from
ff2c9a78e016a465c2d120c6b6aebeaacb9c9f05433a461fdf9b28405f9fc209 to
6d624037d66ef30bd92747550a10198fa494e26c6bcff42480f08d1cef9dc281 because
ruleset and pinned provenance are part of the digest. Identical symmetric Combat
Speeds yield the same combat outcomes; unequal DEX may now change initiative.

This change is committed separately from the spellcasting upgrade so the two
effects can be inspected and benchmarked independently.
