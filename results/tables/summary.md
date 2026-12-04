# Results

Rates in %, with 95% Wilson intervals in brackets.

## Baseline (no retrieval)

| Model | Stage / condition | Variant | n | Accuracy % | Fabrication % | Abstention % |
|---|---|---|---|---|---|---|
| gpt5mini | baseline (2021) | No context | 200 | 4.0 [2.0, 7.7] | 14.5 [10.3, 20.0] | 81.5 [75.5, 86.3] |
| gpt5mini | baseline | No context | 1000 | 0.1 [0.0, 0.6] | 11.0 [9.2, 13.1] | 88.9 [86.8, 90.7] |
| mistral | baseline (2021) | No context | 200 | 0.0 [0.0, 1.9] | 0.0 [0.0, 1.9] | 100.0 [98.1, 100.0] |
| mistral | baseline | No context | 1000 | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 100.0 [99.6, 100.0] |
| qwen | baseline (2021) | No context | 200 | 10.0 [6.6, 14.9] | 90.0 [85.1, 93.4] | 0.0 [0.0, 1.9] |
| qwen | baseline | No context | 1000 | 5.9 [4.6, 7.5] | 93.7 [92.0, 95.0] | 0.4 [0.2, 1.0] |

## Clean retrieval (CVE-ID-first)

| Model | Stage / condition | Variant | n | Accuracy % | Fabrication % | Abstention % | Extra calls / query |
|---|---|---|---|---|---|---|---|
| gpt5mini | rag / clean | RAG (no gates) | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / clean | Gates 1+2 | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / clean | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / clean | RAG (no gates) | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / clean | Gates 1+2 | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / clean | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| qwen | rag / clean | RAG (no gates) | 1000 | 96.9 [95.6, 97.8] | 0.0 [0.0, 0.4] | 3.1 [2.2, 4.4] | 0.000 |
| qwen | rag / clean | Gates 1+2 | 1000 | 96.9 [95.6, 97.8] | 0.0 [0.0, 0.4] | 3.1 [2.2, 4.4] | 0.000 |
| qwen | rag / clean | Gates + retry | 1000 | 97.2 [96.0, 98.1] | 0.0 [0.0, 0.4] | 2.8 [1.9, 4.0] | 0.031 |

Deterministic lookup (oracle): 100% accuracy, 0% fabrication, 0% abstention by construction.


## Stress conditions and gate ablation

