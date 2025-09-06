# -*- coding: utf-8 -*-
from flask import Flask, request, jsonify
from neo4j import GraphDatabase
import openai

app = Flask(__name__)

# ===========================
# 1. Neo4j Aura 连接信息
# ===========================
URI = "neo4j+s://0e219a1a.databases.neo4j.io"
USER = "neo4j"
PASS = "DBkaAYfieJAZhgR7AEU_MLw61u3Y2El9-05htVECgQo"

driver = GraphDatabase.driver(URI, auth=(USER, PASS))

# ===========================
# 2. 阿里云 DashScope Qwen API 配置（OpenAI兼容格式）
# ===========================
openai.api_key = "sk-8e1317bf46674a3ebfb58f85aa63df54"  # 你的阿里云DashScope Key
openai.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"  # 固定地址

# ===========================
# 3. 自然语言转 Cypher
# ===========================
def natural_to_cypher(question):
    prompt = f"""
你是一个 Cypher 查询生成助手，用户会问你关于合金研究的问题，
你需要基于 Neo4j 图谱生成 Cypher 语句。

要求：
- 只输出 Cypher 语句，不要其他解释
- 节点类型包括: Material, Element, Property, Category, Keyword
- 关系包括: BELONGS_TO, HAS_KEYWORD, HAS_PROPERTY, HAS_PROPERTY_CATEGORY, CONTAINS

问题: {question}
"""
    resp = openai.ChatCompletion.create(
        model="qwen-turbo",  # 换成低消耗免费模型
        messages=[{"role": "user", "content": prompt}]
    )
    return resp.choices[0].message["content"].strip("```cypher").strip("```").strip()

# ===========================
# 4. Flask API
# ===========================
@app.route("/query", methods=["POST"])
def query_neo4j():
    data = request.json
    question = data.get("query", "")
    if not question:
        return jsonify({"error": "no query"}), 400

    # 1. 自然语言转 Cypher
    cypher = natural_to_cypher(question)

    # 2. 执行 Neo4j 查询
    with driver.session() as session:
        rows = list(session.run(cypher))

    # 3. 返回结果
    result = [dict(r) for r in rows]
    return jsonify({
        "question": question,
        "cypher": cypher,
        "result": result
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
