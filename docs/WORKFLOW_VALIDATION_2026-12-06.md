Continuation, December 7: another failed-job retry again failed before any
runner/step started. No Windows checks ran. Cause remains unconfirmed. The
workflow candidate is carried into the Hardlight bundle; PR #37 is not accepted
or merged. Exact-tree reuse and native lane timings remain unverified.

# Development workflow validation — December 6, 2026

Base main is `a4330e9cce02e94d0598693368e25ff0c629738e`, tree
`13256e4f6ad9751bff536cb1a3715c982ce7bab1`. The existing complete source mirror
matches that tree. Current repository instructions were re-read before editing.

This update changes CI/development workflow and documents a hardware audit.
Every production `combat_lab` module is unchanged. Executed game-engine SHA256
remains `1ebeee1ab5bff6501a8a5de96e100e77afba65e5746dc9759db892d7690013a6`.
No resource limits, GPU backend, live service or canon changes are included.

Twenty-two focused routing/evidence tests pass. They cover conservative path
routing, missing history, explicit dispatch, preserved historical restrictions,
every required aggregate result, same-tree successful PR reuse, wrong/failed/
expired/fork evidence, independent server tree verification, bounded archive
parsing, fixed API origin, request ceilings and credential-free storage redirects.
Coverage checks independently preserve the full unit command and all 28 previous
integration commands exactly once. All job checkouts pin the event SHA.

Native full validation, actual lane timings, publication identity and observed
post-merge evidence reuse will be recorded only after execution. Pending checks
are not claimed as completed. Historical exact engine controls remain required.

The live Combat Lab connection twice returned `Session terminated`; current PC
usage/headroom is unknown. Source confirms CPU-only execution. No claimed VRAM
allocation or performance benchmark was performed. See `PERFORMANCE_AUDIT.md`.
