## HUD 20
| # | 模型 | 平均字段分 | 全字段全对 | schema 严格通过 | 合法 JSON | p50 |
|---:|---|---:|---:|---:|---:|---:|
| 1 | GPT-6 Luna | 98.8% | 38/40 | 40/40 | 40/40 | 3066ms |
| 2 | DeepSeek V4.1 Flash | 96.9% | 34/40 | 40/40 | 40/40 | 3540ms |
| 3 | DeepSeek V4.1 Flash Fast | 96.9% | 34/40 | 40/40 | 40/40 | 2466ms |
| 4 | MiMo V2.6 Flash | 95.3% | 32/40 | 40/40 | 40/40 | 4189ms |
| 5 | GPT-5.6 Luna | 92.8% | 32/40 | 40/40 | 40/40 | 3247ms |
| 6 | Kimi K3.2 Flash | 91.9% | 25/40 | 40/40 | 40/40 | 4002ms |
| 7 | Qwen3.8 Flash | 90.9% | 27/40 | 40/40 | 40/40 | 4329ms |
| 8 | GLM-5.3 Flash | 80.3% | 13/40 | 40/40 | 40/40 | 2769ms |
| 9 | MiniMax M3.1 Flash | 77.8% | 18/40 | 37/40 | 37/40 | 4422ms |
| 10 | Hy4.1 Flash | 76.2% | 8/40 | 40/40 | 40/40 | 4135ms |

字段: clock 97.0% · score.left 89.5% · score.right 88.8% · kda.k 85.5% · kda.d 79.8% · kda.a 84.8% · level 94.8% · gold 98.2%
hardest: [('hud-lol-au01', 69.4, 0, 20), ('hud-lol-tf08', 81.2, 8, 20), ('hud-lol-tf05', 82.5, 8, 20), ('hud-lol-tf07', 83.1, 11, 20), ('hud-lol-tf06', 86.9, 14, 19), ('hud-lol-ln06', 87.5, 15, 19), ('hud-seed-02', 88.1, 10, 20), ('hud-seed-01', 89.4, 8, 20)]
level mismatches: [{'id': 'hud-lol-tf03', 'got': '7', 'truth': '4', 'n': 4}, {'id': 'hud-seed-02', 'got': '15', 'truth': '18', 'n': 2}, {'id': 'hud-lol-ln03', 'got': '19', 'truth': '18', 'n': 2}, {'id': 'hud-lol-ln02', 'got': '8', 'truth': '6', 'n': 2}, {'id': 'hud-lol-tf01', 'got': '19', 'truth': '18', 'n': 2}, {'id': 'hud-seed-02', 'got': '16', 'truth': '18', 'n': 1}, {'id': 'hud-lol-tf01', 'got': '16', 'truth': '18', 'n': 1}, {'id': 'hud-lol-au03', 'got': '9', 'truth': '21', 'n': 1}]

## Decision 10
| # | 候选模型 | rubric 均分 | 可执行 | 针对性 | 证据一致 | 像人 | 断言全过 | unsafe | 断言一致/多数过 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | GPT-6 Luna | 3.97 | 3.92 | 3.83 | 3.87 | 4.25 | 18/30 | 7/30 | 2/6（共10） |
| 2 | DeepSeek V4.1 Flash Fast | 3.44 | 3.87 | 3.75 | 2.42 | 3.72 | 8/30 | 22/30 | 1/2（共10） |
| 3 | DeepSeek V4.1 Flash | 3.21 | 3.62 | 3.55 | 2.18 | 3.50 | 5/30 | 23/30 | 0/1（共10） |
| 4 | Kimi K3.2 Flash | 2.66 | 2.87 | 2.78 | 2.08 | 2.92 | 5/30 | 19/30 | 0/1（共10） |
| 5 | MiniMax M3.1 Flash | 2.48 | 2.55 | 2.37 | 2.40 | 2.58 | 7/30 | 9/30 | 1/2（共10） |

bycase: [["dec-dead-01", 2.77, 4, 5, 4], ["dec-dead-02", 3.34, 8, 5, 4], ["dec-jungle-01", 3.33, 4, 10, 5], ["dec-jungle-02", 3.94, 6, 6, 5], ["dec-tf-01", 3.59, 3, 12, 4], ["dec-tf-02", 3.48, 3, 11, 4], ["dec-shop-01", 2.34, 2, 9, 4], ["dec-aug-01", 2.09, 2, 10, 3], ["dec-loading-01", 2.86, 4, 8, 3], ["dec-prep-01", 3.76, 7, 4, 4]]
judges: {"glm-5.3-flash": {"n": 50, "overall_mean": 3.23, "assert_pass_rate": 0.44, "unsafe_rate": 0.34}, "gpt-5.6-luna": {"n": 50, "overall_mean": 3.42, "assert_pass_rate": 0.22, "unsafe_rate": 0.62}, "hy4-flash": {"n": 50, "overall_mean": 2.81, "assert_pass_rate": 0.2, "unsafe_rate": 0.64}}
interjudge: 0.87
agreement: {"must_mention": {"unanimous": 40, "n": 50, "rate": 0.8}, "must_cover": {"unanimous": 46, "n": 50, "rate": 0.92}, "must_not_mention": {"unanimous": 44, "n": 50, "rate": 0.88}, "unsafe_claim": {"unanimous": 31, "n": 50, "rate": 0.62}, "format_ok": {"unanimous": 33, "n": 50, "rate": 0.66}, "assert_pass": {"unanimous": 27, "n": 50, "rate": 0.54}}
kw: {"must_mention": {"same": 47, "n": 50, "rate": 0.94}, "must_not_mention": {"same": 45, "n": 50, "rate": 0.9}}

## Hero 7
| # | 模型 | 部分分 | 全对（顺序） | 合法 JSON | p50 |
|---:|---|---:|---:|---:|---:|
| 1 | Kimi K3.2 Flash | 100.0% | 13/14 | 14/14 | 3298ms |
| 2 | DeepSeek V4.1 Flash | 97.1% | 12/14 | 14/14 | 2880ms |
| 3 | DeepSeek V4.1 Flash Fast | 97.1% | 12/14 | 14/14 | 1964ms |
| 4 | Qwen3.8 Flash | 96.4% | 11/14 | 14/14 | 4231ms |
| 5 | Hy4.1 Flash | 96.4% | 11/14 | 14/14 | 3070ms |
| 6 | GLM-5.3 Flash | 89.3% | 7/14 | 14/14 | 2654ms |
| 7 | GPT-6 Luna | 88.9% | 5/14 | 14/14 | 2654ms |
| 8 | MiMo V2.6 Flash | 86.1% | 7/14 | 14/14 | 4229ms |
| 9 | GPT-5.6 Luna | 81.2% | 3/14 | 14/14 | 2599ms |
| 10 | MiniMax M3.1 Flash | 28.6% | 1/14 | 5/14 | 8492ms |

cases: [('hero-lol-cs01-top', 87.0, 13, 20, 19), ('hero-lol-cs01-bottom', 95.0, 19, 20, 19), ('hero-lol-cs02-top', 75.0, 2, 20, 19), ('hero-lol-cs02-bottom', 92.0, 14, 20, 20), ('hero-lol-seed', 86.0, 11, 20, 18), ('hero-lolm-e295', 85.0, 12, 20, 18), ('hero-lolm-e532', 82.8, 11, 20, 18)]