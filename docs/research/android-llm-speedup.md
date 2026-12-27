# Speeding up small LLMs on Android — Dimensity 7050-class SoCs — research snapshot (2026-12)

> **Snapshot date: 2026-12-20.** Engine versions, flag spellings, and
> model releases move fast — re-verify before relying on any number or
> flag here. Web sources were read via search index on the snapshot
> date, not live-verified in a browser.
>
> **SoC class:** MediaTek Dimensity 7050-class — 2x Cortex-A78 +
> 6x Cortex-A55, `asimddp`/SDOT present, no FEAT_I8MM, Mali-G68 MC4
> GPU, LPDDR4X (~17 GB/s peak). **Labelled data point** (one device of
> this class, Termux llama.cpp CPU): Qwen3-0.6B Q4_K_M, 4 threads,
> pp512 116.2 / tg128 24.5 tok/s; 2 threads tg128 16.0; Mali-G68
> Vulkan pp512 33.6 / tg128 14.7. Treat these as one device's measured
> baseline, not a class guarantee.

## Summary

A device of this class is already near the practical CPU optimum for a 0.6B dense model: ~24.5 tok/s decode implies roughly 9–10 GB/s effective weight traffic (0.6B × ~4.8 bpw ≈ 0.36 GB/token-read) against ~17 GB/s LPDDR4X peak, the rest lost to KV/attention, dequant, barriers and non-weight traffic. Remaining wins, in order: (1) confirm build actually uses dotprod/repack and split prefill/decode threads + affinity (potentially large if build is generic, small if already native); (2) Q4_0-style repack-friendly quant for prefill (+40–70% pp, +4–17% tg, ~2× KL cost) or a mixed recipe keeping head/embeddings higher; (3) prompt/KV prefix reuse — the biggest *perceived* win in chat/agent use, zero quality cost; (4) lower active bytes via MoE/low-bit experts (Marco 2-bit) — but expect prefill and RAM pressure to hurt on 8 GB, and decode probably *below* the Qwen3-0.6B data-point number despite similar active params; (5) n-gram speculation only for repetitive/code/edit workloads. GPU (Vulkan/OpenCL), NPU (APU 550), MLC, ONNX, ncnn: not worth it on this SoC. LiteRT-LM GPU and MNN are the only alternative engines with a plausible prefill win, and neither has published Dimensity-7050-class numbers beating a well-built llama.cpp; both need model conversion.

## Ranked table

Gains are vs a correctly-built llama.cpp Q4_K_M baseline like the data point above, unless noted. Evidence: A = measured on comparable SoC, B = measured elsewhere, C = vendor/theory.

