# Day 3 — Tue 8 Dec 2026

Phase 2. Milestone: **M2**. (The plan had this on Tue 24 Nov; it moves to today.)

Order: NN1 (08:00), NN2, NN3.

---

## NN1 — Interview drill (~1.5 h)

**Where:** `python_study/day3/`

Use the loop from CURRICULUM.md: try first → one source → close it → rewrite from blank.

**a) LeetCode 238 Product of Array Except Self (Medium)** → `lc_238.py`. 25 min, no hints. Top comment: `# time: Xm, solved alone: yes/no, idea: <one line>`, plus time and space complexity.
- **What it asks:** `out[i]` = the product of every number except `nums[i]`, in O(n), **without division**.
- **Follow-ups an interviewer would ask:** why does the problem ban division (what breaks with one zero in the input? with two)? Can you do it with O(1) extra space, not counting the output array?
- **Learn from (only if stuck after 25 min):** the problem's video on [neetcode.io/practice](https://neetcode.io/practice).

**b) Generators ladder** → `gen.py` + `test_gen.py`. ~50 min. Played as a live mock: I give one part at a time, you talk through the approach before coding.

What a generator is for: it produces values **one at a time, only when asked**, so it can walk a stream that is too big for memory or never ends (a price feed, a 1 GB log). A list builds everything first; a generator builds nothing until you call `next()`.

