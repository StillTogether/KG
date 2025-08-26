import os
from typing import Optional
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from llama_index.core import Document, get_response_synthesizer
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core.indices.property_graph import (
    SchemaLLMPathExtractor,
    PropertyGraphIndex,
)
from typing import Literal
from llama_index.graph_stores.neo4j import Neo4jPropertyGraphStore
from dotenv import load_dotenv
import anyio
from llama_index.core.indices.property_graph import TextToCypherRetriever
import re
from io import BytesIO
from pdfminer.high_level import extract_text as pdf_extract_text
from docx import Document as DocxDocument


def get_env(name: str, required: bool = True, default: Optional[str] = None) -> str:
    val = os.getenv(name, default)
    if required and not val:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return val or ""

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
OPENAI_API_KEY = get_env("OPENAI_API_KEY")
NEO4J_URI = get_env("NEO4J_URI")
NEO4J_USERNAME = get_env("NEO4J_USERNAME")
NEO4J_PASSWORD = get_env("NEO4J_PASSWORD")
NEO4J_DATABASE = get_env("NEO4J_DATABASE", required=False, default="neo4j")


os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

app = FastAPI(title="KG FastAPI Service", version="0.1.0")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm = OpenAI(model="o3", temperature=0)
embed_model = OpenAIEmbedding(model="text-embedding-3-small")

  
entities = Literal["机构", "团队", "人物", "论文", "专利", "数据集", "模型", "技术", "任务", "会议", "期刊"]
relations = Literal[
    "隶属于", "合作", "发表于", "发表于", "提出了", "基于", "应用于",
    "引用了", "复现了", "训练于", "评测于", "授权于", "开发了"
]

validation_schema = {
    "机构": ["隶属于", "合作", "开发了", "提出了"],
    "团队": ["隶属于", "合作", "提出了", "开发了"],
    "人物": ["隶属于", "合作", "提出了", "开发了"],
    "论文": ["发表于", "引用了", "基于", "应用于", "复现了", "评测于"],
    "专利": ["授权于", "基于", "应用于"],
    "数据集": [],
    "模型": ["训练于", "评测于", "基于", "应用于"],
    "技术": ["基于", "应用于", "开发了"],
    "任务": [],
    "会议": [],
    "期刊": [],
}

kg_extractor = SchemaLLMPathExtractor(
    llm=llm,
    possible_entities=entities,
    possible_relations=relations,
    kg_validation_schema=validation_schema,
    strict=True,
)

graph_store = Neo4jPropertyGraphStore(
    username=NEO4J_USERNAME,
    password=NEO4J_PASSWORD,
    url=NEO4J_URI,
    database=NEO4J_DATABASE,
)


index: Optional[PropertyGraphIndex] = None


def ensure_index_initialized() -> PropertyGraphIndex:
    global index
    if index is None:
        raise HTTPException(status_code=400, detail="知识图谱索引尚未初始化，请先上传文件以构建索引后再查询。")
    return index


class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str
    cypher: Optional[str] = None

class UploadResponse(BaseModel):
    message: str


@app.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)):
    """
    Ingest an uploaded file's text content into the Neo4j-backed knowledge graph.
    The content is processed in-memory without saving to local disk.
    """
    global index

    try:
        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="上传的文件为空")
        filename = (file.filename or "").lower()
        text: Optional[str] = None
        try:
            if filename.endswith('.pdf'):
                bio = BytesIO(raw)
                text = pdf_extract_text(bio)
            elif filename.endswith('.docx'):
                doc = DocxDocument(BytesIO(raw))
                text = "\n".join(p.text for p in doc.paragraphs)
            else:
                for enc in ("utf-8", "gbk", "gb18030"):
                    try:
                        text = raw.decode(enc)
                        break
                    except Exception:
                        continue
        except Exception as ex:
            raise HTTPException(status_code=400, detail=f"文件解析失败: {ex}")

        if not text or not text.strip():
            raise HTTPException(status_code=400, detail="未能从文件中提取到文本内容")

        documents = [Document(text=text, metadata={"filename": file.filename})]

        def _build_index():
            return PropertyGraphIndex.from_documents(
                documents,
                kg_extractors=[kg_extractor],
                property_graph_store=graph_store,
                embed_model=embed_model,
                show_progress=True,
            )

        index = await anyio.to_thread.run_sync(_build_index)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传处理失败: {e}")

    return UploadResponse(message="知识图谱已更新并保存至 Neo4j。")


