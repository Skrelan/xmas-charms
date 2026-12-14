# Implementation plan and acceptance criteria

| Milestone | Acceptance | Current evidence |
| --- | --- | --- |
| 0 Foundation | Package, locked environment, contracts, dependency review and reproducible tests | pyproject.toml, uv.lock, docs, schema command |
| 1 Geometry | CAD STL/STEP and independent mathematical mesh; units; actionable failures | build workflow and core fixtures |
| 2 Visualization | Both engines produce model previews; offline inspectable assembly; GLB | render workflow tests; browser verification recorded in status |
| 3 Assembly | Three colored parts, independent local/print transforms, per-part exports, package schemas | three-part integration workflow |
| 4 Manufacturing | Analytic fixtures, problem warnings, unsupported checks explicit | mass/build/overhang/orient/layout fixtures; partial scope |
| 5 Agents/distribution | Shared discoverable skill, documented API/install, examples, CI, eval specs | skill validation, CLI tests, distribution smoke test |

Continue in coherent slices: implement, test both successes and failures, fix failures,
record limitations, update status. Initial release acceptance is withheld for criteria
that have not actually been exercised. Advanced wall thickness, slicer execution,
structural analysis, motion planning and physical acceptance remain follow-up work.

Next acceptance work: install a real slicer and verify G-code round trips against an
explicit printer configuration; test Linux/Windows; add reliable thickness algorithms
with analytic/adversarial fixtures; perform real prints and physical assembly/drop/
cleaning tests. Keep unsupported fields explicit until then.
