#!/usr/bin/env python3
"""Prints the README tables from ../results. Standard library only."""
import collections, json, os, statistics as st

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
ITEMS = ("long", "koprose", "code", "one", "web")


def rows(name):
    with open(os.path.join(R, name), encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def write_speed(rs, label):
    """Total tokens / total time over all runs, and the mean time of one verify step."""
    by = collections.defaultdict(list)
    for r in rs:
        by[r["item"]].append(r)
    speed, step = [], []
    for it in ITEMS:
        ms = sum(r["gen"] / r["tok_s"] * 1000 for r in by[it])
        speed.append(sum(r["gen"] for r in by[it]) / ms * 1000)
        step.append(ms / sum(r["gen"] / r["tau"] for r in by[it]))
    print(f"{label:28} n={len(by['long'])} tok/s " + " / ".join(f"{x:.1f}" for x in speed) + "   step ms " + " / ".join(f"{x:.1f}" for x in step))


ws, night, p12 = rows("glimmer-write-speed.jsonl"), rows("glimmer-p11-overnight.jsonl"), rows("glimmer-p12-read-speed.jsonl")
print("Glimmer write speed: " + " / ".join(ITEMS))
write_speed([r for r in ws if r["engine"] == "old"], "v0.7.0")
write_speed([r for r in ws if r["engine"] == "new"], "patches 1-7")
write_speed([r for r in night if r["kind"] == "speed"], "patches 1-11")
write_speed([r for r in p12 if r["kind"] == "speed" and r["v"] == "b"], "patches 1-12, batch 512")
write_speed([r for r in p12 if r["kind"] == "speed" and r["v"] == "c"], "patches 1-12, batch 1024")

print("\nGlimmer read time (s), median: a = patches 1-11, b = + tap tail, c = + batch 1024")
for t in ("t30", "t100", "t400"):
    v = {k: [r for r in p12 if r["kind"] == "time" and r["text"] == t and r["v"] == k] for k in "abc"}
    print(t, v["a"][0]["prompt"], "tokens", {k: (st.median(r["read_s"] for r in x), f"n={len(x)}") for k, x in v.items()})

print("\nGlimmer repeated reads that differ from the majority")
for r in rows("glimmer-read-race.jsonl"):
    if r["kind"] == "pf":
        print("before fix" if r["phase"] < 4 else "after fix ", f"LEAN={r['lean']} text {r['text']}: {r['bad']}/{r['n']}")
for e, name in (("ga0", "v0.7.0"), ("p10", "patches 1-10, LEAN=0")):
    c = collections.defaultdict(collections.Counter)
    for r in night:
        if r["kind"] == "read" and r["engine"] == e:
            c[r["text"]][r["md5"]] += 1
    print(name, {t: f"{sum(x.values()) - x.most_common(1)[0][1]}/{sum(x.values())}" for t, x in c.items()})

c = collections.Counter()
for r in night:
    if r["kind"] == "score":
        c[r["engine"], r["key"].split("/")[0], "ok"] += r["ok"]; c[r["engine"], r["key"].split("/")[0], "n"] += 1
print("\nScores (ga = v0.7.0, na = patches 1-11)", {f"{e} {s}": f"{c[e, s, 'ok']}/{c[e, s, 'n']}" for e, s, k in sorted(c) if k == "n"})

print("\nQwen4 median tok/s: " + " / ".join(ITEMS[:4]))
for r in rows("qwen4-settings.jsonl"):
    print(f"{r['run']:11}", " / ".join(f"{st.median(r[k]):.1f}" for k in ITEMS[:4]), "| 100k first answer", r["doc100k_ttft"], "s | KMMLU", r["kmmlu"])

print("\nNano, follow-up answer after a long document")
for r in rows("nano-dsa-split.jsonl"):
    if "follow_tps" in r:
        print(f"{r['run']:18} {r['prompt']} tokens: first {r['first_tps']} follow {r['follow_tps']} tok/s, first token {r['first_s']} s")
