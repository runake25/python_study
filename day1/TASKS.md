# Day 1 — Sat 21 Nov 2026

Phase 1 sprint. Milestone: **M0**.

You lost the morning, so the order is NN2 first (it's the one with a deadline), then NN1, then NN3. Shizuku only if the three are green.

---

## NN2 — feed-recovery M0: `book.py` (do this first, ~3 h)

**Where:** `runake25/feed-recovery` → `feed/__init__.py`, `feed/book.py`, `tests/test_book.py`.

> **Updated 30 Nov for GUIDE v2.3.** The spec is `GUIDE.md`, which now holds every decision and its reason. `ARCHITECTURE.md` lists only open questions and milestone status.

**Read first (in `feed-recovery/GUIDE.md`, all in §5 unless stated):**
| What | Where |
|---|---|
| **The hash formula** `H = Σ h(side, price, qty) mod 2^64`, the `& 0xFFFF…` wrap, when to do a full recompute | §5 "Incremental book hash", line 126 |
| The four `set_level` cases, `MappingProxyType`, no `await` | §5 "One choke point", line 127 |
| The 100-tick self-check | §5 "Self-check", line 140 |
| What "done" means | §9 table, row M0, line 245 |
| Traps | §12 traps 1 (`hash()` is randomized), 7 (deep levels), 14 (choke point), line 310 |
| Feed generator rules | §2 "Generator rules", line 39 |

**Learn from (tools):** [`hashlib` BLAKE2](https://docs.python.org/3/library/hashlib.html#blake2) for the 8-byte digest (`digest_size=8`), [`struct`](https://docs.python.org/3/library/struct.html) for packing a level, [`types.MappingProxyType`](https://docs.python.org/3/library/types.html#types.MappingProxyType), `random.Random(seed)` for the seeded generator.

**The names are already fixed by `tests/test_book.py`.** It imports `BID`, `ASK`, `OrderBook`, `FeedGenerator` and uses `book.levels`, `book._levels`, `book.hash`, `book.full_hash()`, `book.set_level()`, `book.apply()`, `gen.seed_book(book)`, `gen.next_diff()`, `gen.mid`, `gen.top`, `gen.depth`, and `FeedGenerator(seed, depth=..., top=...)`. The class is named `OrderBook` (decided 26 Nov; the tests were updated to match).

**Build, in this order** (one step at a time with the tutor; run the tests after each):
1. **Book state.** What a new, empty `OrderBook` stores, and the starting value of each piece. Integer prices (ticks) and quantities, **no floats**.
2. **`h(side, price, qty)`.** Pack with the pre-compiled `struct.Struct('<Bqq')`, then 8-byte `blake2b`, read as an unsigned 64-bit int. Hash the *level*, never the diff.
3. **`set_level(side, price, qty)`.** The only writer of `_levels`. Four cases: new, update (equal qty → return early), delete, delete-missing (return early). Every hash update is wrapped with `& 0xFFFFFFFFFFFFFFFF`. No `await`. Decide what a bad side or `qty < 0` does (the tests expect `ValueError`).
4. **`full_hash()` and `levels`.** Recompute from scratch over all levels; expose `_levels` only as a read-only `MappingProxyType`; make the class a `@dataclass(slots=True)`.
5. **`FeedGenerator(seed)`.** Fixed mid, 1,000 levels per side seeded via `seed_book`; `next_diff()` returns a `Diff` of 1–10 **distinct** levels, **only within the top 20 per side** (GUIDE §2). Same seed → same sequence.
6. **`apply(diff)`.** Goes through `set_level` only.
7. **Green:** `pytest`, `ruff check .`, `mypy --strict feed/`.

**Done when (GUIDE v2.2, M0):** After 100k diffs, the incremental hash equals a full recompute at every step; same-seed determinism and different-seed divergence tests pass; direct external writes via the read-only view raise `TypeError`, and a test mutating `_levels` directly is caught by full recompute.

**Tests that must exist and pass** (all already in `tests/test_book.py`):
1. 100k diffs from a seeded generator: `book.hash == book.full_hash()` after every diff.
2. Same seed twice → identical final hash. Different seed → different hash.
3. Applying the same diff twice is harmless (absolute values); setting the same qty is a no-op.
4. Deep levels (beyond top 20) never change after startup.
5. Writing through `book.levels` raises `TypeError`.
6. Writing `book._levels` directly makes `book.hash != book.full_hash()` (the self-check would catch it).
7. Uses `blake2b`, never built-in `hash()` (trap 1): the hash of a fixed book is a hard-coded constant, stable across processes.

**Proof:** pushed to feed-recovery; `pytest`, `ruff check .`, `mypy --strict feed/` all green. Put the 100k-diff test's runtime in your commit message.

**Out of scope today:** wire format, sockets, anything async. Just the book.

---

## NN1 — Interview drill (~1 h)

**Where:** `python_study/day1/`

Use the loop from CURRICULUM.md: try first → one source → close it → rewrite from blank.

**a) LeetCode 49 Group Anagrams (Medium)** → `lc_49.py`. 25 min, no hints. Top comment: `# time: Xm, solved alone: yes/no, idea: <one line>`, plus time and space complexity. Follow-up an interviewer would ask: what key would you use if the strings were very long, and what does sorting each string cost vs counting letters?
- **Learn from (only if stuck after 25 min):** the problem's video on [neetcode.io/practice](https://neetcode.io/practice).

**b) Timer ladder** → `timer.py` + `test_timer.py`. ~35 min.
- **Part 1:** `@timer` works on any signature (positional, keyword, defaults), returns the result unchanged, keeps `__name__`/`__doc__` via `functools.wraps`, uses `time.perf_counter_ns()`.
- **Part 2:** still records the time when the function raises, then re-raises the same exception.
- **Part 3:** `@timer(unit="ms")` with arguments; an unknown unit raises `ValueError` at decoration time, not at call time.
- Tests: result passthrough, metadata kept, exception path timed and re-raised, bad unit raises. Inject the clock or capture output so tests don't depend on real timing.
- **Learn from (only after trying):** Fluent Python 2nd ed., ch. 9 *Decorators and Closures* (the sections on closures and parameterized decorators); [`functools.wraps`](https://docs.python.org/3/library/functools.html#functools.wraps).
- You'll rewrite this cold on Sunday.

---

## NN3 — Story 1: the options risk engine (~30 min)

**Where:** `python_study/day1/stories.md`

STAR, ≤ 2 minutes out loud, real numbers:
- **S:** What did Premialab's clients need, and what was missing before?
- **T:** What were you personally responsible for?
- **A:** What you built: MSCI methodology, Greeks, PnL, VaR / CVaR, 200K+ securities a day. One hard technical decision and why you made it.
- **R:** Who used it (25+ institutional funds) and what changed for them. A number.

Then say it out loud once, timed, and write the time at the bottom.

---

## Shizuku (15:00–17:00, tracked, not scored)

Pick the first source. Write `docs/PROBE_NOTES.md` in shizuku: endpoint, rate limit, auth (must be public and unauthenticated), the immutable primary key, and what `event_time` is for this source.

---

Push as you go. Unpushed work doesn't count.
