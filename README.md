# Cricket Rules Chatbot 🏏

A local RAG (Retrieval Augmented Generation) chatbot that answers questions about cricket rules using official documentation.

## 🚀 Tech Stack

- **Backend**: [FastAPI](https://fastapi.tiangolo.com/) (High-performance async web framework)
- **Results**: [Ollama](https://ollama.com/) running **Llama 3.2** (Local LLM)
- **Embeddings**: [HuggingFace](https://huggingface.co/) `all-MiniLM-L6-v2` (Local embeddings)
- **Vector DB**: [Pinecone](https://www.pinecone.io/) (Serverless vector storage)
- **dependency Manager**: [uv](https://github.com/astral-sh/uv) (Fast Python package installer)

## 📋 Prerequisites

1.  **Python 3.12+**
2.  **uv installed**:
    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```
3.  **Ollama installed** & Model Pulled:
    - Download [Ollama](https://ollama.com/)
    - Run: `ollama pull llama3.2`
4.  **Pinecone API Key**:
    - Sign up at [Pinecone](https://app.pinecone.io/)
    - Create an API key

## 🛠️ Setup

1.  **Clone the repository**:
    ```bash
    git clone <repo-url>
    cd Cricket_Chatbot
    ```

2.  **Environment Variables**:
    Create a `.env` file in the root directory:
    ```ini
    PINECONE_API_KEY=your_pinecone_api_key_here
    ```

3.  **Install Dependencies**:
    ```bash
    uv sync
    ```

4.  **Ingest Data**:
    - Place your PDF rulebooks in the `data/` folder.
    - Run the ingestion script to create embeddings and upload to Pinecone:
    ```bash
    uv run python ingest.py
    ```

## ▶️ Running the App

1.  **Start Ollama** (in a separate terminal):
    ```bash
    ollama serve
    ```

2.  **Start the Chatbot**:
    ```bash
    ./run.sh
    # OR
    uv run uvicorn main:app --reload
    ```

3.  **Access**:
    Open your browser at [http://127.0.0.1:8000](http://127.0.0.1:8000)

## 📁 Project Structure

- `main.py`: FastAPI application entrypoint.
- `chatbot.py`: Core RAG logic (LangChain + Ollama + Pinecone).
- `ingest.py`: Script to process PDFs and populate vector DB.
- `templates/index.html`: Chat interface.
- `data/`: Folder for Rulebook PDFs.
