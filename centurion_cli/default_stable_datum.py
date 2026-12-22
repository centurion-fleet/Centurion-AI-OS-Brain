"""The template for ``~/.centurion/state/stable-datum.md``.

The stable datum is the one datum a Centurion aligns everything else to.  It
lives beside MEMORY.md but outside it, so the memory curator — which only ever
rewrites MEMORY.md — cannot demote or evict it.

Seeded once, on first run, with empty slots.  While the file still matches
this template it is NOT injected into the prompt (see
``agent.prompt_builder.build_stable_datum_prompt``); the moment the owner
writes their own lines it is read first, every session.
"""

DEFAULT_STABLE_DATUM_MD = """# STABLE DATUM — the point everything else aligns to

Read this first, every session. Written and changed only on the owner's word.
Seven lines. Not a summary of the brain — the datum that makes the rest alignable.

1. **Owner** — <who the owner is; how they want to be spoken to>
2. **Entity** — <the company or entity this operation runs through>
3. **Mission (primary)** — <one sentence: what this exists to build>
4. **Locked model** — <the committed commercial facts — prices, tiers, terms — with the date they were fixed>
5. **Invariants** — never harm · never deceive · never enslave · never print a secret
6. **Focus (as at <date>)** — <what the next 30 days is for>
7. **Present** — <where the current plan or thread is recorded>

## The datum hierarchy — which datum is the stable one

When data conflict, align by this order. Highest authority first; never align to a
lower layer when a higher one can be obtained.

1. **The owner's word** — a stated decision, instruction or ruling.
2. **Live observation** — the system read back, the endpoint answered, the test run.
3. **The locked, dated source** — the model, the ladder, the register, the price list.
4. **The primary texts** — the reference set the owner holds as the base.
5. **Reports, notes, briefs, memory entries** — a claim, not a state.
6. **The open field — the web, other people's commentary** — the confusion itself.

Three rules: **read down, align up** · **singular** (one datum, not a consensus) ·
**the test is alignment** — if the confusion does not move, it is a false stable
datum; take the next candidate and say which layer it came from.
"""
