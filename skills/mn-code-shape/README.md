# mn-code-shape — patched skill

Install by merging this directory into your existing `mn-code-shape` skill
folder. For Claude Code, common locations are `~/.claude/skills/mn-code-shape/`
(personal) or `.claude/skills/mn-code-shape/` (project). Preserve any existing
resources not supplied here. Review the diff before replacing SKILL.md.

The original name, companion-only restriction, disable-model-invocation flag,
ask-versus-tell boundary and original design defaults are retained. Added an
equation-oriented section and an on-demand resource index. This is not a new
standalone instruction to explore or modify projects. It still relies on your
existing mentor, companion and docstring instructions.

The Python examples are original teaching examples. `force_balance.py` needs
NumPy; run it with `python examples/force_balance.py` from this folder if you
want to check the analytical example. `mujoco_snapshot.py` is a limited,
version-sensitive extraction example and does not implement every version's
passive subfields, armature, inverse dynamics, or the full B2-Z1 recorder.
Read the matching reference before adapting it.

Validation: original skill compared by unified diff; frontmatter parsed;
relative resource links checked; Python examples syntax-checked; NumPy example
executed. MuJoCo execution and integration into your actual skill host/repository
not tested (MuJoCo and your full repository are not available in this runtime).