@app.post("/query", response_model=QueryResponse)
async def query_endpoint(req: QueryRequest) -> QueryResponse:
    """
    Query the knowledge graph using natural language and return the synthesized answer.
    """
    idx = ensure_index_initialized()

    try:
        response_synthesizer = get_response_synthesizer(llm=llm, verbose=True)
        query_engine = idx.as_query_engine(
            llm=llm,
            response_synthesizer=response_synthesizer,
            verbose=True,
            include_text=True,
        )
        resp = await anyio.to_thread.run_sync(query_engine.query, req.query)
        answer_text = str(resp)
        cypher = None
        if getattr(resp, "metadata", None) and "cypher_query" in resp.metadata:
            cypher = resp.metadata["cypher_query"]

        if not cypher and answer_text:
            try:
                m = re.search(r"```(?:cypher)?\s*([\s\S]*?)```", answer_text, re.IGNORECASE)
                if m and m.group(1).strip():
                    block = m.group(1).strip()
                    # basic cleanup similar to _clean_cypher
                    block = block.strip().strip('"').strip("'").strip()
                    if block.lower().startswith("cypher"):
                        block = block[len("cypher"):].strip()
                    cypher = block
            except Exception:
                pass
        if not cypher:
            def _gen_cypher(q: str) -> str | None:
                def _clean_cypher(s: str) -> str:
                    # remove code fences and language tags like ```cypher ... ```
                    s = s.strip()
                    s = re.sub(r"^```[a-zA-Z]*\s*", "", s)
                    s = re.sub(r"```\s*$", "", s)
                    s = s.strip().strip('"').strip("'").strip()
                    if s.lower().startswith("cypher"):
                        s = s[len("cypher"):].strip()
                    return s

                def _extract(obj) -> str | None:
                    if isinstance(obj, str):
                        return _clean_cypher(obj)
                    if isinstance(obj, dict):
                        for k in ("cypher", "cypher_query", "query", "statement", "cypherStatement"):
                            if k in obj and isinstance(obj[k], str) and obj[k].strip():
                                return _clean_cypher(obj[k])
                        meta = obj.get("metadata") if isinstance(obj.get("metadata"), dict) else None
                        if meta:
                            for k in ("cypher", "cypher_query"):
                                v = meta.get(k)
                                if isinstance(v, str) and v.strip():
                                    return _clean_cypher(v)
                    if isinstance(obj, (list, tuple)):
                        for it in obj:
                            got = _extract(it)
                            if got:
                                return got
                    for attr in ("cypher", "cypher_query", "query", "statement"):
                        v = getattr(obj, attr, None)
                        if isinstance(v, str) and v.strip():
                            return _clean_cypher(v)
                    meta = getattr(obj, "metadata", None)
                    if isinstance(meta, dict):
                        for k in ("cypher", "cypher_query"):
                            v = meta.get(k)
                            if isinstance(v, str) and v.strip():
                                return _clean_cypher(v)
                    return None

                try:
                    retriever = TextToCypherRetriever(graph_store, llm=llm, verbose=True)
                    if hasattr(retriever, "generate_cypher"):
                        out = retriever.generate_cypher(q)  # type: ignore[attr-defined]
                        got = _extract(out)
                        if got:
                            return got
                    if hasattr(retriever, "retrieve"):
                        out = retriever.retrieve(q)  # could be list/obj
                        got = _extract(out)
                        if got:
                            return got
                    call = getattr(retriever, "__call__", None)
                    if callable(call):
                        out = call(q)
                        got = _extract(out)
                        if got:
                            return got
                except Exception as e:
                    print(f"[TextToCypherRetriever] generation failed: {e}")
                try:
                    prompt = (
                        "你是一个将中文自然语言转换为 Neo4j Cypher 的助手。\n"
                        "- 仅输出一条可执行的 Cypher 语句，不要包含任何解释或代码块围栏。注意节点的属性，如name等一定要用英文。\n"
                        "- 使用我们图谱中的标签和关系：节点可能有标签 公司/产品/技术/人物/组织。\n"
                        "- 输出用双引号包裹的中文字符串。\n\n"
                        "问题：" + q + "\n"
                    )
                    out = llm.complete(prompt)
                    text = getattr(out, "text", str(out))
                    cleaned = _clean_cypher(text)
                    return cleaned if cleaned else None
                except Exception as e:
                    print(f"[LLM Cypher Fallback] failed: {e}")
                return None

            cypher_try = await anyio.to_thread.run_sync(_gen_cypher, req.query)
            if cypher_try:
                cypher = cypher_try
        return QueryResponse(answer=answer_text, cypher=cypher)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {e}")


@app.get("/health")
async def health():
    return {"status": "ok"}


frontend_dir = Path(__file__).with_name("frontend")
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
