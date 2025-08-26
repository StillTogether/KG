# KG Console — LlamaIndex + Neo4j 知识图谱控制台

一个可直接运行的知识图谱小系统：

- 上传文本/PDF/DOCX 构建并持久化到 Neo4j
- 基于自然语言问答并返回可执行 Cypher
- 自带前端控制台，后端 FastAPI 托管

在线演示方式：本地运行后访问 `http://localhost:8000`。

---

## 目录结构

```
KG/
├─ app.py                  # FastAPI 后端，上传/问答/静态托管/CORS
├─ requirements.txt        # 依赖
├─ .env                    # 环境变量（OpenAI/Neo4j）
├─ data/
│  └─ demo.txt                # 示例数据
└─ frontend/
   ├─ index.html           # 前端页面
   ├─ main.js              # 上传/提问逻辑
   └─ style.css            # 样式
```

---

## 快速开始

1) 安装依赖

```bash
pip install -r requirements.txt
```

2) 配置 `.env`

```env
OPENAI_API_KEY=sk-...
NEO4J_URI=neo4j+s://<your-instance>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=********
# 可选，默认 neo4j
NEO4J_DATABASE=neo4j
```

3) 启动服务

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

4) 打开浏览器访问 `http://localhost:8000`

---

## API 文档

### POST /upload

- form-data 字段：`file`
- 支持：`.txt/.md/.csv/.json/.pdf/.docx/.html/.rtf/.xml` 等
- 返回：`{"message":"知识图谱已更新并保存至 Neo4j。"}`
- 错误：400（无法解析/空文本），500（索引构建异常）

### POST /query

- Body: `{"query": "你的问题"}`
- 返回：`{"answer": "...", "cypher": "MATCH ... RETURN ..."}`（`cypher` 可能为空）
- 错误：400（索引未初始化），500（查询异常）

### GET /health

- 返回：`{"status":"ok"}`

示例 cURL：

```bash
curl -F "file=@data/demo.txt" http://localhost:8000/upload

curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query":"知识图谱和Neo4j的关系？"}'
```

---

## 核心代码概览（`app.py`）

- __环境与依赖加载__：`load_dotenv()` + `get_env()` 读取 `.env`
- __LLM/Embedding__：`OpenAI()` 与 `OpenAIEmbedding()`
- __图存__：`Neo4jPropertyGraphStore` 连接 `NEO4J_URI/USERNAME/PASSWORD/DATABASE`
- __抽取器/Schema__：`SchemaLLMPathExtractor` + `validation_schema` 约束实体/关系
- __全局索引__：`index: Optional[PropertyGraphIndex]`
- __CORS/静态托管__：`CORSMiddleware`，`StaticFiles(directory="frontend", html=True)`

### 关键端点与函数

- __`POST /upload`__（函数：`upload()`）
  - 解析文件：
    - `.pdf` 使用 `pdfminer.six` 抽取
    - `.docx` 使用 `python-docx` 抽取
    - 其他按多编码解码
  - 构建 `Document` 并调用：
    ```python
    PropertyGraphIndex.from_documents(
      documents,
      kg_extractors=[kg_extractor],
      property_graph_store=graph_store,
      embed_model=embed_model,
      show_progress=True,
    )
    ```

- __`POST /query`__（函数：`query_endpoint()`）
  - `ensure_index_initialized()` 确保索引已构建
  - 通过 `index.as_query_engine()` 查询并生成回答
  - 从响应元数据或文本中提取 `cypher`，若无则兜底生成

- __`GET /health`__：健康检查

---

## 前端说明（`frontend/`）

- __`index.html`__：输入 API 地址、上传区与问答区
- __`main.js`__：
  - `uploadFile()` → `POST /upload`
  - `ask()` → `POST /query`
  - 状态提示与结果渲染
- __`style.css`__：玻璃态卡片、霓虹渐变按钮与深色主题

---

## 常见问题

- __/query 提示索引未初始化__：先执行一次 `/upload`
- __PDF 抽取为空__：可能是扫描件，需要 OCR（可扩展 `pytesseract` + `pdf2image`）
- __Cypher 带三引号/围栏__：后端有清洗与兜底提示，若仍出现请反馈具体问句
- __Neo4j 连接失败__：检查 `.env` 与实例连通性

