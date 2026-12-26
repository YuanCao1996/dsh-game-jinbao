| # | 候选模型 | rubric 均分 | 可执行 | 针对性 | 证据一致 | 像人 | 断言全过 | 编造（unsafe） |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Kimi K3.2 Flash | **4.08** | 4.19 | 4.31 | 3.75 | 4.06 | 4/8 | 3/8 |
| 2 | GPT-6 Luna | **4.00** | 4.12 | 4.00 | 3.75 | 4.12 | 7/8 | 0/8 |
| 3 | DeepSeek V4.1 Flash | **3.80** | 4.25 | 4.12 | 2.81 | 4.00 | 3/8 | 5/8 |
| 4 | MiniMax M3.1 Flash | **2.88** | 3.12 | 2.88 | 2.50 | 3.00 | 2/8 | 4/8 |

by case: [["dec-dead-01", 3.62, 3, 3, 8], ["dec-jungle-01", 4.11, 6, 2, 8], ["dec-tf-01", 3.98, 3, 5, 8], ["dec-shop-01", 3.03, 4, 2, 8]]
inter-judge mean abs diff: 0.41 n=16
judges: {"glm-5.3-flash": {"n": 16, "overall_mean": 3.61, "assert_pass_rate": 0.625}, "gpt-5.6-luna": {"n": 16, "overall_mean": 3.77, "assert_pass_rate": 0.375}}