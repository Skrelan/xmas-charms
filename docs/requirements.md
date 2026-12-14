# Requirements

Provide a reusable local Python package and JSON CLI for arbitrary agent-authored
solid and mesh geometry. Canonical units are mm; assemblies retain independent parts,
colors, material intentions and rigid assembly/print transforms. Upstream modeling
APIs remain exposed directly; no product DSL or object templates.

The minimum demonstrable chain is Python → STL/STEP → inspection/validation → actual
geometry previews → colored assembly GLB/offline viewer → manufacturing folder.
Reports must distinguish geometric checks, heuristic estimates and unsupported
physical questions. Each artifact has an explicit schema version. Commands must
preserve source and refuse implicit replacement or repair. Core operation has no
inference, accounts, network access, uploads or printer submission.

User requirements are implemented incrementally; no structural, printability,
cleaning, assembly-motion or IP certification is implied. See implementation-plan.md
for acceptance evidence and development-status.md for exact scope.
