# ==================================================================
# agents/knowledge/employee.py — 入职知识库
# ==================================================================
# 用途：为入职问题检索本地指南并提供出处。
# 难度：⭐⭐⭐⭐⭐（5 星）
# ==================================================================
# 核心概念：
#   - 文档切片、向量嵌入、Milvus
# 工作原理：
#   1. 离线切分资料，计算向量并建立索引。
#   2. 在线检索问题相关片段，组织答案和来源。
# ==================================================================

"""入职指南离线建库与在线检索。仅使用本机向量服务。"""
import hashlib
import math
import os
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree
import httpx
GUIDE = Path(__file__).resolve().parents[2] / "data/公司信息/公司新人指南.docx"
MODEL = "BAAI/bge-small-zh-v1.5"
DIM = 512
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

def chunks(path):
    with ZipFile(path) as z:
        root = ElementTree.fromstring(z.read("word/document.xml"))
    section, buf = "正文", ""
    for p in root.iter(W + "p"):
        text = "".join(t.text or "" for t in p.iter(W + "t")).strip()
        if not text:
            continue
        style = p.find("./" + W + "pPr/" + W + "pStyle")
        title = style is not None and style.get(W + "val", "").lower().startswith(("heading", "标题"))
        if buf and (title or len(buf) + len(text) > 400):
            yield section, buf
            buf = ""
        if title:
            section = text[:100]
        for i in range(0, len(text), 400):
            if i:
                yield section, buf
                buf = ""
            buf = (buf + "\n" + text[i:i+400]).strip()
    if buf:
        yield section, buf

def lexical():
    return os.getenv("EMPLOYEE_EMBED_MODE") == "lexical"

def terms(text):
    for word in re.findall(r"[一-鿿a-z0-9]+", text.lower()):
        for n in (2, 3):
            for i in range(len(word) - n + 1):
                yield word[i:i+n]

@lru_cache(maxsize=2)
def vocabulary(version):
    docs = [set(terms(t)) for _, t in chunks(GUIDE)]
    freq = Counter(term for doc in docs for term in doc)
    return {t: (i, 1 + math.log((1+len(docs))/(1+freq[t]))) for i, t in enumerate(sorted(freq))}

def dimension():
    return len(vocabulary(collection())) if lexical() else DIM

@lru_cache(maxsize=1)
def local_model():
    import onnxruntime
    from tokenizers import Tokenizer
    path = GUIDE.parents[2] / "out/bge-small-zh-v1.5"
    tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding()
    return tokenizer, onnxruntime.InferenceSession(str(path / "model.onnx"), providers=["CPUExecutionProvider"])

def embed(texts):
    if os.getenv("EMPLOYEE_EMBED_MODE") == "onnx":
        import numpy as np
        tokenizer, session = local_model()
        tokens = tokenizer.encode_batch(texts)
        inputs = {name: np.array([getattr(t, attr) for t in tokens], dtype=np.int64)
                  for name, attr in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                     ("token_type_ids", "type_ids"))}
        vectors = session.run(None, inputs)[0][:, 0, :]
        return (vectors / np.linalg.norm(vectors, axis=1, keepdims=True)).tolist()
    if lexical():
        vocab = vocabulary(collection())
        vectors = []
        for text in texts:
            vec = [0.0] * len(vocab)
            for term, count in Counter(terms(text)).items():
                if term in vocab:
                    idx, weight = vocab[term]
                    vec[idx] = (1 + math.log(count)) * weight
            vectors.append(vec)
        return vectors
    port = int(os.getenv("EMPLOYEE_EMBED_PORT", "8080"))
    resp = httpx.post(f"http://127.0.0.1:{port}/v1/embeddings", trust_env=False,
                      json={"model": MODEL, "input": texts}, timeout=20)
    resp.raise_for_status()
    data = sorted(resp.json()["data"], key=lambda x: x["index"])
    vectors = [item["embedding"] for item in data]
    if [x["index"] for x in data] != list(range(len(texts))) or any(
            len(v) != DIM or not all(map(math.isfinite, v)) or not any(v) for v in vectors):
        raise ValueError("向量数量或维度异常")
    return vectors

def client():
    from pymilvus import MilvusClient
    return MilvusClient(uri=os.getenv("EMPLOYEE_MILVUS_URI", "http://127.0.0.1:19530"), timeout=5)

def collection():
    # 每版独立集合，保留历史版本；旧文档无法混入新检索。
    prefix = "employee_knowledge_lexical_v1_" if lexical() else "employee_knowledge_"
    return prefix + hashlib.sha256(GUIDE.read_bytes()).hexdigest()[:16]

def ingest(db):
    name = collection()
    parts = list(chunks(GUIDE))
    if not parts:
        raise ValueError("没有可入库的段落")
    if not db.has_collection(collection_name=name):
        db.create_collection(collection_name=name, dimension=dimension(), metric_type="COSINE",
                             auto_id=False, enable_dynamic_field=True, consistency_level="Strong")
    for i in range(0, len(parts), 16):
        batch = parts[i:i+16]
        vectors = embed([section + "\n" + text for section, text in batch])
        rows = [{"id": i+j, "section": section, "content": text, "vector": vectors[j],
                 "source": GUIDE.name} for j, (section, text) in enumerate(batch)]
        db.upsert(collection_name=name, data=rows)
    db.flush(collection_name=name)
    return name, len(parts)

def answer(message):
    if lexical():
        message = re.sub("如何|怎么|什么|请问|要做|第一天", "", message)
    vector = embed([message])
    if not any(vector[0]):
        return "新人指南中未找到可靠依据，请联系行政部门确认。", []
    db = client()
    try:
        hits = db.search(collection_name=collection(), data=vector, limit=3,
                         output_fields=["source", "section", "content"], timeout=5)[0]
    finally:
        db.close()
    refs, texts = [], []
    for hit in hits:
        threshold = float(os.getenv("EMPLOYEE_LEXICAL_MIN_SCORE", "0.04")) if lexical() else float(os.getenv("EMPLOYEE_MIN_SCORE", "0.565"))
        if hit["distance"] >= threshold:
            row = hit["entity"]
            refs.append(f"{row['source']} · {row['section']} · #{hit['id']}")
            texts.append(row["content"])
    if not texts:
        return "新人指南中未找到可靠依据，请联系行政部门确认。", []
    # 原文摘录避免把内部文档交给外部模型。
    return "新人指南相关原文：\n" + "\n\n".join(texts), refs
if __name__ == "__main__":
    connection = client()
    try:
        print("集合及入库片段数", ingest(connection))
    finally:
        connection.close()