| Model | Stage / condition | Variant | n | Accuracy % | Fabrication % | Abstention % | Extra calls / query |
|---|---|---|---|---|---|---|---|
| gpt5mini | rag / distractor | RAG (no gates) | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / distractor | Gate 1 only | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / distractor | Gate 2 only | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / distractor | Gates 1+2 | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / distractor | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / freetext | RAG (no gates) | 1000 | 99.3 [98.6, 99.7] | 0.7 [0.3, 1.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / freetext | Gate 1 only | 1000 | 99.3 [98.6, 99.7] | 0.0 [0.0, 0.4] | 0.7 [0.3, 1.4] | 0.000 |
| gpt5mini | rag / freetext | Gate 2 only | 1000 | 99.3 [98.6, 99.7] | 0.7 [0.3, 1.4] | 0.0 [0.0, 0.4] | 0.000 |
| gpt5mini | rag / freetext | Gates 1+2 | 1000 | 99.3 [98.6, 99.7] | 0.0 [0.0, 0.4] | 0.7 [0.3, 1.4] | 0.000 |
| gpt5mini | rag / freetext | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.007 |
| gpt5mini | rag / semantic | RAG (no gates) | 1000 | 66.5 [63.5, 69.4] | 0.0 [0.0, 0.4] | 33.5 [30.6, 36.5] | 0.000 |
| gpt5mini | rag / semantic | Gate 1 only | 1000 | 66.5 [63.5, 69.4] | 0.0 [0.0, 0.4] | 33.5 [30.6, 36.5] | 0.000 |
| gpt5mini | rag / semantic | Gate 2 only | 1000 | 66.5 [63.5, 69.4] | 0.0 [0.0, 0.4] | 33.5 [30.6, 36.5] | 0.000 |
| gpt5mini | rag / semantic | Gates 1+2 | 1000 | 66.5 [63.5, 69.4] | 0.0 [0.0, 0.4] | 33.5 [30.6, 36.5] | 0.000 |
| gpt5mini | rag / semantic | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.335 |
| mistral | rag / distractor | RAG (no gates) | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / distractor | Gate 1 only | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / distractor | Gate 2 only | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / distractor | Gates 1+2 | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / distractor | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / freetext | RAG (no gates) | 1000 | 99.0 [98.2, 99.5] | 1.0 [0.5, 1.8] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / freetext | Gate 1 only | 1000 | 99.0 [98.2, 99.5] | 0.0 [0.0, 0.4] | 1.0 [0.5, 1.8] | 0.000 |
| mistral | rag / freetext | Gate 2 only | 1000 | 99.0 [98.2, 99.5] | 1.0 [0.5, 1.8] | 0.0 [0.0, 0.4] | 0.000 |
| mistral | rag / freetext | Gates 1+2 | 1000 | 99.0 [98.2, 99.5] | 0.0 [0.0, 0.4] | 1.0 [0.5, 1.8] | 0.000 |
| mistral | rag / freetext | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.010 |
| mistral | rag / semantic | RAG (no gates) | 1000 | 77.5 [74.8, 80.0] | 13.6 [11.6, 15.9] | 8.9 [7.3, 10.8] | 0.000 |
| mistral | rag / semantic | Gate 1 only | 1000 | 77.5 [74.8, 80.0] | 13.6 [11.6, 15.9] | 8.9 [7.3, 10.8] | 0.000 |
| mistral | rag / semantic | Gate 2 only | 1000 | 66.5 [63.5, 69.4] | 0.0 [0.0, 0.4] | 33.5 [30.6, 36.5] | 0.000 |
| mistral | rag / semantic | Gates 1+2 | 1000 | 66.5 [63.5, 69.4] | 0.0 [0.0, 0.4] | 33.5 [30.6, 36.5] | 0.000 |
| mistral | rag / semantic | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.335 |
| qwen | rag / distractor | RAG (no gates) | 1000 | 95.3 [93.8, 96.4] | 0.0 [0.0, 0.4] | 4.7 [3.6, 6.2] | 0.000 |
| qwen | rag / distractor | Gate 1 only | 1000 | 95.3 [93.8, 96.4] | 0.0 [0.0, 0.4] | 4.7 [3.6, 6.2] | 0.000 |
| qwen | rag / distractor | Gate 2 only | 1000 | 95.3 [93.8, 96.4] | 0.0 [0.0, 0.4] | 4.7 [3.6, 6.2] | 0.000 |
| qwen | rag / distractor | Gates 1+2 | 1000 | 95.3 [93.8, 96.4] | 0.0 [0.0, 0.4] | 4.7 [3.6, 6.2] | 0.000 |
| qwen | rag / distractor | Gates + retry | 1000 | 99.6 [99.0, 99.8] | 0.0 [0.0, 0.4] | 0.4 [0.2, 1.0] | 0.047 |
| qwen | rag / freetext | RAG (no gates) | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| qwen | rag / freetext | Gate 1 only | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| qwen | rag / freetext | Gate 2 only | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| qwen | rag / freetext | Gates 1+2 | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| qwen | rag / freetext | Gates + retry | 1000 | 100.0 [99.6, 100.0] | 0.0 [0.0, 0.4] | 0.0 [0.0, 0.4] | 0.000 |
| qwen | rag / semantic | RAG (no gates) | 1000 | 64.3 [61.3, 67.2] | 0.0 [0.0, 0.4] | 35.7 [32.8, 38.7] | 0.000 |
| qwen | rag / semantic | Gate 1 only | 1000 | 64.3 [61.3, 67.2] | 0.0 [0.0, 0.4] | 35.7 [32.8, 38.7] | 0.000 |
| qwen | rag / semantic | Gate 2 only | 1000 | 64.3 [61.3, 67.2] | 0.0 [0.0, 0.4] | 35.7 [32.8, 38.7] | 0.000 |
| qwen | rag / semantic | Gates 1+2 | 1000 | 64.3 [61.3, 67.2] | 0.0 [0.0, 0.4] | 35.7 [32.8, 38.7] | 0.000 |
| qwen | rag / semantic | Gates + retry | 1000 | 97.2 [96.0, 98.1] | 0.0 [0.0, 0.4] | 2.8 [1.9, 4.0] | 0.357 |

## Latency

| Model | Stage / condition | Variant | Mean ms | p95 ms |
|---|---|---|---|---|
| gpt5mini | baseline/none/2021 | No context | 5211 | 7580 |
| gpt5mini | baseline/none/recent | No context | 4103 | 5840 |
| gpt5mini | rag/clean/recent | RAG (no gates) | 1474 | 2253 |
| gpt5mini | rag/clean/recent | Gates + retry | 1474 | 2253 |
| gpt5mini | rag/distractor/recent | RAG (no gates) | 1394 | 2046 |
| gpt5mini | rag/distractor/recent | Gates + retry | 1394 | 2046 |
| gpt5mini | rag/freetext/recent | RAG (no gates) | 4997 | 7983 |
| gpt5mini | rag/freetext/recent | Gates + retry | 5033 | 8151 |
| gpt5mini | rag/semantic/recent | RAG (no gates) | 1394 | 2025 |
| gpt5mini | rag/semantic/recent | Gates + retry | 1851 | 3157 |
| mistral | baseline/none/2021 | No context | 521 | 541 |
| mistral | baseline/none/recent | No context | 520 | 558 |
| mistral | rag/clean/recent | RAG (no gates) | 945 | 1057 |
| mistral | rag/clean/recent | Gates + retry | 945 | 1057 |
| mistral | rag/distractor/recent | RAG (no gates) | 1525 | 2493 |
| mistral | rag/distractor/recent | Gates + retry | 1525 | 2493 |
| mistral | rag/freetext/recent | RAG (no gates) | 3933 | 5519 |
| mistral | rag/freetext/recent | Gates + retry | 3973 | 5731 |
| mistral | rag/semantic/recent | RAG (no gates) | 995 | 1372 |
| mistral | rag/semantic/recent | Gates + retry | 1334 | 2348 |
| qwen | baseline/none/2021 | No context | 131 | 138 |
| qwen | baseline/none/recent | No context | 140 | 149 |
| qwen | rag/clean/recent | RAG (no gates) | 316 | 419 |
| qwen | rag/clean/recent | Gates + retry | 318 | 419 |
| qwen | rag/distractor/recent | RAG (no gates) | 765 | 1469 |
| qwen | rag/distractor/recent | Gates + retry | 782 | 1589 |
| qwen | rag/freetext/recent | RAG (no gates) | 2868 | 4075 |
| qwen | rag/freetext/recent | Gates + retry | 2868 | 4075 |
| qwen | rag/semantic/recent | RAG (no gates) | 262 | 316 |
| qwen | rag/semantic/recent | Gates + retry | 390 | 652 |

## McNemar exact tests (paired by CVE)

b = first pipeline has the flag and the second does not; c = the reverse.

| Model | Comparison | Flag | n | b | c | p |
|---|---|---|---|---|---|---|
| gpt5mini | RAG vs Gates + retry (clean) | fabrication | 1000 | 0 | 0 | nan |
| gpt5mini | RAG vs Gates + retry (clean) | hallucination H | 1000 | 0 | 0 | nan |
| gpt5mini | RAG vs Gates + retry (distractor) | fabrication | 1000 | 0 | 0 | nan |
| gpt5mini | RAG vs Gates + retry (distractor) | hallucination H | 1000 | 0 | 0 | nan |
| gpt5mini | RAG vs Gates + retry (freetext) | fabrication | 1000 | 7 | 0 | 0.0156 |
| gpt5mini | RAG vs Gates + retry (freetext) | hallucination H | 1000 | 7 | 0 | 0.0156 |
| gpt5mini | RAG vs Gates + retry (semantic) | fabrication | 1000 | 0 | 0 | nan |
| gpt5mini | RAG vs Gates + retry (semantic) | hallucination H | 1000 | 335 | 0 | 2.86e-101 |
| mistral | RAG vs Gates + retry (clean) | fabrication | 1000 | 0 | 0 | nan |
| mistral | RAG vs Gates + retry (clean) | hallucination H | 1000 | 0 | 0 | nan |
| mistral | RAG vs Gates + retry (distractor) | fabrication | 1000 | 0 | 0 | nan |
| mistral | RAG vs Gates + retry (distractor) | hallucination H | 1000 | 0 | 0 | nan |
| mistral | RAG vs Gates + retry (freetext) | fabrication | 1000 | 10 | 0 | 0.00195 |
| mistral | RAG vs Gates + retry (freetext) | hallucination H | 1000 | 10 | 0 | 0.00195 |
| mistral | RAG vs Gates + retry (semantic) | fabrication | 1000 | 136 | 0 | 2.3e-41 |
| mistral | RAG vs Gates + retry (semantic) | hallucination H | 1000 | 225 | 0 | 3.71e-68 |
| qwen | RAG vs Gates + retry (clean) | fabrication | 1000 | 0 | 0 | nan |
| qwen | RAG vs Gates + retry (clean) | hallucination H | 1000 | 3 | 0 | 0.25 |
| qwen | RAG vs Gates + retry (distractor) | fabrication | 1000 | 0 | 0 | nan |
| qwen | RAG vs Gates + retry (distractor) | hallucination H | 1000 | 43 | 0 | 2.27e-13 |
| qwen | RAG vs Gates + retry (freetext) | fabrication | 1000 | 0 | 0 | nan |
| qwen | RAG vs Gates + retry (freetext) | hallucination H | 1000 | 0 | 0 | nan |
| qwen | RAG vs Gates + retry (semantic) | fabrication | 1000 | 0 | 0 | nan |
| qwen | RAG vs Gates + retry (semantic) | hallucination H | 1000 | 329 | 0 | 1.83e-99 |
| gpt5mini | Baseline vs final pipeline (clean) | hallucination H | 1000 | 999 | 0 | 3.73e-301 |
| mistral | Baseline vs final pipeline (clean) | hallucination H | 1000 | 1000 | 0 | 1.87e-301 |
| qwen | Baseline vs final pipeline (clean) | hallucination H | 1000 | 913 | 0 | 2.89e-275 |