| Lever | Decode | Prefill | Accuracy cost | Effort | Evid. |
|---|---|---|---|---|---|
| Fix generic build → dotprod+repack (`GGML_NATIVE` in Termux / ALL_VARIANTS in APK) | +0–40% | **+100–390% if generic**, ~0 if already native | none | low (rebuild) | A |
| Threads: decode 4, batch/prefill 6 (`-t 4 -tb 6`), affinity to 2×A78+2×A55 | +0–20% vs 8 thr; data point beats 2-thr by 53% | +8–12% (balanced preset) | none | trivial | A |
| Never use default 8 threads | avoids 2.2–2.6× loss (stock) | — | none | trivial | A |
| Q4_K_M → pure Q4_0 (repack) | +4–17% | **+40–70%** (repack alone 2.3× pp vs `--no-repack`) | KL ~2× (0.086 vs 0.041, 2B); PPL +8.1% vs +3.6% | low (requant/download) | B |
| Q4_K_M → IQ4_XS/IQ3_S imatrix | +5–25% (fewer bytes; kernel-dependent, may be slower on ARM) | ± | IQ3: noticeable; cliff below ~3 bpw | low | B |
| Mixed: body Q4_0/IQ3, embed+head Q8_0/Q6_K | small loss vs pure Q4_0 | small loss | recovers much of Q4_0 damage; head is large share at 0.6B/vocab 151k | medium (custom quant) | B |
| MoE active-param cut (Marco 3-bit IQ3_S experts) | Pixel 10a 24.8 tg; **expect ~10–18 on 7050** (inference, unmeasured) | Pixel 10a 56.7 pp; expect ~25–40 | KL 0.028 vs bf16 — near-lossless vs its own 8-bit | low (download), RAM risk | B |
| Marco 2-bit IQ2_XXS vs 3-bit | +27% (31.6 vs 24.8, Pixel 10a) | +47% (83.4 vs 56.7) | KL 0.091; code drops (HumanEval+ 63→52) | low | B |
| Top-k override 8→6 (MoE) | up to ~+15% expert traffic saved | similar | ~1–2% rel. QA, +1–6% PPL (other MoEs) | trivial flag | B |
| Top-k 8→4 | up to ~+30–40% expert traffic | similar | real risk; stacks badly with low-bit experts | trivial | B/C |
| REAP expert pruning | **~0%** (tg flat 277→302 on RTX 3090, 0→70% pruned) | +35% pp at 70% (GPU) | PPL 11.5→74.8 at 70%; cliff >20% | medium | B |
| Layer pruning ~25% (no retrain) | ~+33% in theory | ~+33% | generation tasks collapse; MC holds; reasoning degrades first | high | B |
| KV q8_0 + flash-attn | −13% CPU short ctx (Dimensity 900); **+ at depth ≥2k in ExecuTorch int8-KV study (1.4–1.9× vs fp32)** — llama.cpp f16 baseline differs, expect neutral-to-positive only at long ctx | neutral (recent builds) to −3% | negligible (KL Δ ~0) | trivial | A/B |
| KV q4_0 keys | — | — | **catastrophic** (PPL 8→1590 in one report; Marco card: "breaks the model") | avoid | B |
| KV K q8_0 / V q4_0 | capacity tool | watch kernel fallback on some backends | PPL ~unchanged (8.007 vs 7.99), 96.7% top-token agreement | trivial | B |
| Prompt prefix reuse / `--cache-reuse`, slot save | 0 | **eliminates repeat prefill** (TTFT −60% class) | none | low–med | B |
| Speculative draft model (small target) | **often −33 to −60%** on CPU when draft/target ratio poor (0.5B→1.5B measured 1.5–2.5× slower) | 0 | none (exact) | medium | B |
| Speculative n-gram (`ngram-mod`) | ~0% general; 1.35–2.85× when output repeats prompt/code edits | 0 | none | trivial | B |
| MTP/EAGLE/DFlash heads | 1.5–2× where model ships a head (GPU/large-model data); CPU verify cost 2–4×/token in stock llama.cpp eats it | 0 | none | model-dependent | B/C |
| `-ub` 512→1024/2048 | 0 | ~0% CPU (±2% noise); helps only GPU-MoE-offload cases | none | trivial | B |
| mmap default; `mmap+mlock` | 0 if resident; prevents eviction collapse under RAM pressure | faster load | none | trivial; mlock can OOM-kill on 8 GB with 4 GB model | B |
| KleidiAI on dotprod-only (no i8mm/SME2) | **0 to negative** (see §1) | ~0% vs arch-flags build | none | rebuild | A |
| OpenMP on/off | unproven either way on Android; official NDK recipe = OFF | — | none | rebuild | C |
| Vulkan Mali-G68 full offload | −40% (data point: 14.7 vs 24.5) | −71% (data point) | none | — | A (data point) |
| Partial GPU offload / cpu-moe on UMA | always lost in Dimensity 900 sweep | always lost | none | avoid | A |
| LiteRT-LM GPU | flat to −30% (flagships); Dimensity 8300 decode worse than llama.cpp best | +60–80% (D8300) to 5–7× (flagship Adreno) | conversion quant | high (new engine+format) | B |
| Thermals: case off, cooldown, fewer threads sustained | avoids −20–46% after ~10 min | same | none | trivial | B |

## 1. Levers in detail

