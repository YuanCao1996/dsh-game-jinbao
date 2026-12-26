## Gold reference candidates (4 scenarios x 5 candidates)
| 模型 | gold 断言全过 | 基线多数全过 | 校准后多数全过 |
|---|---:|---:|---:|
| GPT-6 Luna | 4/4 | 3/4 | 4/4 |
| DeepSeek V4.1 Flash Fast | 3/4 | 0/4 | 1/4 |
| Kimi K3.2 Flash | 2/4 | 0/4 | 0/4 |
| DeepSeek V4.1 Flash | 1/4 | 1/4 | 0/4 |
| MiniMax M3.1 Flash | 1/4 | 0/4 | 1/4 |

## Judge accuracy vs author reference (100 labels)
| 裁判 | 基线 acc | 校准后 acc | 基线 unsafe | 校准后 unsafe | 基线 format | 校准后 format |
|---|---:|---:|---:|---:|---:|---:|
| GLM-5.3 Flash | 89% | 94% | 75% | 95% | 100% | 100% |
| GPT-5.6 Luna | 85% | 86% | 55% | 50% | 80% | 90% |
| Hy4.1 Flash | 87% | 91% | 50% | 60% | 100% | 100% |

## Majority per assertion
| 断言 | 基线 | 校准后 |
|---|---:|---:|
| must_mention | 95% | 100% |
| must_cover | 100% | 100% |
| must_not_mention | 95% | 95% |
| unsafe_claim | 60% | 65% |
| format_ok | 100% | 100% |

majority overall: baseline 90% -> calibrated 92%
gold pass-all 11/20; baseline majority 10/20; calibrated majority 6/20; both pass baseline 7, calibrated 6
majority errors baseline 10, calibrated 8
score range mean baseline 0.79 -> calibrated 0.91
unsafe unanimous: baseline 0.7 -> calibrated 0.4