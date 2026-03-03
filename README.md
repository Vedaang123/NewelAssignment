📝 Swiggy Financial Insight Engine (RAG)
A high-precision RAG pipeline for automated financial analysis of Swiggy’s Annual Reports.
🚀 Overview
The Swiggy Financial Insight Engine is a specialized Retrieval-Augmented Generation (RAG) system designed to extract and analyze complex financial data from the Swiggy Annual Report FY24 (160+ pages).

Unlike generic chatbots, this system is strictly grounded in official data, ensuring that every answer—from "Contingent Liabilities" to "Revenue Growth"—is backed by a specific page reference and semantic context.

✨ Key Features
Semantic Financial Search: Uses sentence-transformers for deep contextual understanding of financial terminology.

Strict Grounding Guardrails: Custom prompt engineering prevents hallucinations; if the data isn't in the PDF, the AI won't "guess."

Persistent Vector Storage: Optimized with ChromaDB using cosine similarity for high-speed retrieval.

Confidence Scoring: Provides a mathematical similarity score for every response to ensure transparency.

Scalable API: Built with FastAPI for seamless integration with frontend dashboards.

🛠️ Tech Stack
LLM: Google Gemini 2.5 Flash (via langchain-google-genai)

Embeddings: HuggingFace all-MiniLM-L6-v2 (Local execution)

Vector DB: ChromaDB

Data Processing: PyPDFLoader, RecursiveCharacterTextSplitter

Backend: FastAPI, Pydantic, Uvicorn

📂 Project Structure
Plaintext
├── chroma_db/              # Persistent vector store files
├── data/
│   └── SwiggyReport.pdf    # Source financial document
├── .env                    # API keys (not in version control)
├── main.py                 # FastAPI server and RAG logic
├── requirements.txt        # Project dependencies
└── README.md
⚙️ Installation & Setup
Clone the repository

Bash
git clone https://github.com/your-username/swiggy-rag-assistant.git
cd swiggy-rag-assistant
Set up a virtual environment

Bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
Install dependencies

Bash
pip install -r requirements.txt
Configure Environment Variables
Create a .env file in the root directory:

Code snippet
GEMINI_API_KEY=your_google_gemini_api_key_here
Run the API

Bash
uvicorn main:app --reload
🖥️ Usage Example
Endpoint: POST /query
Payload:

JSON
{
  "query": "What were Swiggy's total expenses for FY24?"
}
Response:

JSON
{
  "answer": "As per the consolidated financial statements (Page 6), Swiggy's total expenses for the year ended March 31, 2024, were ₹139,474 Million, compared to ₹128,844 Million in FY23.",
  "sources": ["Source 1 (Page 5): Total expenses including Depreciation..."],
  "confidence_score": 0.925
}
🛡️ Financial Accuracy Guardrails
To maintain the integrity required for financial reporting, this system implements:

Low Temperature (0.1): Minimized randomness in LLM output.

Contextual Pinning: The system is instructed to use only provided context, ignoring training data about other companies.

Source Citation: Every answer includes the exact source snippet and page number.