- **Part 1: `chunked(it, n)`.** Takes any iterable and yields tuples of `n` items; the last chunk may be shorter. `chunked(range(7), 3)` → `(0, 1, 2)`, `(3, 4, 5)`, `(6,)`. **What it's for:** batching, e.g. inserting 1,000 rows per database call instead of one at a time. Rules: `n < 1` raises `ValueError`, and it must work on an infinite iterator (`itertools.count()`). The test takes the first 3 chunks of `count()` and must not hang.
- **Part 2: `sliding_window(it, n)`.** Yields every run of `n` consecutive items: `sliding_window(range(5), 3)` → `(0, 1, 2)`, `(1, 2, 3)`, `(2, 3, 4)`. Fewer than `n` items yields nothing. **What it's for:** moving averages and rolling windows over a price stream. Rule: **O(1) work per step**, so use a `deque(maxlen=n)`, not slicing a list (slicing copies `n` items each step). Follow-up: why does `maxlen` make the deque drop the oldest item for you?
- **Part 3: a lazy pipeline.** `parse(lines)` → `only(rows, symbol)` → `vwap(rows)`, each a generator or a function that consumes one, over a CSV of trades `ts,symbol,price,qty`. `vwap` = Σ(price × qty) / Σqty. **What it's for:** this is how you process a file bigger than RAM: one line flows through all three stages before the next is read. Write `make_trades.py` to generate the file (a `--mb` flag; 50 MB for tests, 1,000 MB for the proof). **Proof of "flat memory":** peak memory from `tracemalloc` (or `resource.getrusage(...).ru_maxrss`) is about the same at 50 MB and 1 GB. Write both numbers at the bottom of `gen.py`. Follow-up: what single line, added anywhere in the pipeline, would make memory grow with the file (hint: `list(...)`)?
- **Learn from (only after trying):** Fluent Python 2nd ed., ch. 17 *Iterators, Generators, and Classic Coroutines*; the recipes at the bottom of [`itertools`](https://docs.python.org/3/library/itertools.html#itertools-recipes) (`batched`, `sliding_window`).

---

## NN2 — feed-recovery M2: publisher + 1 subscriber (~3 h)

**Where:** `runake25/feed-recovery` → `feed/config.py`, `feed/net.py`, `feed/pub.py`, `feed/sub.py`, and their tests.

**The point of M2, in plain words:** M1 turned messages into bytes. M2 makes the bytes move. The publisher changes its book every 10 ms and sends each change as one UDP `Diff`. One subscriber gets a starting copy of the book, applies every `Diff`, and at the end its book hash must equal the publisher's at the same seq. No faults yet: nothing is dropped on purpose.

**Read first (in `feed-recovery/GUIDE.md` v2.5).** The first row is the important one: it explains what every function below is for.
| What | Where |
|---|---|
| **M2: what you are building**: why M2 needs a snapshot, one run step by step, why Subscribe comes before SnapReq, every file and function with its purpose | §9 "M2: what you are building", lines 288–337 |
| Which transport carries what, and why UDP can't stall on a slow reader | §3, lines 60–78 |
| Every tick sends a datagram; what an epoch is | §5, lines 126–127 |
| The parameters and invariants `config.py` enforces | §5 "Parameters", lines 148–162 |
| Who sends each message and what the receiver does with it | §6 "What each message is for", lines 196–211 |
| The frame reader (`readexactly(4)` → `frame_length` → `readexactly(len)`) | §6 "Codec rules settled in M1", lines 213–219 |
| The state machine: INIT, SYNCING and LIVE are M2's part of it; what "pure `step`" means | §7, lines 223–254 |
| The tick loop: sleep until `start + k × interval`, count missed ticks | §11, line 368 |
| What "done" means | §9 table, row M2, line 276 |

**Learn from (tools):** [asyncio Streams](https://docs.python.org/3/library/asyncio-stream.html) (`start_server`, `open_connection`, `readexactly`, `drain`) for TCP; [Transports and Protocols](https://docs.python.org/3/library/asyncio-protocol.html) (`create_datagram_endpoint`, `DatagramProtocol.datagram_received`, `transport.sendto`) for UDP. The repo has no `pytest-asyncio`: async tests call `asyncio.run(...)` inside a normal test function.

**Build, in this order** (one step at a time with the tutor; run the tests after each). Each step says what the piece is **for**.

1. **`config.py`: `Config` + `ConfigError`.** *For:* one place for every number in §5, so no magic numbers hide in `pub.py`, and a config that would loop forever (trap 2) can't even be built. A frozen dataclass whose defaults are the §5 "Start" column, plus host and ports (port 0 = "OS, pick a free one", which tests need). `__post_init__` raises `ConfigError(ValueError)` naming the broken rule: `max_gap > ttl / tick`, `ring_depth >= 2 * max_gap`, `27 + 17 * max_diff_entries <= MAX_DATAGRAM`, and a tick greater than 0.
2. **`net.py`: `read_frame(reader)`.** *For:* every TCP message on both sides arrives through this one function, so M1's framing rule lives in one place. `readexactly(4)` → `frame_length()` → `readexactly(len)` → return the payload.
3. **`pub.py`: `Publisher`, `tick()`, `snapshot_frame()`, no sockets yet.** *For:* `tick` is the heart of the feed: next diff → apply to the book → `seq += 1` → encode → `sendto` each subscriber, and every 100 seqs store `checkpoints[seq] = book.hash`. It is synchronous (no `await`) so a snapshot can never catch half a tick. `snapshot_frame()` is the whole book as one `Snapshot` frame. Test `tick` with a fake transport: any object with a `sendto(data, addr)` method that records its calls.
4. **`sub.py`, pure part: `Sub`, the events and action, `step`, `_apply`, `_load_snapshot`, `advance`.** *For:* every decision the subscriber makes, with no sockets, so you can test it with scripted events in microseconds. `step` changes `sub` in place and returns a list of actions (GUIDE §7 says why it doesn't copy). M2 covers INIT → SYNCING → LIVE, duplicates, and "any gap → snapshot" (M4 replaces that with resend).
5. **`pub.py` with sockets: `run()`, `handle_control()`, `handle_snapshot()`, `start()`.** *For:* `run` is the clock (tick `k` due at `start + k × interval`, late ticks counted, never skipped); `handle_control` is how the publisher learns where to send (Subscribe → Hello) and notices a subscriber leaving; `handle_snapshot` gives a joiner its starting book.
6. **`sub.py`, I/O shell: `DiffProtocol`, `Subscriber.run()`, `Subscriber.fetch_snapshot()`.** *For:* the only code that touches sockets. It turns network events into `step` events and carries out the actions `step` returns. `fetch_snapshot` runs as a task because the UDP callback is synchronous and can't `await`.
7. **`tests/test_m2_loopback.py`.** *For:* this is the done-when. One publisher and one subscriber in one event loop on `127.0.0.1` for `M2_SECONDS` (default 2), then compare hashes. Run it once with `M2_SECONDS=60`.
8. **Green:** `pytest`, `ruff check .`, `mypy --strict feed/`. Update the M2 row in `ARCHITECTURE.md`.

Steps 1–4 are pure code and should land today. Steps 5–7 are the socket half and may spill into tomorrow; GUIDE §9 budgets 2–4 evenings per milestone.

**Done when (GUIDE v2.5, M2):** Publisher + 1 subscriber, control session + UDP stream, no faults: hashes match for a 60 s run.

**Tests that must exist and pass:**
1. `test_config.py`: the defaults build; breaking each invariant (MaxGap too small, ring too shallow, too many diff entries) raises `ConfigError` with a message that names the rule.
2. `test_net.py`: `read_frame` on an `asyncio.StreamReader` fed one frame returns its payload; a bad `len` raises `WireError` before the body is read; a connection that closes mid-frame raises `asyncio.IncompleteReadError`.
3. `test_pub.py` (fake transport, no sockets): seq goes 1, 2, 3; every recorded datagram decodes with the right epoch and seq; applying the decoded diffs to a book seeded by a same-seed generator gives `pub.book.hash`; one datagram per subscriber per tick; zero subscribers still ticks; `checkpoints` has seq 100 after 100 ticks; `snapshot_frame()` decodes to `pub.book.levels` at `pub.seq`.
4. `test_sub.py` (scripted `step`, no sockets):
   - `Start` → one `SendSnapReq(0)` and SYNCING.
   - Diffs in SYNCING are stored, not applied.
   - Snapshot at S, with pending S−1 … S+3 → `expected == S + 4`, LIVE, and the hash equals a book that applied the same diffs.
   - A level missing from the snapshot does not survive the load.
   - LIVE duplicate → dropped and counted.
   - LIVE gap → `unplanned_gaps == 1`, `SendSnapReq`, SYNCING.
   - `SessionClosed` → INIT.
   - A level written straight into `_levels` is caught by the 100-seq self-check.
5. `test_m2_loopback.py`:
   - the final hashes are equal, and so is every checkpoint seq both sides recorded;
   - the subscriber is LIVE, with `unplanned_gaps == 0` and `integrity_errors == 0`;
   - it prints `missed_ticks`.

**Proof:** pushed to feed-recovery; `M2_SECONDS=60 pytest tests/test_m2_loopback.py` passes; `pytest`, `ruff check .`, `mypy --strict feed/` all green. Put the 60 s run's final seq and `missed_ticks` in your commit message.

**Out of scope today:** the ring and retransmit (M4), the dropper (M4), a changing epoch and `min_epoch` (M5), the snapshot cost (M5), the cache (M6), reports and the checker (M3), `cmd/` and subfleet processes (M3).

---

## NN3 — Systems 5: TCP, UDP & multicast (~1 h)

**Where:** `python_study/day3/systems.md` + `udp_demo.py` + `tcp_rtt.py`

**Why today:** this is the theory under M2. Every answer below shows up in feed-recovery, and "why UDP for market data?" is a standard interview question for these firms.

**Read:** [Beej's Guide to Network Programming](https://beej.us/guide/bgnet/) ch. 1–6 (skim the C; the ideas are what matter), then the [MoldUDP64 spec](https://m.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/moldudp64.pdf) (short).

**Experiments** (numbers go in `systems.md`):
1. **`udp_demo.py`: `sendto` never waits.** A receiver binds a UDP socket and then sleeps without reading; a sender fires 100,000 small datagrams at it. Time the sender (it finishes at full speed), then let the receiver drain and count what arrived. Record sent vs received and the receive buffer size `getsockopt(SO_RCVBUF)` reports. This is GUIDE §3's "a slow reader can't stall UDP", measured.
2. **`tcp_rtt.py`: Nagle's algorithm.** A TCP echo server and a client that does write–write–read (two small writes, then wait for the reply) 1,000 times. Measure the round trip p50 and p99 with `TCP_NODELAY` off, then on. Explain the gap (Nagle on the sender plus delayed ACK on the receiver).

**Answer in `systems.md`, a few sentences each, as if asked in an interview:**
1. What does TCP guarantee that UDP doesn't? What does UDP give you in exchange?
2. The three-way handshake: what is each step for, and why not two?
3. Nagle and `TCP_NODELAY`: what each does, and why a trading system turns Nagle off.
4. Why do exchanges send market data over UDP multicast instead of TCP? (One send reaches every reader; no slow reader can stall the sender.)
5. MoldUDP64: how does a client notice a lost packet, and how does it get it back? Map each part to feed-recovery (sequence numbers → `seq`, retransmission server → M4, and so on).

---

Push as you go. Unpushed work doesn't count.
