import operator
import os
from typing import Annotated, List, TypedDict, Union
from langchain_openai import ChatOpenAI
from langchain_community.tools.tavily_search import TavilySearchResults
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
from langgraph.checkpoint.memory import MemorySaver

# --- 论文参数设置 ---
# 0-10分制，Tu=6, Tl=3
TRANS_UPPER_THRESHOLD = 6 
TRANS_LOWER_THRESHOLD = 3

# --- 1. 结构化输出定义 ---
class DocGrade(BaseModel):
    """对单个文档片段的相关性评分。"""
    score: int = Field(description="相关性分数，0-10分。10分为完全相关，0分为完全无关。")

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    question: str
    documents: List[str]      # 原始文档列表
    doc_scores: List[int]     # 对应的得分列表
    refined_knowledge: str    # 细化后的本地知识
    web_knowledge: str        # 联网搜索到的知识
    grade: str                # 最终决策结果

# --- 2. 初始化组件 ---
def get_llm():
    return ChatOpenAI(
        model=os.getenv("KIMI_MODEL", "moonshot-v1-8k"),
        api_key=os.getenv("KIMI_API_KEY_1"), 
        base_url=os.getenv("KIMI_BASE_URL"),
        temperature=0 # 评估需要高确定性
    )

llm = get_llm()
scorer = llm.with_structured_output(DocGrade)
tavily_search = TavilySearchResults(k=3)

# --- 3. 定义节点 (Nodes) ---

def retrieve(state: AgentState, retriever):
    print("--- [步骤 1] 执行检索 ---")
    last_msg = state["messages"][-1]
    question = last_msg[1] if isinstance(last_msg, tuple) else last_msg.content
    # 获取检索到的文档
    docs = retriever.invoke(question)
    return {"documents": [d.page_content for d in docs], "question": question}

def evaluate_documents(state: AgentState):
    """
    论文核心：逐个评估文档，基于阈值做决策
    """
    print("--- [步骤 2] 执行 CRAG 阈值评估 ---")
    question = state["question"]
    docs = state["documents"]
    
    doc_scores = []
    for i, doc in enumerate(docs):
        prompt = f"问题: {question}\n文档片段: {doc}\n请给该文档对问题的相关度打分 (0-10分)。"
        try:
            res = scorer.invoke(prompt)
            score = res.score
        except:
            score = 0
        print(f"  - 文档 {i+1} 评分: {score}")
        doc_scores.append(score)

    max_score = max(doc_scores) if doc_scores else 0
    
    # CRAG 触发逻辑
    if max_score > TRANS_UPPER_THRESHOLD:
        grade = "correct"
    elif max_score < TRANS_LOWER_THRESHOLD:
        grade = "incorrect"
    else:
        grade = "ambiguous"

    print(f"--- [决策] 评估结论: {grade.upper()} (最高分: {max_score}) ---")
    return {"grade": grade, "doc_scores": doc_scores}

def web_search(state: AgentState):
    print("--- [动作] 启动网络搜索 (纠正机制) ---")
    question = state["question"]
    try:
        search_results = tavily_search.invoke(question)
        search_content = "\n".join([r["content"] for r in search_results])
        return {"web_knowledge": search_content}
    except:
        return {"web_knowledge": "搜索失败。"}

def refine_knowledge(state: AgentState):
    """
    论文操作：Knowledge Refinement
    对相关文档进行去噪、分解和重组
    """
    print("--- [动作] 执行本地知识细化 (去噪) ---")
    docs = state["documents"]
    scores = state["doc_scores"]
    question = state["question"]
    
    # 仅保留及格的片段
    relevant_docs = [d for d, s in zip(docs, scores) if s >= TRANS_LOWER_THRESHOLD]
    context = "\n\n".join(relevant_docs)
    
    prompt = f"你是一个铁路技术专家。请从以下文档中提取与'{question}'直接相关的关键技术参数和标准条款，剔除无关的页码和格式信息：\n\n{context}"
    res = llm.invoke(prompt)
    return {"refined_knowledge": res.content}

def generate(state: AgentState):
    print("--- [步骤 3] 生成最终回答 ---")
    question = state["question"]
    local_k = state.get("refined_knowledge", "")
    web_k = state.get("web_knowledge", "")
    
    # 知识合并策略
    combined_knowledge = f"【本地标准参考】：\n{local_k}\n\n【外部补充信息】：\n{web_k}"
    
    prompt = f"""请作为铁路信号助手，基于以下知识回答问题。如果知识中存在矛盾（如直流/交流参数不同），请优先以本地标准为准并进行说明。
    
    参考知识：
    {combined_knowledge}
    
    用户问题：{question}
    """
    response = llm.invoke(prompt)
    return {"messages": [response]}

# --- 4. 构建图逻辑 ---

def create_crag_agent(retriever):
    workflow = StateGraph(AgentState)

    workflow.add_node("retrieve", lambda state: retrieve(state, retriever))
    workflow.add_node("evaluate", evaluate_documents)
    workflow.add_node("refine", refine_knowledge)
    workflow.add_node("web_search", web_search)
    workflow.add_node("generate", generate)

    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "evaluate")

    # 条件路由逻辑
    def route_action(state):
        if state["grade"] == "correct":
            return "refine"
        elif state["grade"] == "incorrect":
            return "search"
        else: # ambiguous 走搜索但保留本地
            return "both"

    workflow.add_conditional_edges(
        "evaluate",
        route_action,
        {
            "refine": "refine",
            "search": "web_search",
            "both": "web_search" # 这里逻辑上可以更复杂，目前search会覆盖
        }
    )

    # 路径汇合
    workflow.add_edge("refine", "generate")
    workflow.add_edge("web_search", "generate")
    workflow.add_edge("generate", END)

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)