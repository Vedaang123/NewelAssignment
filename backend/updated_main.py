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
from langchain_community.document_loaders import CSVLoader
from langchain_core.tools import tool

# --- 0. Setup and Configuration ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") 
CSV_FILE = os.getenv("DATABASE_LOC", "alumni_data.csv")
CHUNK_SIZE = 512
K_RETRIEVAL = 3 

if not GEMINI_API_KEY:
    print("FATAL ERROR: GEMINI_API_KEY not found.")
    exit(1)

# --- JACCARD SIMILARITY ---
def jaccard_similarity(text1: str, text2: str) -> float:
    def tokenize(text):
        words = re.findall(r'\b\w+\b', text.lower())
        return set(words)
    set1, set2 = tokenize(text1), tokenize(text2)
    if not set1 and not set2: return 1.0 
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    return intersection / union if union > 0 else 0.0

# --- 1. Define Tools ---
class CalculateAverage(BaseModel):
    numbers: List[float] = Field(..., description="Numerical values to be averaged.")

@tool(args_schema=CalculateAverage)
def calculate_average_experience(numbers: List[float]) -> str:
    """Calculates the average experience from a list of years."""
    if not numbers: return "Tool Error: No numerical data provided."
    avg = sum(numbers) / len(numbers)
    return f"The accurate calculated average is {avg:.2f} years."

# --- 2. Initialization ---
print("--- Initializing Dual-Brain RAG (CSV + Google Grounding) ---")

try:
    # BRAIN 1: The Local Data Expert (CSV + Math)
    # temperature=0 makes it very precise for data retrieval
    llm_data = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash", 
        temperature=0,
        api_key=GEMINI_API_KEY
    )
    # Bind ONLY the custom tool to avoid schema conflicts
    llm_data_with_tools = llm_data.bind_tools(tools=[calculate_average_experience])

    # BRAIN 2: The Search Expert (Live Web)
    # This instance ONLY handles Google Search to avoid the 400 error
    llm_search = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash", 
        temperature=0.7,
        api_key=GEMINI_API_KEY
    ).bind_tools(tools=[{"google_search": {}}])

    # Indexing: Local Embeddings
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={'device': 'cpu'}
    )

    loader = CSVLoader(file_path=CSV_FILE)
    documents = loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=20)
    splits = text_splitter.split_documents(documents)

    vectorstore = Chroma.from_documents(
        documents=splits, 
        embedding=embeddings,
        persist_directory="./chroma_db"
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": K_RETRIEVAL})
    
    # Updated Prompt: Instruct the model to admit when it lacks data
    template = """
    You are an expert alumni data assistant.
    Use the provided CONTEXT to answer. 
    
    1. If a calculation is needed, use the calculate_average_experience tool.
    2. If the answer is NOT in the context, you MUST say exactly: "I do not have this information in my local database."
    
    CONTEXT: {context}
    QUESTION: {input}
    """
    prompt = ChatPromptTemplate.from_template(template)
    document_chain = create_stuff_documents_chain(llm_data_with_tools, prompt)
    rag_chain = create_retrieval_chain(retriever, document_chain)
    
    print(" -> Dual-Brain RAG Chain ready.")

except Exception as e:
    print(f"An error occurred during RAG initialization: {e}")
    exit(1)

# --- 3. FastAPI Setup ---
app = FastAPI(title="Alumni RAG API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str
    context: list[str]
    jaccard_similarity: float
    source: str # Added to show where the answer came from

@app.post("/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest):
    try:
        # STEP 1: Try the Local CSV Data
        response = await rag_chain.ainvoke({"input": request.query})
        answer = response.get('answer', '')
        context_docs = response.get('context', [])
        
        source = "Local CSV Database"
        
        # STEP 2: Fallback to Google Search if Local Data is missing
        if "i do not have this information" in answer.lower():
            print(f" -> Local data missing for: {request.query}. Triggering Google Search...")
            search_result = await llm_search.ainvoke(request.query)
            answer = search_result.content
            source = "Google Live Search"

        # Calculate Jaccard for context (if available)
        score = 0.0
        if context_docs:
            score = jaccard_similarity(request.query, context_docs[0].page_content)

        return QueryResponse(
            answer=answer,
            context=[doc.page_content for doc in context_docs],
            jaccard_similarity=score,
            source=source
        )
    except Exception as e:
        print(f"Query Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))