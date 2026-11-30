# Day 2 — Mon 30 Nov 2026

Phase 1 sprint. Milestone: **M1**. (The plan had this on Mon 23 Nov; it moves to today.)

Order: NN1 (08:00), NN2, NN3, then Shizuku only if the three are green.

---

## NN1 — Interview drill (~1.5 h)

**Where:** `python_study/day2/`

Use the loop from CURRICULUM.md: try first → one source → close it → rewrite from blank.

**a) LeetCode 347 Top K Frequent Elements (Medium)** → `lc_347.py`. 25 min, no hints. Top comment: `# time: Xm, solved alone: yes/no, idea: <one line>`, plus time and space complexity. Follow-ups an interviewer would ask: heap (`O(n log k)`) vs bucket sort (`O(n)`) — when is each better? What if the input is a stream you can't hold in memory?
- **Learn from (only if stuck after 25 min):** the problem's video on [neetcode.io/practice](https://neetcode.io/practice).

**b) Memo ladder (Jane Street's own example)** → `memo.py` + `test_memo.py`. ~50 min.
- **Part 1:** `@memoize` on a slow `int -> int` function, cached in a dict, metadata kept with `functools.wraps`. A test counts calls to the wrapped function: the second call with the same argument must not reach it.
- **Part 2:** `@memoize(maxsize=N)` bounds the cache to N entries with **FIFO** eviction in O(1) per call (no `list.pop(0)`, no scanning for the oldest). `maxsize < 1` raises `ValueError` at decoration time, same as the timer's bad unit. Test: fill N keys, add one more, and the first key is recomputed while the others are not.
- **Part 3:** a test that shows FIFO is wrong for hot keys: a key you hit between every new insertion still gets evicted once it's the oldest. Then, in a comment at the bottom of `memo.py`, two or three sentences: what LRU does differently on a hit, and what data structure gets both the lookup and the "move to most recent" in O(1). (You build that LRU on Day 6.)
- Follow-up an interviewer would ask: does memoizing a recursive `fib` speed up the inner calls too? Why (what name does the recursive call look up)?
- **Learn from (only after trying):** Fluent Python 2nd ed., ch. 9 *Decorators and Closures*; [Jane Street's write-up of this exact ladder](https://blog.janestreet.com/what-a-jane-street-dev-interview-is-like/).

---

## NN2 — feed-recovery M1: `wire.py` codecs (~3 h)

**Where:** `runake25/feed-recovery` → `feed/wire.py`, `tests/test_wire.py`.

**Read first (in `feed-recovery/GUIDE.md`):**
| What | Where |
|---|---|
| Every layout: the UDP `Diff` datagram and the nine TCP frames | §6 "Wire format", line 165 |
| `Diff` size `27 + 17 * n`, and how `ResendResp` embeds raw datagrams | §6, lines 169–191 |
| The 1,200-byte datagram cap and max 10 diff entries | §5 "Parameters", line 157 |
| What "done" means | §9 table, row M1, line 247 |
| Codecs in the tests that stay green; dataclasses with `slots=True` for messages | §14, lines 330–338 |

**Learn from (tools):** [`struct`](https://docs.python.org/3/library/struct.html) (`Struct`, `pack_into`, `unpack_from`, `calcsize`), [Hypothesis quick start](https://hypothesis.readthedocs.io/) (`@given`, `st.integers(min_value=..., max_value=...)`, `st.lists`, `st.builds`, `st.binary`).

**You pick the names** (no tests exist yet). Keep them consistent with `feed/book.py`: reuse `Side`, `LevelChange` and `Diff` from there, and make each message a `@dataclass(frozen=True, slots=True)`.

**Build, in this order** (one step at a time with the tutor; run the tests after each):
1. **Layouts.** One pre-compiled `struct.Struct('<...')` per fixed part, built once at module level. Check `Struct.size` against the GUIDE: the `Diff` header is 27 bytes, each entry is 17.
2. **One error type.** A `WireError(ValueError)` that every decoder raises. A raw `struct.error`, `IndexError` or bad enum value must never escape a decoder.
3. **UDP `Diff` datagram.** `encode` takes `epoch`, `seq`, `sched_ns` and a `Diff`; `decode` returns them back. The decoder rejects: a wrong `type` byte, fewer bytes than the header, a length that isn't exactly `27 + 17 * n` (truncated **or** trailing bytes), and a side that isn't a `Side`. The encoder rejects anything over 1,200 bytes.
4. **TCP frame.** `len:u32 | type:u8 | body`, where `len` counts type + body. Pick the type codes (an `IntEnum`) and write them in a comment. Decide a max frame length and reject a bigger `len` **before** reading the body; write down the number and why (a 1,000-level-per-side snapshot is about 34 KB).
5. **Fixed-size frames:** `Subscribe`, `Hello`, `ResendReq`, `SnapReq`, `PubReport`, `Cut`.
6. **Counted frames:** `Snapshot` (`n` levels), `Report` (`k` entries), and `ResendResp` (`status`, then `count` raw `Diff` datagrams back to back). For `ResendResp`, read each embedded datagram's `n` to find its end, and check the cursor lands exactly on the end of the frame. Decide whether it returns raw `bytes` or decoded diffs, and say why in a comment.
7. **Green:** `pytest`, `ruff check .`, `mypy --strict feed/`. Update the M1 row in `ARCHITECTURE.md`.

**Done when (GUIDE v2.3, M1):** Round-trip tests pass. Hypothesis property tests on every decoder pass. Truncated input, oversized input, trailing bytes, and a wrong `count` raise clean errors. The encoder rejects datagrams over 1,200 bytes.

**Tests that must exist and pass** (in `tests/test_wire.py`):
1. Round trip for every message type: `decode(encode(msg)) == msg`, including a `Diff` with 0 entries (heartbeat tick) and with 10.
2. Hypothesis round trip for every message, with generated values at the edges of each field's range (`u64` max, negative `i64` for `sched_ns`).
3. Hypothesis fuzz: any `st.binary()` fed to each decoder either decodes or raises `WireError`, nothing else.
4. Truncation: every prefix of a valid encoding (`buf[:i]` for all `i < len(buf)`) raises `WireError`.
5. Trailing bytes: a valid encoding plus one extra byte raises `WireError`.
6. Wrong count: `n`, `k` or `count` one higher or lower than the bytes present raises `WireError`.
7. Oversized: a frame whose `len` is above your max raises `WireError` without reading the body; a `Diff` that would encode to more than 1,200 bytes is rejected by the encoder.
8. A `ResendResp` built from raw encoded `Diff` bytes, concatenated unchanged, decodes back to the same diffs (this is the zero-reserialization path from §5).

**Proof:** pushed to feed-recovery; `pytest`, `ruff check .`, `mypy --strict feed/` all green. Put the number of Hypothesis examples run in your commit message.

**Out of scope today:** sockets, asyncio, the publisher. Just bytes in, bytes out.

---

## NN3 — Story 2: backfill from hours to under 30 s (~30 min)

**Where:** `python_study/day2/stories.md`

STAR, ≤ 2 minutes out loud, real numbers:
- **S:** What was being backfilled, how much data, and how long it took before. Who was waiting on it?
- **T:** What were you personally responsible for?
- **A:** What you changed to get it under 30 s. Name the bottleneck you found and how you found it (measured, not guessed). One decision you made and the alternative you rejected.
- **R:** The before and after numbers, and what that let people do that they couldn't before.

Then say it out loud once, timed, and write the time at the bottom.

---

## Shizuku (15:00–17:00, tracked, not scored)

Build the recorder for the source in `docs/PROBE_NOTES.md`: fetch → SHA-256 of the raw response → append to an append-only Bronze file. Every record carries `event_time` (from the source) and `ingestion_time` (your clock). Never overwrite or edit a Bronze record.

---

Push as you go. Unpushed work doesn't count.