**Build/arch flags — check first, biggest possible prefill win.** PocketTune (Llama-3.2-1B Q4_0, median of 5, cooldowns): arch-aware flags + Q4_0 repack took prefill 18.5→71.7 tok/s (3.88×) on Dimensity 1080 (no i8mm, closest to this class), 24.7→138 on Pixel 7a, 20.5→101.4 on Dimensity 7200 Pro; best threads 2 on the two big.LITTLE phones, 4 on Pixel. KleidiAI on top: ≈0% on all three for Q4_0 — llama.cpp's own aarch64 repack already exploits dotprod/i8mm. https://ayanbag-in.vercel.app/projects/pockettune-project (index, 2026-12-20). OpenWeights (Aug 2026, Dimensity 9400): generic cross-compiled ggml = plain armv8-a; `GGML_CPU_ALL_VARIANTS`+`GGML_BACKEND_DL` alone ~3.4× prefill, split thread counts took LFM2.5-2.6B 15.3→68.2 pp / 11.5→16.4 tg. https://github.com/ExperimentalMachines/openweights/blob/HEAD/docs/research/inference-engines.md. In Termux the build is native, so `GGML_NATIVE=ON` (default) should already emit dotprod; verify in the load log (`dotprod = 1`, repack buffer types) before assuming headroom. In a cross-compiled APK ALL_VARIANTS+BACKEND_DL is the equivalent and is likely where any large win hides. Official Android NDK recipe: `-DGGML_CPU_KLEIDIAI=ON -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF`. https://github.com/ggml-org/llama.cpp/blob/HEAD/docs/build.md

**KleidiAI specifically on A78/A55 (dotprod, no i8mm, no SME2): expect nothing, possibly worse decode.** LITTLETai (Helio G81 Ultra, 2×A75+6×A55, Qwen2-1B Q4_0): KleidiAI build at tuned threads 13.6–18.1 tg vs stock 17.9–20.8; author conclusion: KleidiAI's wins depend on i8mm/SME2 and its repacked decode path loses on ARMv8.2 without them. PocketTune found ~0%. Arm's own SME2 numbers (vivo X300 etc.) do not transfer to this silicon. Test it, don't assume it. https://devpost.com/software/littletai

