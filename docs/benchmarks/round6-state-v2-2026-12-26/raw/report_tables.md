### 总榜

| # | 模型 | 总准确率 | 宏平均 | LoL | LOLM | 王者 | JCC PC | JCC App | p50 / p90 / p95 | $/千张 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | <img src="logos/kimi.svg" width="18" alt=""> kimi-k3.2-flash | 89.9% (268/298) | 89.6% | 84.9% | 94.3% | 88.7% | 92.9% | 87.5% | 3509/5749/6272 | $0.4907 |
| 2 | <img src="logos/openai.svg" width="18" alt=""> gpt-6-luna | 88.3% (263/298) | 88.1% | 83.3% | 88.6% | 93.5% | 95.2% | 80.0% | 2566/3556/3889 | $0.2341 |
| 3 | <img src="logos/deepseek.svg" width="18" alt=""> deepseek-v4.1-flash | 88.3% (263/298) | 87.3% | 93.9% | 86.4% | 95.2% | 76.2% | 85.0% | 2758/3908/4421 | $0.2381 |
| 4 | <img src="logos/deepseek.svg" width="18" alt=""> deepseek-v4.1-flash-fast | 87.9% (262/298) | 86.4% | 90.9% | 90.9% | 93.5% | 71.4% | 85.0% | 2214/3155/3492 | $0.4762 |
| 5 | <img src="logos/minimax.svg" width="18" alt=""> minimax-m3.1-flash | 87.2% (260/298) | 85.8% | 89.4% | 90.9% | 90.3% | 83.3% | 75.0% | 3361/5751/6845 | $0.4834 |
| 6 | <img src="logos/glm.svg" width="18" alt=""> glm-5.3-flash | 86.9% (259/298) | 86.2% | 87.9% | 90.9% | 83.9% | 88.1% | 80.0% | 2217/3299/3602 | $0.3482 |
| 7 | <img src="logos/qwen.svg" width="18" alt=""> qwen3.8-flash | 86.2% (257/298) | 85.5% | 83.3% | 89.8% | 88.7% | 90.5% | 75.0% | 3862/5884/6375 | $0.2908 |
| 8 | <img src="logos/xiaomi.svg" width="18" alt=""> mimo-v2.6-flash | 86.2% (257/298) | 85.4% | 86.4% | 90.9% | 83.9% | 85.7% | 80.0% | 3518/4955/5459 | $0.2709 |
| 9 | <img src="logos/openai.svg" width="18" alt=""> gpt-5.6-luna | 82.9% (247/298) | 81.8% | 80.3% | 86.4% | 88.7% | 81.0% | 72.5% | 2510/3584/3822 | $0.4744 |
| 10 | <img src="logos/hy4.svg" width="18" alt=""> hy4-flash | 80.2% (239/298) | 79.2% | 86.4% | 79.5% | 83.9% | 76.2% | 70.0% | 3960/5820/6328 | $0.1414 |

### 状态 best/worst

| 状态 | 帧 | 最佳 | 最低 | 说明 |
|---|---:|---|---|---|
| 大厅 `lobby` | 12 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 准备确认 `ready` | 11 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 选人 `champ_select` | 14 | glm-5.3-flash 100.0% | gpt-5.6-luna 67.9% | |
| 加载 `loading` | 8 | mimo-v2.6-flash 100.0% | hy4-flash 56.2% | |
| 对线/发育 `laning` | 13 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 61.5% | |
| 刷野/打野 `jungle` | 7 | qwen3.8-flash 71.4% | mimo-v2.6-flash 28.6% | |
| 团战 `teamfight` | 20 | gpt-5.6-luna 100.0% | glm-5.3-flash 95.0% | |
| 商店 `shop` | 5 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 阵亡 `dead` | 7 | gpt-6-luna 100.0% | hy4-flash 28.6% | |
| 强化选择 `augment` | 20 | deepseek-v4.1-flash 100.0% | qwen3.8-flash 100.0% | |
| 共享选秀 `carousel` | 4 | kimi-k3.2-flash 50.0% | qwen3.8-flash 0.0% | |
| 备战/布阵 `preparation` | 9 | deepseek-v4.1-flash 88.9% | hy4-flash 22.2% | |
| 自动战斗 `combat` | 8 | gpt-5.6-luna 100.0% | deepseek-v4.1-flash-fast 56.2% | |
| 结算 `ended` | 11 | deepseek-v4.1-flash 100.0% | minimax-m3.1-flash 95.5% | |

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