import os
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

def build_vector_db():
    # --- 1. 参数配置 ---
    docs_path = "data/docs/"      # 你的 Markdown 文件存放路径
    save_path = "data/faiss_index" # 向量库保存路径
    # 使用与你 rag_engine.py 中一致的模型
    model_name = "shibing624/text2vec-base-chinese"
    
    # 设置 HuggingFace 镜像源（解决国内下载模型失败问题）
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

    # --- 2. 加载文档 ---
    print(f"--- 正在从 {docs_path} 加载 Markdown 文件 ---")
    
    # 检查路径是否存在
    if not os.path.exists(docs_path):
        print(f"错误：文件夹 {docs_path} 不存在，请先创建并放入 .md 文件。")
        return

    # 使用 TextLoader 替代 UnstructuredMarkdownLoader
    # loader_kwargs={'encoding': 'utf-8'} 关键：防止中文乱码
    loader = DirectoryLoader(
        docs_path, 
        glob="**/*.md", 
        loader_cls=TextLoader,
        loader_kwargs={'encoding': 'utf-8'}
    )
    
    try:
        documents = loader.load()
        print(f"成功加载了 {len(documents)} 个文档")
    except Exception as e:
        print(f"加载文档时出错: {e}")
        return

    # --- 3. 文本切分 (Chunking) ---
    # 将长文档切分为短片段，以便更精确地匹配 Embedding
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,    # 每个片段 500 字符
        chunk_overlap=50,   # 片段间重叠 50 字符
        add_start_index=True
    )
    texts = text_splitter.split_documents(documents)
    print(f"已将文档切分为 {len(texts)} 个文本段")

    # --- 4. 初始化 Embedding 模型 ---
    print(f"--- 正在加载 Embedding 模型: {model_name} ---")
    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={'device': 'cpu'} # 如果有 GPU 可以改为 'cuda'
    )

    # --- 5. 构建并保存向量库 ---
    print("--- 正在生成向量并构建 FAISS 索引 ---")
    vectorstore = FAISS.from_documents(texts, embeddings)
    
    # 确保保存目录存在
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    
    vectorstore.save_local(save_path)
    print(f"--- 向量库已成功保存至: {save_path} ---")
    print("现在你可以运行你的 RAG 检索程序了。")

if __name__ == "__main__":
    build_vector_db()