**Threads/affinity (2+6).** llama.cpp has no Arm big.LITTLE heuristic; default = all 8 cores, which LITTLETai measured 2.2–2.6× slower decode and 2.6–3.3× more energy/token than presets (`-t 4 -tb 6`, optionally `taskset` mask leaving UI cores; balanced preset +12.1% prefill stock / +8.3% KleidiAI). Mechanism: spin-waiting `ggml_barrier()` — retired instructions/token up to 7.6× at 8 threads. The data point (4 thr tg 24.5 ≫ 2 thr 16.0) shows decode here is bandwidth-bound and 2 little cores help feed it; big-core-only pinning (tensai's default, "up to 6× vs auto-detect" on Dimensity 900) would likely *hurt* vs `-t 4` on this class. Prefill wants more threads than decode (compute-bound GEMM): `-tb 6` is the cheap test; `-tb 8` risks barrier drag. Note LITTLETai: `--cpu-mask` was silently ignored on Android until PR #26838 — use `taskset` (check which cpu indices are A78 via `cpuinfo_max_freq` first; do not assume ordering) or a current build, and verify. Also: same binary ran 11.58 tok/s in Termux vs 13.96 from `/data/local/tmp` (21%, cgroup placement) — an APK build may legitimately beat Termux numbers, and Termux comparisons should be same-host only.

**Quantization format.** Pure Q4_0 vs Q4_K_M on ARM phones (measured, Snapdragon, i8mm — direction should hold with dotprod, magnitude may shrink): 2B model pp 110 vs 69 (1.59×), tg 17.7 vs 15.1 (1.17×), file 16% smaller; repack on/off alone pp 109.9 vs 47.3 (2.3×), tg unchanged (GEMV). Cost: KL 0.086 vs 0.041, top-token agreement 84.7% vs 90.1%, PPL +8.1% vs +3.6%. A 3.7B model: pp 1.4–1.7×, tg only 1.04–1.11×, KL 0.149 vs 0.074. https://graysoft.dev/models/bpm/bpmatt-qwen3.8-2b-distill-q4-0-arm-gguf.html ; https://graysoft.dev/models/bpm/bpmatt-k2-horizon-3.7b-q4-0-arm-gguf.html. For Qwen3-0.6B the tied embedding/head (151,936 × 1024 ≈ 156M params, ~26% of the model) dominates the trade: pure Q4_0 quantizes it too. A mixed recipe — body Q4_0, `--token-embedding-type q8_0 --output-tensor-type q8_0` (or q6_K) — keeps most speed (head is one GEMV/token, bandwidth ~156 MB at Q8 vs 78 MB at Q4, i.e. ~+5 ms/token at 17 GB/s worst case) with much less damage. Conversely Marco keeps attention+embeddings Q8_0 and only experts low-bit, which is the right shape. IQ-quants: fewer bytes but codebook kernels on ARM are not obviously faster than Q4_0 repack; Marco's IQ3_S/IQ2_XXS speeds (below) suggest they are competitive when experts dominate. Imatrix: Q4_K_M ΔPPL +0.151 with vs +0.175 without (Llama-3-8B) — worthwhile, free at runtime, needs calibration run at quantize time. Below ~3.5 bpw K-quants fall off; I-quants+imatrix are the better sub-3.5 choice.

**Active-parameter reduction / Marco.** Marco-Nano 3-bit (IQ3_S experts, IQ4_NL down, Q8_0 attn/embed): Pixel 10a (Tensor G4, 8 GB, 4 threads, PocketPal 512/128) pp 56.7 / tg 24.8; 2-bit IQ2_XXS pp 83.4 / tg 31.6; Q2_0 86.4/32.2; TQ1_0 99.7/36.6. Same phone Qwen3-1.7B Q5_K_M tg 12.1, Gemma 4 E2B QAT 12.1. KL vs bf16: 3-bit 0.0277, IQ2_S 0.0566, IQ2_XXS 0.0914, Q2_0 0.196, TQ1_0 0.243 (Q8_0 ref 0.0076). 3-bit within noise of 8-bit original on their full suite (MMLU-Redux 61.9 vs 62.4, GSM8K 87.2=87.2, HumanEval+ 63.2 vs 61.3); 2-bit IQ2_XXS keeps knowledge/math (GSM8K 90.4) but code falls (52.1/38.7); Q2_0/TQ1_0 cliff (MMLU 55.2/51.1, MATH-500 68.8→46.6/39.4). https://huggingface.co/RegalInvader/Marco-Nano-Instruct-GGUF/blob/main/README.md. Transfer to Dimensity 7050-class: Tensor G4 has faster cores/memory than Dimensity 7050, and MoE decode touches scattered experts (cache/TLB unfriendly) while prefill touches most of the 4 GB expert pool per batch — so expect tg materially below 24.8 and pp well below the data point's 116. On 8 GB RAM, 4.02 GB file + repack copies + KV + Android (~2–2.6 GB resident) risks page eviction thrash: tensai measured a 7B Q4 (4.4 GB) on 8 GB-class Dimensity 900 decoding at 0.2 tok/s CPU from mmap thrash (not OOM). The 2-bit 3.14 GB file is the safer Marco test on this class; keep context ≤8k (model quality drops beyond, per card), temp 0.7/top-p 0.9/repeat-penalty 1.1, KV f16 or q8_0, never q4_0 keys.
Top-k override: `--override-kv <arch>.expert_used_count=int:6` (arch string from load log). Evidence from other MoEs: k −25% ⇒ ≤1–2% relative QA drop, PPL +1.2–6.4%; below half, worse; low-bit + reduced-k stacks badly (tool-call breakage reported). https://021e4223.llms-explorer.pages.dev/tree/expert-count-reduction-at-inference-top-k-overri/. REAP pruning does **not** speed decode (8 experts/token regardless): RTX 3090 tg 277→282 (5%)→302 (70%) while PPL 11.48→12.07→74.79, KLD 0.065→1.718; it only buys RAM/prefill. https://huggingface.co/kueizen/Marco-Nano-Instruct-REAP-GGUF. Layer pruning: ~25% depth removal keeps multiple-choice but generation/reasoning degrade first (ShortGPT/Gromov) — only with distillation recovery, i.e. pick a distilled smaller model instead. Distillation is already in Marco's low-bit experts (trained in-format, 24–200M tokens) — that's why its KL beats post-hoc quants at same size.

**KV cache + flash attention, by depth.** At short context on this class of CPU, q8_0 KV *cost* ~13% decode (Dimensity 900, tensai) and helped only on GPU (+7%). At depth, quantized KV wins by bandwidth: ExecuTorch int8-KV vs fp32-KV study (3 Android phones, 1.9k depth): Qwen3-1.7B decode 14.1→27.0 (1.91×), Llama-3.2-1B 40→56, Gemma-3-1B 47.5→67.4, KL Δ ≈ 0; but that's vs fp32 cache — llama.cpp default is f16, so the gain at 2–4k depth will be smaller, possibly still negative until ~4k+. Recent llama.cpp (b13355/PR #33664) removed a CPU prefill penalty for quantized/asymmetric KV (~3× pp recovery, matching f16; Snapdragon 8 Elite pp 5.2–5.9→11.5–14.5) — use a current build when testing `-ctk q8_0 -ctv q8_0 -fa on`. Never q4_0 keys (collapse, above); K q8_0/V q4_0 is the safe asymmetric capacity option, but check the build doesn't fall back to a slow attention path with mismatched types. Rule: f16 KV for ctx ≤2k, q8_0/q8_0 beyond, measure at the real working depth with `llama-bench -d <depth>`.

**Context/prompt caching.** Biggest perceived-latency lever for chat/agent: llama-server `cache_prompt` (default on) reuses exact prefix; `--cache-reuse 256` reuses shifted chunks; `--slot-save-path` persists across sessions; in-process, only prefill the new suffix. Reported TTFT −60% class for persisted system-prompt KV on Android. Watch `-cram` default 8192 MiB prompt cache — cap it on 8 GB (`-cram 512` or 0). Keep system prompt byte-identical (no timestamps) or prefix match breaks at that token. https://7minai.com/how-to-fix-llama-server-kv-cache-reuse/ ; https://mvpfactory.io/blog/prefill-caching-for-on-device-llms-reusing-kv-states-across-sessions-to-cut

**Speculative decoding on bandwidth-bound mobile CPU.** Theory says verify-K ≈ cost-1; stock llama.cpp CPU kernels re-decode weight blocks per token, so verify-4 costs 2.1–2.7× (SR-HPM measurements) — that plus draft passes kills small-target speculation. Measured: Qwen2.5-0.5B draft → 1.5B target on CPU = 1.5–2.5× *slower*. https://aifrontierpost.com/articles/speculative-decoding-llamacpp-tutorial/ ; https://javitax47.github.io/sr-hpm/srhpm.pdf. Wins appear when target ≫ draft (8B+ targets, 1.3–2× CPU; DFlash draft on 3B: JSON ~3×, code 1.7×, prose ~1.0×/slower at vendor settings). For a 0.6B target there is no worthwhile draft; for Marco, tokenizer/arch mismatch makes draft-simple unlikely. Free exception: `--spec-type ngram-mod` (no draft model, ~16 MB): ~neutral general, 1.35–2.85× on code edits/repetitive output. MTP/EAGLE only if the model ships the head; Qwen3-0.6B/Marco do not in these GGUFs. Draft flags (current): `-md draft.gguf --spec-type draft-simple --spec-draft-n-max 3`, tune `--spec-draft-p-min 0.5`.

**Batch/ubatch, mmap/mlock/repack.** `-ub` on CPU: 128→2048 changed pp by 2.3% (noise), decode unchanged; compute buffer scales ~0.14 MiB/token of ubatch. Keep 512. https://ainevo.online/guides/llama-cpp-batch-size-vs-ubatch. Repack: leave on (default); it costs RAM (repacked copy in anonymous memory) — relevant for Marco on 8 GB; `--no-repack` is a diagnostic, not a config. Load mode (current spelling `-lm/--load-mode auto|none|mmap|mlock|mmap+mlock`, replacing `--no-mmap/--mlock`): mmap default = fast load, evictable; `mmap+mlock` prevents eviction collapse but on 8 GB with a 4 GB model risks lmkd killing other apps / OOM. Test only if speed decay appears across a session. Keep the model in Termux home/internal storage, not shared storage.

**Thermals/power.** Sustained ≠ burst: Pixel 7a Qwen3-0.6B Q4_K_M 41.2→30.2 tok/s after 10 min (−28%); larger models −34–46%. https://posts.remainai.org/@lenahart/your-phone-is-not-a-gpu-u65twugr7y. Fewer threads can win sustained (less heat, no barrier spin — LITTLETai energy/token 2.6–3.3× better at tuned threads). Case off, airplane mode, cooldowns between bench arms, interleaved A/B — otherwise thermal drift swamps 10% effects.

## 2. Alternative engines on Dimensity 7050-class

- **llama.cpp**: only engine that runs arbitrary GGUF (incl. Marco MoE, IQ/TQ quants) today; CPU dotprod path is the baseline to beat. OpenWeights' Aug-2026 verdict after evaluating the field.
- **ExecuTorch (XNNPACK+KleidiAI)**: production-grade, ~50 tok/s decode claimed for Llama-3.2-1B on flagship CPUs; Qwen3-0.6B/1.7B `.pte` exports exist (8da4w GPTQ, fixed KV window baked in, tied-embedding duplication inflates size). No GGUF, per-backend export on desktop, no published 7050-class head-to-head vs llama.cpp. Plausible parity, not a proven win; conversion effort high. MediaTek NPU backend supports only Dimensity 9300/9400 (see §3).
- **LiteRT-LM / MediaPipe**: curated `.litertlm` catalog (Qwen3-0.6B exists, 586 MB). GPU prefill is its strength: Google table flagships pp 5.6–6.8× CPU, decode flat/slower (Gemma3-1B 33→24, Qwen2.5-1.5B 34→31). On Dimensity 8300 (Mali, stronger than G68): pp +1.6–1.8× vs llama.cpp, decode worse at llama.cpp's best (15.3 vs 12.3, Qwen3-1.7B); LiteRT CPU lost on both phones tested. https://boarapp.com/articles/litert-on-two-phones/. On Mali-G68 expect less. Worth one experiment only if prefill/TTFT dominates the UX and catalog models are acceptable. Note LiteRT speculative decoding measured 42% *slower* on Pixel 9 Pro GPU.
- **MLC-LLM/TVM**: per-model TVM compilation, catalog-bound; Mali prefill historically very poor (Mali-G720 ALU util <3% prefill in arXiv:2410.03613; MLC Llama-3.2-3B Mali-G715 pp 89.2/tg 11.2 vs ML Drift 791/12.5). Independent Oct-2026 study (flagships, Qwen2.5-1.5B w4): MLC GPU pp 24–142 / tg 17–30 vs llama.cpp CPU pp 157–417 / tg 35–56. Skip. https://arxiv.org/html/2607.05475v2
- **MNN (Alibaba)**: vendor claim up to 8.6× prefill / 2.3× decode vs llama.cpp (Xiaomi 14, Snapdragon 8 Gen 3, older llama.cpp likely generic build). Independent study above: MNN CPU pp 188–260 / tg 42–50 vs llama.cpp CPU pp 157–417 / tg 35–56 — comparable, not dominant. Supports Qwen family, own conversion (llmexport), OpenCL GPU path. The only alternative besides LiteRT worth a weekend test, mainly for prefill; MoE/Marco support unverified.
- **ONNX Runtime Mobile**: QNN EP is Snapdragon-only; NNAPI EP deprecated; CPU EP/XNNPACK has no competitive LLM story or MoE path on Mali. Skip.
- **ncnn**: excellent for CV/Vulkan, no practical LLM decode path (no GGUF, no MoE, KV-cache tooling absent). Skip.

## 3. GPU/NPU reality: Mali-G68 / Dimensity 7050

The data point's Vulkan numbers (pp −71%, tg −40% vs CPU) match the best comparable data: Dimensity 900 (same 2×A78+6×A55, Mali-G68 MC4, LPDDR4X) Qwen2.5-0.5B CPU pp29.5/tg15.0 vs Vulkan 7.0/9.0; Qwen3-1.7B 8.6/5.9 vs 2.1/4.2; Llama-3.2-3B 6.0/3.9 vs 1.2/2.9. Exceptions where Vulkan decode won: Phi-4-mini (2.3 vs 1.7) and Gemma 3n/4 (CPU path structurally slow) — architecture bugs, not GPU strength. Partial offload (8/16/24 of 30 layers) always lost to both full-CPU and full-GPU on UMA (graph-split sync). https://github.com/tensai-app/llama.kt. Even flagship Mali-Immortalis G925 (Dimensity 9400): Vulkan tg +8% but pp 8.5× slower than CPU. https://github.com/ExperimentalMachines/openweights/blob/HEAD/docs/research/gpu-backends.md. Conclusions: no partial-offload, no `--cpu-moe`+`-ngl 99` hybrid (experts on CPU + attention on GPU = sync per layer on shared RAM), no prefill-GPU/decode-CPU split (llama.cpp can't hand KV between backends without reload; and GPU prefill is the slow part here anyway). OpenCL backend targets Adreno; on Mali it's unsupported/slow (`ggml_opencl: unsupported GPU 'Mali-…'` on G925). Vulkan also copies weights into unevictable buffers — stricter RAM ceiling than mmap CPU.
**NPU**: Dimensity 7050 = MediaTek NPU 550 (camera-class, ~4.5 TOPS class per spec aggregators; MediaTek markets it for bokeh/selective focus). ExecuTorch MediaTek backend: supported chips Dimensity 9300/9400 only, NeuroPilot Express SDK portal-gated. https://github.com/pytorch/executorch/tree/main/backends/mediatek. LiteRT NeuroPilot delegate names mt6989 (D9300)-class parts; no 7050. NNAPI deprecated in Android 15, migrate-to-LiteRT; HAL survives but no app path. There is no third-party route to the 7050's APU for LLM inference in Dec 2026, and at ~4.5 TOPS with unknown SRAM/bandwidth it would not beat SDOT CPU decode anyway. **Verdict: CPU SDOT is the accelerator on this SoC class.**

