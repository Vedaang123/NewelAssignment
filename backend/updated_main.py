import os
import time
import re 
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field 
from typing import List, Dict, Any

# LangChain Imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter 
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_classic.chains.combine_documents import create_stuff_documents_chain 
from langchain_classic.chains import create_retrieval_chain
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.tools import tool

# --- 0. Setup and Configuration ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") 
K_RETRIEVAL = 3 

if not GEMINI_API_KEY:
    print("FATAL ERROR: GEMINI_API_KEY not found.")
    exit(1)

# --- 1. Initialization ---
print("--- Initializing Swiggy Financial RAG ---")

try:
    # 1. Initialize Gemini Model (Strict mode)
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash", 
        temperature=0.1, # Crucial for financial data to prevent "creativity"
        api_key=GEMINI_API_KEY
    )

    # 2. Indexing: Local Embeddings & Vector Store
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    PERSIST_DIR = "./chroma_db"

    if os.path.exists(PERSIST_DIR):
        print(" -> Loading existing Vector Store from disk...")
        vectorstore = Chroma(
            persist_directory=PERSIST_DIR, 
            embedding_function=embeddings,
            collection_metadata={"hnsw:space": "cosine"} # Use cosine similarity
        )
    else:
        print(" -> No existing DB found. Indexing PDF for the first time...")
        loader = PyPDFLoader("data/SwiggyReport.pdf")
        documents = loader.load()
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, 
            chunk_overlap=200
        )
        splits = text_splitter.split_documents(documents)
        
        vectorstore = Chroma.from_documents(
            documents=splits, 
            embedding=embeddings, 
            persist_directory=PERSIST_DIR,
            collection_metadata={"hnsw:space": "cosine"}
        )
    
    retriever = vectorstore.as_retriever(search_kwargs={"k": K_RETRIEVAL})

    # 3. Prompt Construction
    template = """
    You are a specialized Swiggy Financial Assistant. Your goal is to answer questions based ONLY on the provided context from the Swiggy Annual Report.

    <context>
    {context}
    </context>

    Question: {input}

    Strict Rules:
    1. If the answer is not in the context, state: 'I am sorry, but the Swiggy Annual Report does not provide information regarding this query.'
    2. Do NOT use outside knowledge or the internet.
    3. If calculations are requested, perform them using ONLY the numbers found in the context.
    4. Cite the page numbers found in the metadata if possible.
    """
    prompt = ChatPromptTemplate.from_template(template)
    
    # 4. Chain Construction
    document_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(retriever, document_chain)
    
    print(" -> RAG Pipeline Online.")

except Exception as e:
    print(f"Initialization Failed: {e}")
    exit(1)

# --- 2. FastAPI Setup ---
app = FastAPI(title="Swiggy RAG API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str
    sources: List[str]
    confidence_score: float

@app.post("/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest):
    try:
        # 1. Debugging: See the query in the terminal
        print(f"--- Incoming Query: {request.query} ---")
        
        # 2. Execute Chain (Synchronous call to be safe)
        response = rag_chain.invoke({"input": request.query})
        
        answer = response.get('answer', '')
        context_docs = response.get('context', [])

        # 3. Safe Formatting of Sources
        sources = []
        for i, doc in enumerate(context_docs):
            page_num = doc.metadata.get('page', 'Unknown')
            snippet = doc.page_content[:150].replace('\n', ' ')
            sources.append(f"Source {i+1} (Page {page_num}): {snippet}...")

        # 4. Confidence Score Logic (Using Semantic Cosine Similarity)
        confidence_score = 0.0
        if context_docs:
            # Manually get the distance score for the best match
            results_with_scores = vectorstore.similarity_search_with_score(request.query, k=1)
            if results_with_scores:
                # distance ranges from 0 (perfect) to ~1+ (irrelevant)
                distance = results_with_scores[0][1]
                # Convert cosine distance to similarity score
                confidence_score = max(0, 1 - distance)

        print("--- Query Successful ---")
        return QueryResponse(
            answer=answer,
            sources=sources,
            confidence_score=round(confidence_score, 3)
        )

    except Exception as e:
        print(f"CRITICAL ERROR: {str(e)}") 
        import traceback
        traceback.print_exc() 
        raise HTTPException(status_code=500, detail=str(e))