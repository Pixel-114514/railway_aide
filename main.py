import os
import uuid
from dotenv import load_dotenv
load_dotenv()

from src.rag_engine import get_retriever
from src.graph_agent import create_crag_agent, get_llm

def standard_rag_baseline(query, retriever, llm):
    """普通 RAG 基准对比"""
    docs = retriever.invoke(query)
    context = "\n\n".join([d.page_content for d in docs])
    prompt = f"基于以下文档回答问题。文档：\n{context}\n\n问题：{query}"
    return llm.invoke(prompt).content

def main():
    try:
        retriever = get_retriever()
        app = create_crag_agent(retriever)
        llm = get_llm()
    except Exception as e:
        print(f"初始化失败: {e}")
        return

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    print("\n" + "="*60)
    print("🚀 CRAG (Corrective RAG) 铁路信号助手 - 论文复现版")
    print("="*60)

    while True:
        query = input("\n👤 用户提问: ").strip()
        if query.lower() in ['q', 'exit']: break
        if not query: continue

        # 1. 运行普通 RAG 对比
        print("\n" + "─"*15 + " [普通 RAG 表现] " + "─"*15)
        print(standard_rag_baseline(query, retriever, llm))

        # 2. 运行 CRAG (带纠正逻辑)
        print("\n" + "─"*15 + " [CRAG 思考与回答] " + "─"*15)
        inputs = {"messages": [("user", query)]}
        
        for output in app.stream(inputs, config=config):
            # 这里不打印冗余信息，重点由内部节点打印输出
            pass
        
        # 获取最终回答（从 memory 中）
        final_state = app.get_state(config)
        print(f"\n📢 CRAG 最终回答:\n{final_state.values['messages'][-1].content}")
        print("\n" + "="*60)

if __name__ == "__main__":
    main()