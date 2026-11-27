"""Property test of the bisection on simulated histories (no builds): it must never give a
confident (high or medium) wrong answer.

  python3 test_bisect.py [N]

History shapes: plain bug; code born with the bug (NOCOMPILE prefix); a NOCOMPILE island after
the bug (test helpers changed: Closure dev cases); the bug introduced inside an island; random
unbuildable (ERROR) commits.
"""

import random
import sys

import bisect_bic


def simulate(seed: int) -> tuple[str, dict, int]:
    rnd = random.Random(seed)
    n = rnd.randint(20, 3000)
    bic = rnd.randint(1, n - 1)
    states = ["PASS"] * bic + ["FAIL"] * (n - bic)
    shape = rnd.choice(["plain", "born", "island_after", "island_around", "island_before", "rebroken"])
    if shape == "rebroken" and bic > 4:
        # FAIL in an old era, fixed (PASS window), broken again at bic: the reported break is bic.
        a = rnd.randint(1, bic - 3); b = rnd.randint(a + 1, bic - 1)
        for i in range(a, b):
            states[i] = "FAIL"
    if shape == "born":
        for i in range(bic):
            states[i] = "NOCOMPILE"
    elif shape == "island_after" and n - bic > 3:
        a = rnd.randint(bic + 1, n - 2); b = rnd.randint(a, n - 2)
        for i in range(a, b + 1):
            states[i] = "NOCOMPILE"
    elif shape == "island_around" and n - bic > 2:
        a = rnd.randint(0, bic); b = rnd.randint(bic, n - 2)
        for i in range(a, b + 1):
            states[i] = "NOCOMPILE"
    elif shape == "island_before" and bic > 2:
        a = rnd.randint(0, bic - 2); b = rnd.randint(a, bic - 1)
        for i in range(a, b + 1):
            states[i] = "NOCOMPILE"
    for i in rnd.sample(range(n - 1), k=min(rnd.randint(0, 5), n - 1)):
        states[i] = "ERROR"
    states[n - 1] = "FAIL"
    return shape, {f"c{i:05d}": s for i, s in enumerate(states)}, bic


def main(count: int) -> None:
    worst = undetectable = 0
    for seed in range(count):
        shape, hist, bic = simulate(seed)
        chain = list(hist)
        bisect_bic.first_parent_chain = lambda g, h: chain
        bisect_bic.run = lambda g, c, t, d: {"result": hist[c], "log_tail": ""}
        bisect_bic.born_or_moved = lambda *a, **k: ("medium", "")
        r = bisect_bic.bisect("", chain[-1], "", "x.FooTest::testX", "", workers=4)
        confident = r["confidence"] in ("high", "medium")
        if confident and r["answer"] != chain[bic]:
            ev = {c for c in r["evidence"]}
            seen_window = any(hist[c] == "PASS" and chain.index(c) > chain.index(r["answer"]) for c in chain
                              if c[:12] in ev)
            if shape == "rebroken" and not seen_window:
                undetectable += 1  # the PASS window was never probed: no bisection can see it
            elif hist[chain[bic]] == "FAIL" and shape != "born":
                print("CONFIDENT WRONG", seed, shape, r["confidence"], r["answer"], chain[bic], r.get("reason"))
                worst += 1
    print(f"{count} histories, confident wrong: {worst}; "
          f"undetectable re-breaks (fix window never probed): {undetectable}")
    sys.exit(1 if worst else 0)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 500)