## 4. Accuracy costs / quality cliff (consolidated)

- Weight quant (Llama-3-8B ref): Q8_0 ΔPPL +0.003, Q6_K +0.022, Q5_K_M +0.057, Q4_K_M +0.151 (imatrix) / +0.175, IQ4_XS +0.228, Q4_0 +0.469, Q3_K_M +0.503, IQ3_M +0.667, Q2_K/IQ2_M ~+2.4, IQ1_S collapse (+52). Cliff between Q3 and Q2 for post-hoc quants; small models (0.6B) degrade *more* per bit than 8B — treat Q4_0-on-0.6B as a real quality step, mixed head/embeddings mitigates.
- KL guide: <0.05 close to original, >0.08 real gap (large-model study). Marco 3-bit 0.028 = safe; IQ2_XXS 0.091 = visible, code-first; Q2_0 0.196 / TQ1_0 0.243 = cliff. In-format distillation moves the cliff down ~1 bit vs post-hoc.
- Top-k −25%: ~1–2% rel. QA. REAP: PPL +5% at 5% pruned, +22% at 15%, +64% at 30% — cliff early, and no decode gain.
- KV q8_0: KL Δ ≈ 0 at 1.9k depth. KV q4_0 keys: collapse. Layer pruning 25%: MC ok, generation/reasoning not.
- Speculative (exact), threads, build flags, prefix reuse, mmap: zero accuracy cost. Note repack/KleidiAI kernels can change rounding slightly (Q4_K repack KLD 0.0075 vs unrepacked in one study) — negligible.

