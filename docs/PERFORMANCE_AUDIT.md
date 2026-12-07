# Compute resources and the VRAM request

## Confirmed from current source

The simulation engine is CPU-only. It has no CUDA/GPU backend or GPU-memory
allocation path. More GPU VRAM cannot accelerate the existing Python worker by
changing a memory limit. `combat_lab/worker.py` executes one simulation worker,
sleeps at least as long as each compute batch took, and uses the native Windows
memory admission/checkpoint controls. `combat_lab/windows.py` configures a
4-GiB system-RAM target, a 6-GiB Job Object commit ceiling, one process and
below-normal priority. These are configured limits, not observed memory usage.

The long upgrade validation runs are GitHub-hosted Windows jobs. The user's
graphics card cannot accelerate those hosted jobs. The workflow changes address
that separate bottleneck through bounded parallel hosted checks, fewer duplicate
runs and exact-source evidence reuse.

## Hardware and live evidence boundary

Previously reported hardware is an Intel Core i5-14600K, NVIDIA RTX 5070 and
32 GB system RAM. NVIDIA lists the desktop RTX 5070 with 12 GB GDDR7. This is a
previous hardware record plus vendor specification, not a live inventory or
measurement of free VRAM. Half of total VRAM is not necessarily half of the
currently spare VRAM.

Two read-only calls to the existing Combat Lab connection (`runtime.status` and
`capabilities`) returned `McpServerError: Session terminated` during this audit.
No experiment was queued, no live resource telemetry was obtained and no
installed resource policy was changed. Current usage/headroom must be measured
after the existing connection is restored. Do not infer that the PC or worker
is off solely from that transport error.

## Performance direction

The author wants more useful hardware throughput, including at least half of
spare VRAM if GPU acceleration is appropriate. This request is not implemented
by allocating unused memory or relabeling system RAM as GPU memory.

For the current engine, first profile real representative supported plans and
separate computation, deliberate pacing, validation and serialization costs.
CPU batching/parallelism is a separate engineering change because the existing
one-process Job Object and deterministic checkpoint/aggregation rules must be
handled deliberately. Increasing RAM without memory pressure is not itself a
speed improvement.

GPU acceleration requires a supported GPU execution backend and actual benchmarks
against the current engine. An unrelated tensor/matrix demo or simplified combat
model does not establish acceleration of the full combat engine. A real backend
must disclose unsupported modes, actual sampled results, resource usage,
deterministic behavior and CPU/GPU execution identity. Any GPU batch budget must
be based on measured free VRAM and useful work; memory occupancy is not a speed
or GPU-compute-utilization target on its own.

CPU-first versus GPU-first direction and live hardware headroom remain pending.
Existing production limits remain until a concrete runtime change is implemented
and verified under the user's latest direction. This audit changes no canon,
simulation arithmetic, live queue, launcher, database or installation.

Primary references: [NVIDIA RTX 5070 specifications](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5070-family/),
[Python process-based parallelism](https://docs.python.org/3.12/library/multiprocessing.html).
