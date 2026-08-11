# 检索评测结果

## 评测目标

评估问题对应的正确资料能否出现在 Top-K 检索结果中。当前脚本计算：

- `Recall@K`：正确来源是否出现在前 K 个结果中。
- `MRR`：正确来源首次出现位置的倒数均值。

## 离线基线

运行环境：

- Embedding：确定性 `hash` 后备方案
- Top-K：4
- 问题数：6

结果：

| 指标 | 数值 |
|---|---:|
| Recall@4 | 1.0000 |
| MRR | 0.9167 |

这组结果只证明评测链路和样例检索流程可以复现，不能代表真实业务场景下的泛化效果。后续应扩大评测集，并比较 Sentence Transformer、不同切分参数及 Top-K 设置。

## 复现命令

macOS / Linux：

```bash
RAG_EMBEDDING_PROVIDER=hash python scripts/evaluate.py
```

Windows PowerShell：

```powershell
$env:RAG_EMBEDDING_PROVIDER="hash"
python .\scripts\evaluate.py
```

