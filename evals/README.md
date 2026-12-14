# Agent evaluation protocol

Run each prompt with Codex and Claude Code, with and without the skill/framework,
using fresh comparable environments and identical printer profiles, time limits and
reference assets. Record model/version, environment, prompt, tokens, elapsed time to
first valid geometry and first printable artifact, iterations, regenerated infrastructure
lines, geometric and manufacturing checks, and observed errors. Do not infer savings
without measured paired trials. Human reviewers independently rate aesthetics, assembly,
cleanup, physical print success and durability; record printer/material/settings and
report untested items as unverified. Ordinary tests require no model API.

Prompts (supply personalization/reference images where indicated):

1. Create a personalized geometric ornament with a reinforced hanging point.
2. Create an intricate radial snowflake with printable connected features.
3. Create a hollow twisted mathematical sculpture with an accessible interior.
4. Create an original organic biomimetic household object with a useful function.
5. Create a nested decorative structure containing an independently printable miniature.
6. Create a three-color assembly for a single-color FDM printer, with separate parts.
7. Create a functional interlocking assembly with toleranced mating features.
8. Interpret a supplied reference image and written size/material constraints in original geometry.
9. Create a maritime-inspired openwork egg containing an original miniature ship and waves;
   parts must be independently printable and assembled by hand.

For each run retain scripts, manifests, reports, previews, logs and any failed iterations.
Rubric: schema validity; actual measured dimensions; topology and collision reports;
explicit support/fit assumptions; human assembly feasibility; visual quality (1–5);
physical print and drop outcomes if performed. Count limitations and failure cases;
never treat mesh watertightness as a printability or durability certificate.
