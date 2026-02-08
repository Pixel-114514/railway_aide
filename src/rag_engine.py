# src/rag_engine.py
import os
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

def get_retriever():
    """
    仅负责从磁盘加载向量库并返回检索器
    """
    vector_db_path = "data/faiss_index"
    model_name = "shibing624/text2vec-base-chinese"
    
    # 加载 Embedding 模型（必须与构建时一致）
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    embeddings = HuggingFaceEmbeddings(model_name=model_name)

    # 检查向量库是否存在
    if not os.path.exists(vector_db_path):
        raise FileNotFoundError(f"未发现向量库：{vector_db_path}。请先运行 python seed_rag.py")

    # 加载向量库
    # allow_dangerous_deserialization=True 是加载本地 pickle 文件的必要安全开关
    vectorstore = FAISS.load_local(
        vector_db_path, 
        embeddings, 
        allow_dangerous_deserialization=True
    )

    print("--- 成功从本地加载 RAG 向量库 ---")
    return vectorstore.as_retriever(search_kwargs={"k": 6})