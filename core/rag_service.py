import os

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma


# 初始化嵌入模型 (复用之前配置好的 nomic-embed-text)
embedding_model = OllamaEmbeddings(model="nomic-embed-text")
DB_PATH = os.getenv("CHROMA_RAG_DB_PATH", "./chroma_rag_db")


# 把数据存储到语义数据库
def process_and_store_file(file_path, user_id):
    """后台任务：解析文件并存入该用户的专属向量库。"""
    print("===== 开始存储向量 =====")
    normalized_path = str(file_path)
    if normalized_path.lower().endswith(".pdf"):
        doc = PyPDFLoader(file_path).load()
    elif normalized_path.lower().endswith(".txt"):
        doc = TextLoader(file_path, encoding="utf-8").load()
    else:
        raise ValueError("不支持的文件格式，仅支持 .txt 和 .pdf")

    doc_spliter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=50,
        add_start_index=True,
    )
    all_docs = doc_spliter.split_documents(doc)

    collection_name = f"user_{user_id}_docs"

    my_company_collection = Chroma(
        collection_name=collection_name,
        embedding_function=embedding_model,
        persist_directory=DB_PATH,
    )

    my_company_collection.add_documents(all_docs)
    print(f"成功写入 {len(all_docs)} 条向量到集合 {collection_name}")
    print(f"===== 存储完成，共存储 {len(all_docs)} 条向量 =====")
    return len(all_docs)


def process_and_stor_file(file_path, user_id):
    """兼容旧调用名。"""
    return process_and_store_file(file_path, user_id)


def retrieve_user_documents(user_id, search_query, k=2):
    """
    供智能体调用的检索工具：只查当前用户的专属知识库
    :param user_id:
    :param search_query:
    :return:
    """
    # 指定表名称
    collection_name = f"user_{user_id}_docs"

    my_company_collection = Chroma(
        collection_name=collection_name,
        embedding_function=embedding_model,
        persist_directory=DB_PATH,
    )

    if not search_query:
        return []

    result_docs = my_company_collection.similarity_search(search_query, k=k)
    return [
        {
            "content": doc.page_content,
            "metadata": doc.metadata,
        }
        for doc in result_docs
    ]


def retrieve_user_from_knowledge(user_id, search_query, k=2):
    docs = retrieve_user_documents(user_id, search_query, k=k)
    if not docs:
        return ""

    context = "\n\n".join(
        f"[您的专属参考资料]\n{doc['content']}" for doc in docs
    )
    return context