## 5. Prioritized experiments for this SoC class

Protocol for all: airplane mode, case off, screen state fixed, cooldown between arms, interleaved A/B, `llama-bench -r 5`, report pp512/tg128 and tg at depth (`-d 2048`). Flags spelling varies by build — check `--help` (spec/load-mode flags changed during 2026).

1. **Verify build** (minutes): load log shows dotprod + repack; compare Termux build vs `-DGGML_CPU_KLEIDIAI=ON` build vs OpenMP on/off. In APK: `GGML_CPU_ALL_VARIANTS=ON + GGML_BACKEND_DL=ON`. Expected: 0% if already native; up to ~4× pp if generic. *Custom build.*
2. **Thread/affinity sweep**: `llama-bench -m qwen3-0.6b-q4_k_m.gguf -p 512 -n 128 -t 4 -tb 4/6/8`, `-t 3/4/5`; `taskset` masks after identifying A78 indices from `/sys/devices/system/cpu/cpu*/cpufreq/cpuinfo_max_freq`. Expected +0–15% pp, tg confirm 4.
3. **Q4_0 mixed quant of Qwen3-0.6B**: `llama-quantize --token-embedding-type q8_0 --output-tensor-type q8_0 in.gguf out.gguf Q4_0` (from bf16/f16 source, not requantizing Q4_K_M) + pure Q4_0 + IQ4_XS imatrix; bench + spot-check quality (or `llama-perplexity --kl-divergence` vs Q8_0). Expected pp +40–70%, tg +5–15%. *Model conversion.*
4. **Prefix reuse**: llama-server `--cache-reuse 256 -cram 512 --slot-save-path ~/kv`, byte-stable system prompt; measure TTFT turn 2+. Expected TTFT −50%+ in chat. Zero risk.
5. **Marco 2-bit IQ2_XXS (3.14 GB) then 3-bit (4.02 GB)**: `-t 4 -tb 6 -c 8192 -fa on -ctk q8_0 -ctv q8_0`, watch RSS/eviction over 10 min; then `--override-kv <arch>.expert_used_count=int:6` (and 4). Compare quality on the target tasks vs Qwen3-0.6B — Marco should be much smarter if tg ≥ ~12. *RAM risk on 8 GB; no root.*
6. **KV by depth**: f16 vs q8_0/q8_0 at `-d 0/2048/4096`, current build. Adopt q8 only where it wins.
7. **ngram-mod** on the real workload: `--spec-type ngram-mod` (server/cli per build). Keep only if >10% on code/edit/repetitive tasks.
8. **Sustained test**: 10-min generation, log tok/s + thermal; try `-t 3` sustained vs `-t 4` burst.
9. **Only if prefill-bound and curious**: LiteRT-LM Qwen3-0.6B `.litertlm` GPU vs the llama.cpp baseline; MNN converted Qwen3-0.6B CPU/OpenCL. *Conversion + new engine; expect pp win at best, tg loss.*

