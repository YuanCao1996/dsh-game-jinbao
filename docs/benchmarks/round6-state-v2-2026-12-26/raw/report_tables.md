### 总榜

| # | 模型 | 总准确率 | 宏平均 | LoL | LOLM | 王者 | JCC PC | JCC App | p50 / p90 / p95 | $/千张 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | <img src="logos/kimi.svg?v=2" width="18" alt=""> kimi-k3.2-flash | 91.3% (272/298) | 90.6% | 84.9% | 98.9% | 88.7% | 92.9% | 87.5% | 3509/5749/6272 | $0.4907 |
| 2 | <img src="logos/openai.svg?v=2" width="18" alt=""> gpt-6-luna | 89.6% (267/298) | 89.1% | 83.3% | 93.2% | 93.5% | 95.2% | 80.0% | 2566/3556/3889 | $0.2341 |
| 3 | <img src="logos/deepseek.svg?v=2" width="18" alt=""> deepseek-v4.1-flash | 89.6% (267/298) | 88.2% | 93.9% | 90.9% | 95.2% | 76.2% | 85.0% | 2758/3908/4421 | $0.2381 |
| 4 | <img src="logos/deepseek.svg?v=2" width="18" alt=""> deepseek-v4.1-flash-fast | 89.3% (266/298) | 87.3% | 90.9% | 95.5% | 93.5% | 71.4% | 85.0% | 2214/3155/3492 | $0.4762 |
| 5 | <img src="logos/glm.svg?v=2" width="18" alt=""> glm-5.3-flash | 88.3% (263/298) | 87.1% | 87.9% | 95.5% | 83.9% | 88.1% | 80.0% | 2217/3299/3602 | $0.3482 |
| 6 | <img src="logos/minimax.svg?v=2" width="18" alt=""> minimax-m3.1-flash | 88.3% (263/298) | 86.5% | 89.4% | 94.3% | 90.3% | 83.3% | 75.0% | 3361/5751/6845 | $0.4834 |
| 7 | <img src="logos/qwen.svg?v=2" width="18" alt=""> qwen3.8-flash | 87.6% (261/298) | 86.4% | 83.3% | 94.3% | 88.7% | 90.5% | 75.0% | 3862/5884/6375 | $0.2908 |
| 8 | <img src="logos/xiaomi.svg?v=2" width="18" alt=""> mimo-v2.6-flash | 87.6% (261/298) | 86.3% | 86.4% | 95.5% | 83.9% | 85.7% | 80.0% | 3518/4955/5459 | $0.2709 |
| 9 | <img src="logos/openai.svg?v=2" width="18" alt=""> gpt-5.6-luna | 84.2% (251/298) | 82.7% | 80.3% | 90.9% | 88.7% | 81.0% | 72.5% | 2510/3584/3822 | $0.4744 |
| 10 | <img src="logos/hy4.svg?v=2" width="18" alt=""> hy4-flash | 81.5% (243/298) | 80.1% | 86.4% | 84.1% | 83.9% | 76.2% | 70.0% | 3960/5820/6328 | $0.1414 |

### 状态 best/worst

| 状态 | 帧 | 最佳 | 最低 | 说明 |
|---|---:|---|---|---|
| 大厅 | 12 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 准备确认 | 11 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 选人 | 14 | glm-5.3-flash 100.0% | gpt-5.6-luna 67.9% | |
| 加载 | 8 | mimo-v2.6-flash 100.0% | hy4-flash 56.2% | |
| 对线/发育 | 15 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 66.7% | |
| 刷野/打野 | 5 | qwen3.8-flash 100.0% | mimo-v2.6-flash 40.0% | |
| 团战 | 20 | gpt-5.6-luna 100.0% | glm-5.3-flash 95.0% | |
| 商店 | 5 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 阵亡 | 7 | gpt-6-luna 100.0% | hy4-flash 28.6% | |
| 强化选择 | 20 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 共享选秀 | 4 | kimi-k3.2-flash 50.0% | qwen3.8-flash 0.0% | |
| 备战/布阵 | 9 | deepseek-v4.1-flash 88.9% | hy4-flash 22.2% | |
| 自动战斗 | 8 | gpt-5.6-luna 100.0% | deepseek-v4.1-flash-fast 56.2% | |
| 结算 | 11 | deepseek-v4.1-flash 100.0% | minimax-m3.1-flash 95.5% | |

### 共同 141 帧 R4→R6

| 模型 | R4 | R6 | Δ |
|---|---:|---:|---:|
| kimi-k3.2-flash | 92.2% | 93.3% | +1.1pt |
| gpt-6-luna | 85.5% | 91.1% | +5.7pt |
| deepseek-v4.1-flash | 82.6% | 90.4% | +7.8pt |
| deepseek-v4.1-flash-fast | 83.7% | 89.4% | +5.7pt |
| minimax-m3.1-flash | 79.4% | 88.6% | +9.2pt |
| glm-5.3-flash | 85.8% | 89.0% | +3.2pt |
| qwen3.8-flash | 86.9% | 86.9% | +0.0pt |
| mimo-v2.6-flash | 87.6% | 89.7% | +2.1pt |
| gpt-5.6-luna | 80.5% | 85.5% | +5.0pt |
| hy4-flash | 72.7% | 81.2% | +8.5pt |

### 强化符文 pilot

| 模型 | 部分分 | 3/3 全对 | 合法 JSON | p50 |
|---|---:|---:|---:|---:|
| qwen3.8-flash | 96.6% | 108/118 | 118/118 | 2935ms |
| kimi-k3.2-flash | 92.7% | 108/118 | 110/118 | 3070ms |
| mimo-v2.6-flash | 92.7% | 96/118 | 118/118 | 2835ms |
| gpt-6-luna | 84.5% | 79/118 | 117/118 | 1497ms |
| glm-5.3-flash | 78.2% | 63/118 | 115/118 | 1134ms |