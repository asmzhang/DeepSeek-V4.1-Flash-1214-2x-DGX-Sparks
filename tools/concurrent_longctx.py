#!/usr/bin/env python3
# N 条 ~CTX token 长上下文并发——池子终极一测：看 generation_tokens 爬到几成、吞吐/内存/队列扛不扛。
# 用法：cd <kit> && python3 tools/concurrent_longctx.py   （N/CTX/DEC/URL 环境变量可调）
import sys, os, json, time, threading, statistics, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench

URL = os.environ.get("URL", "http://127.0.0.1:8888")
N   = int(os.environ.get("N", "4"))
CTX = int(os.environ.get("CTX", "1000000"))
DEC = int(os.environ.get("DEC", "256"))
SEED = int(os.environ.get("SEED", "20261221"))

def first_model():
    try:
        req = urllib.request.Request(URL + "/v1/models")
        with bench.OPENER.open(req, timeout=10) as r:
            return json.load(r)["data"][0]["id"]
    except Exception:
        return os.environ.get("MODEL", "DeepSeek-V4.1-Flash-1214")

MODEL = first_model()
c = bench.Ctx()
c.url, c.model, c.seed, c.thinking = URL, MODEL, SEED, False
c.timeout = 3600
c.decode_tokens = DEC
print(f"model={MODEL} | {N} 条 × ~{CTX} token prompt + {DEC} decode", flush=True)

t0 = time.monotonic()
prompts = []
for i in range(N):
    hay = bench.prose(int(CTX / bench.TOK_PER_SIZE), f"longctx-{i}-{SEED}")
    prompts.append(hay + "\n\n用一句话告诉我你准备好了，然后停止。")
tb = time.monotonic() - t0
print(f"prompt 造好（{tb:.0f}s），齐发 {N} 条并发…", flush=True)

gate = threading.Barrier(N)
res = [None] * N
def work(i):
    res[i] = bench.stream_chat(c, [{"role": "user", "content": prompts[i]}], DEC, gate)
t1 = time.monotonic()
ts = [threading.Thread(target=work, args=(i,)) for i in range(N)]
[t.start() for t in ts]
[t.join() for t in ts]
t2 = time.monotonic()

ok  = [r for r in res if "error" not in r]
errs = [r.get("error") for r in res if "error" in r]
print(f"完成 {len(ok)}/{N}，errors={len(errs)}，并发墙钟 {t2-t1:.0f}s", flush=True)
for e in errs[:4]:
    print("  ERR:", str(e)[:140], flush=True)

agg = None
if ok:
    window = max(r["t_last"] for r in ok) - min(r["t_first"] for r in ok)
    total = sum(r.get("completion_tokens", 0) for r in ok)
    agg = (total - len(ok)) / window if window > 0 else None
    ttfts = [r["ttft_s"] for r in ok if r.get("ttft_s")]
    decs  = [r["decode_tok_s"] for r in ok if r.get("decode_tok_s")]
    if ttfts: print(f"TTFT: min {min(ttfts):.0f}s / max {max(ttfts):.0f}s", flush=True)
    if decs:  print(f"每流 decode 均值 {statistics.mean(decs):.1f} tok/s", flush=True)
    if agg:   print(f"合计 {agg:.1f} tok/s（首 token→末 token 窗口 {window:.0f}s）", flush=True)
for i, r in enumerate(res):
    if "error" in r:
        print(f"  [{i}] ERR", flush=True)
    else:
        print(f"  [{i}] ttft={(r.get('ttft_s') or 0):.0f}s decode={(r.get('decode_tok_s') or 0):.1f}tok/s completion={r.get('completion_tokens')}", flush=True)

out = {"suite": "longctx-concurrent", "n": N, "ctx_tokens": CTX, "decode": DEC, "seed": SEED,
       "model": MODEL, "prompt_build_s": round(tb, 1), "concurrent_wall_s": round(t2 - t1, 1),
       "errors": errs, "aggregate_tok_s": agg,
       "per_stream": [{k: r.get(k) for k in ("ttft_s", "decode_tok_s", "completion_tokens", "prompt_tokens", "error")} for r in res]}
os.makedirs("runs", exist_ok=True)
with open("runs/longctx-concurrent.json", "w") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print("wrote runs/longctx-concurrent.json", flush=True)
