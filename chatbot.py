import os
from dotenv import load_dotenv

from langchain_ollama import ChatOllama
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

INDEX_NAME = "cricket-rules-free"

class CricketChatbot:
    def __init__(self):
        self.pinecone_api_key = os.getenv("PINECONE_API_KEY")

        if not self.pinecone_api_key:
            raise ValueError("API keys missing in .env")

        # Embeddings
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

        # Vector store (retriever)
        self.vectorstore = PineconeVectorStore(
            index_name=INDEX_NAME,
            embedding=self.embeddings
        )
        self.retriever = self.vectorstore.as_retriever()

        # LLM
        self.llm = ChatOllama(
            model="llama3.2",
            temperature=0
        )

        # Prompt template
        self.prompt = ChatPromptTemplate.from_template("""
        You are an expert Cricket Umpire and Rules Assistant.
        Use ONLY the context below (official cricket rules) to answer the question.
        If the answer is not in the context, say:
        "I couldn't find a specific rule for that in my database."

        Context:
        {context}

        Question:
        {question}

        Answer:
        """)

        self.output_parser = StrOutputParser()

    def get_answer(self, query: str):
        try:
            # Retrieve context documents
            docs = self.retriever.invoke(query)
            context = "\n\n".join(doc.page_content for doc in docs)

            # Build runnable chain
            chain = self.prompt | self.llm | self.output_parser

            # Invoke chain
            answer = chain.invoke({
                "question": query,
                "context": context
            })

            sources = [
                doc.metadata.get("source", "Unknown")
                for doc in docs
            ]

            return {"answer": answer, "sources": list(set(sources))}

        except Exception as e:
            return {"answer": f"Error: {str(e)}", "sources": []}


# Singleton instance
chatbot = CricketChatbot()
