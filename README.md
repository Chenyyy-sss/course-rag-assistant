# 基于 RAG 的课程资料智能问答系统

一个可本地运行、可离线演示的课程资料 RAG 项目。系统支持 PDF、Markdown、TXT 文档入库，通过中文文本切分、Embedding 和 Chroma 向量检索返回 Top-K 证据，并生成带页码、片段与来源信息的回答。

## 项目亮点

- **完整 RAG 链路**：文档解析 -> 中文切分 -> 向量化 -> 检索 -> 答案生成。
- **引用可追溯**：返回文件名、页码、片段编号、相关度和原文摘录。
- **两种运行模式**：无密钥时使用证据摘要；配置后可连接 OpenAI 兼容大模型。
- **可交互界面**：支持拖拽上传、资料管理、Top-K 调整、问答和引用卡片。
- **工程化保障**：上传校验、重复检测、异常处理、自动化测试与离线检索评测。
- **隐私边界清晰**：本地摘要模式不向外部服务发送检索片段。

## 系统架构

```mermaid
flowchart LR
    A[PDF / Markdown / TXT] --> B[文档解析]
    B --> C[递归文本切分]
    C --> D[Embedding]
    D --> E[(Chroma 向量库)]
    Q[用户问题] --> QE[Query Embedding]
    QE --> E
    E --> R[Top-K 证据与元数据]
    R --> G[证据约束 Prompt / 摘要模式]
    G --> O[回答与引用来源]
```

更详细的数据流与模块职责见 [项目架构与数据流](docs/项目架构与数据流.md)。

## 技术栈

- Python 3.10+
- FastAPI / Uvicorn
- LangChain Text Splitters
- ChromaDB
- Sentence Transformers
- PyPDF
- Pytest

## 快速启动

### 1. 克隆项目

```bash
git clone https://github.com/Chenyyy-sss/course-rag-assistant.git
cd course-rag-assistant
```

### 2. 创建环境并安装依赖

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

macOS / Linux：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

### 3. 启动服务

```bash
uvicorn app.main:app --reload
```

浏览器访问 <http://127.0.0.1:8000>，接口文档位于 <http://127.0.0.1:8000/docs>。

首次使用默认 Embedding 模型时需要下载 `BAAI/bge-small-zh-v1.5`。如果需要无网快速演示，可在 `.env` 中设置：

```dotenv
RAG_EMBEDDING_PROVIDER=hash
```

`hash` 是确定性的轻量后备方案，适合测试和离线演示；正式检索效果以 Sentence Transformer 模型为准。

## 导入样例资料

```bash
python scripts/ingest_samples.py
```

推荐问题：

1. 人工智能导论课程的考核方式是什么？
2. 课程项目需要提交哪些材料？
3. 如何判断机器学习模型过拟合？
4. Precision 和 Recall 分别适合关注什么场景？

## 连接大模型

系统调用标准的 `POST /chat/completions` 接口，可连接 OpenAI 或其他兼容服务：

```dotenv
RAG_LLM_PROVIDER=openai_compatible
RAG_LLM_BASE_URL=https://api.openai.com/v1
RAG_LLM_API_KEY=your_api_key
RAG_LLM_MODEL=gpt-4.1-mini
```

Prompt 要求模型仅依据检索证据回答、证据不足时拒答，并在事实后标注引用编号。这可以降低幻觉风险，但不能完全消除幻觉。

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/health` | 查看组件模式与已索引片段数量 |
| `POST` | `/api/documents/upload` | 上传、解析、切分并索引文档 |
| `GET` | `/api/documents` | 列出知识库文档 |
| `DELETE` | `/api/documents/{id}` | 删除文档及其向量片段 |
| `POST` | `/api/query` | 检索并生成带引用回答 |

查询示例：

```json
{
  "question": "课程项目如何评分？",
  "top_k": 4
}
```

## 测试与评估

```bash
pytest
```

离线运行评测：

```bash
RAG_EMBEDDING_PROVIDER=hash python scripts/evaluate.py
```

Windows PowerShell：

```powershell
$env:RAG_EMBEDDING_PROVIDER="hash"
python .\scripts\evaluate.py
```

当前测试覆盖文档解析、中文切分、Embedding、Chroma 增删查、重复上传、引用结构及 FastAPI 接口。样例评测集上的离线基线见 [评测结果](docs/evaluation-results.md)。

## 项目结构

```text
app/
  core/                 # 解析、切分、Embedding、向量库、生成器、RAG 编排
  static/               # 浏览器演示页面
  main.py               # FastAPI 路由和依赖组装
data/
  samples/              # 可公开演示的课程资料
  evaluation/           # 检索评测问题集
docs/                   # 架构说明与评测结果
scripts/                # 安装、启动、样例导入、测试、评估
tests/                  # 自动化测试
```

## 数据与安全

- `.env`、上传文件、Chroma 数据库、模型缓存和虚拟环境均不会提交到 Git。
- 使用外部大模型时，检索片段会随请求发送给所配置的 API 服务。
- 使用 `extractive` 模式时，不会调用外部大模型服务。
- 上传公开仓库前请确认样例资料不包含个人信息、内部资料或受限内容。

## 已知限制

- 当前评测集规模较小，只用于验证检索流程和指标计算。
- PDF 仅处理可提取文本，暂不支持扫描件 OCR。
- 当前未实现重排序器、混合检索和多轮会话记忆。

## License

[MIT](LICENSE)