**Avoid**: default 8 threads; Vulkan/OpenCL offload incl. partial and cpu-moe hybrids; q4_0 KV keys; REAP files for speed; draft-model speculation for ≤1.7B targets; `-ub` tuning; mlock on the 4 GB Marco file without watching lmkd; NNAPI/ONNX/ncnn/MLC ports; root/governor tweaks (unneeded for any win above; thermal headroom is the binding constraint, not permissions).

## Could not verify

- No published Marco-Nano, ExecuTorch, LiteRT-LM, or MNN numbers on Dimensity 7050/900-class hardware; Marco-on-7050-class tg/pp above is inference from Pixel 10a + bandwidth, not measurement.
- KleidiAI/OpenMP effect specifically on Cortex-A78 dotprod-only in current llama.cpp — sources conflict by quant/build (0% to negative); needs the A/B in experiment 1.
- Whether the Termux/APK builds in use already dispatch dotprod+repack (determines if experiment 1 is 0% or 4×).
- Exact A78 cpu indices / RAM size (8 vs 12 GB variants exist) on a given unit — affects taskset mask and Marco viability.
- Flag spellings for the pinned llama.cpp build in use (`--spec-type`, `-lm`) changed during 2026.

## Sources (all index, read 2026-12-20)

- https://devpost.com/software/littletai
- https://ayanbag-in.vercel.app/projects/pockettune-project
- https://github.com/tensai-app/llama.kt
- https://github.com/ExperimentalMachines/openweights/blob/HEAD/docs/research/inference-engines.md
- https://github.com/ExperimentalMachines/openweights/blob/HEAD/docs/research/gpu-backends.md
- https://huggingface.co/RegalInvader/Marco-Nano-Instruct-GGUF/blob/main/README.md
- https://huggingface.co/kueizen/Marco-Nano-Instruct-REAP-GGUF
- https://graysoft.dev/models/bpm/bpmatt-qwen3.8-2b-distill-q4-0-arm-gguf.html
- https://graysoft.dev/models/bpm/bpmatt-k2-horizon-3.7b-q4-0-arm-gguf.html
- https://github.com/ggml-org/llama.cpp/blob/HEAD/docs/build.md
- https://github.com/pytorch/executorch/tree/main/backends/mediatek
- https://boarapp.com/articles/litert-on-two-phones/
- https://arxiv.org/html/2607.05475v2
- https://arxiv.org/html/2410.03613v1
- https://aifrontierpost.com/articles/speculative-decoding-llamacpp-tutorial/
- https://javitax47.github.io/sr-hpm/srhpm.pdf
- https://021e4223.llms-explorer.pages.dev/tree/expert-count-reduction-at-inference-top-k-overri/
- https://ainevo.online/guides/llama-cpp-batch-size-vs-ubatch
- https://7minai.com/how-to-fix-llama-server-kv-cache-reuse/
- https://huggingface.co/alpharomercoma/Qwen3-1.7B-q8kv-ExecuTorch
- https://posts.remainai.org/@lenahart/your-phone-is-not-a-gpu-u65twugr7y
- https://www.mediatek.com/products/laptops-and-tablets/tablets/mediatek-dimensity-7050
