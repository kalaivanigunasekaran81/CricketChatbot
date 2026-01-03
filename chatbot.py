import os
import re
from dotenv import load_dotenv

from langchain_ollama import ChatOllama
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

INDEX_PATH = "faiss_index"
MIN_CONTEXT_LENGTH = 50  # Minimum context length to consider valid
MIN_RELEVANCE_SCORE = 0.3  # Minimum similarity score for context relevance

class CricketChatbot:
    def __init__(self):
        # Embeddings
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

        # Vector store (retriever)
        if os.path.exists(INDEX_PATH):
            self.vectorstore = FAISS.load_local(
                INDEX_PATH, 
                self.embeddings,
                allow_dangerous_deserialization=True # Local file, safe in this context
            )
            # Configure retriever to get more relevant results
            self.retriever = self.vectorstore.as_retriever(
                search_kwargs={"k": 5}  # Retrieve top 5 most relevant documents
            )
        else:
            # Fallback or error if index doesn't exist
            print(f"WARNING: {INDEX_PATH} not found. Please run ingest.py.")
            self.retriever = None

        # LLM - Lower temperature for more factual, less hallucinatory responses
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.llm = ChatOllama(
            model="tinyllama",
            base_url=ollama_base_url,
            temperature=0.1  # Lower temperature for more deterministic answers
        )

        # Main prompt template with strict guardrails
        self.prompt = ChatPromptTemplate.from_template("""
You are an expert Cricket Umpire assistant. Your role is to answer questions STRICTLY based on the provided cricket rules context.

CRITICAL INSTRUCTIONS:
1. ONLY use information from the "Rules" section below. Do NOT use any external knowledge.
2. If the rules do not contain enough information to answer the question, respond with: "I cannot find specific information about this in the provided cricket rules. Please refer to the official rulebook or consult with a qualified umpire."
3. Do NOT make up, infer, or guess information that is not explicitly stated in the rules.
4. If the question is not about cricket rules, politely redirect: "I can only answer questions about cricket rules based on the official documentation provided."
5. Be precise and cite specific rule numbers or sections when available.

Rules:
{context}

Question: {question}

Answer (based ONLY on the rules above):
""")

        # Validation prompt to check if answer is grounded
        self.validation_prompt = ChatPromptTemplate.from_template("""
You are a fact-checker. Determine if the answer below is directly supported by the provided context.

Context:
{context}

Question: {question}

Answer to validate: {answer}

Respond with ONLY one word: "YES" if the answer is directly supported by the context, or "NO" if it contains information not in the context or appears to be made up.
""")

        self.output_parser = StrOutputParser()

    def _check_context_relevance(self, query: str, docs: list) -> bool:
        """Check if retrieved context is relevant to the query."""
        if not docs or len(docs) == 0:
            return False
        
        # Check if context has minimum length
        total_context = "\n\n".join(doc.page_content for doc in docs)
        if len(total_context.strip()) < MIN_CONTEXT_LENGTH:
            return False
        
        # Use embedding similarity as a relevance check
        try:
            import numpy as np
            
            query_embedding = self.embeddings.embed_query(query)
            doc_embeddings = self.embeddings.embed_documents([doc.page_content for doc in docs])
            
            # Calculate cosine similarity
            query_norm = np.linalg.norm(query_embedding)
            similarities = []
            for doc_emb in doc_embeddings:
                doc_norm = np.linalg.norm(doc_emb)
                if query_norm > 0 and doc_norm > 0:
                    similarity = np.dot(query_embedding, doc_emb) / (query_norm * doc_norm)
                    similarities.append(similarity)
            
            if similarities:
                avg_similarity = np.mean(similarities)
                return avg_similarity >= MIN_RELEVANCE_SCORE
            else:
                return len(total_context.strip()) > 0
        except ImportError:
            # If numpy is not available, use simple keyword matching as fallback
            query_lower = query.lower()
            context_lower = total_context.lower()
            query_words = set(query_lower.split())
            context_words = set(context_lower.split())
            overlap = len(query_words.intersection(context_words))
            return overlap >= 2  # At least 2 words should overlap
        except Exception:
            # If similarity check fails, assume relevant if context exists
            return len(total_context.strip()) > 0

    def _validate_answer(self, query: str, context: str, answer: str) -> bool:
        """Validate that the answer is grounded in the context."""
        try:
            validation_chain = self.validation_prompt | self.llm | self.output_parser
            validation_result = validation_chain.invoke({
                "question": query,
                "context": context,
                "answer": answer
            })
            
            # Check if validation says YES
            validation_result = validation_result.strip().upper()
            return "YES" in validation_result
        except Exception:
            # If validation fails, do a simple keyword check
            context_lower = context.lower()
            answer_lower = answer.lower()
            
            # Check for common hallucination indicators
            hallucination_phrases = [
                "i don't know",
                "cannot find",
                "not in the provided",
                "not available in",
                "unable to find"
            ]
            
            # If answer contains these phrases, it's likely a valid "I don't know" response
            if any(phrase in answer_lower for phrase in hallucination_phrases):
                return True
            
            # Simple check: if answer mentions cricket-related terms from context
            cricket_terms = ["cricket", "umpire", "rule", "law", "player", "ball", "bat", "wicket", "run"]
            if any(term in answer_lower for term in cricket_terms):
                return True
            
            return False

    def _sanitize_answer(self, answer: str) -> str:
        """Remove common hallucination patterns and sanitize answer."""
        # Remove disclaimers that might indicate hallucination
        answer = answer.strip()
        
        # If answer is too short or seems incomplete, flag it
        if len(answer) < 20:
            return "I cannot find specific information about this in the provided cricket rules. Please refer to the official rulebook or consult with a qualified umpire."
        
        # Check for common hallucination patterns
        hallucination_patterns = [
            r"^(I'm sorry|Sorry, but|Unfortunately, I|I apologize)",
            r"as an AI|as a language model|I am an AI"
        ]
        
        for pattern in hallucination_patterns:
            if re.search(pattern, answer, re.IGNORECASE):
                return "I cannot find specific information about this in the provided cricket rules. Please refer to the official rulebook or consult with a qualified umpire."
        
        return answer

    def get_answer(self, query: str):
        if not self.retriever:
             return {"answer": "I am not initialized yet. Please run the ingestion script.", "sources": []}

        try:
            # Retrieve context documents with more results for better coverage
            docs = self.retriever.invoke(query)
            
            # Guardrail 1: Check context relevance
            if not self._check_context_relevance(query, docs):
                return {
                    "answer": "I cannot find specific information about this in the provided cricket rules. The retrieved context does not appear to be relevant to your question. Please try rephrasing your question or refer to the official rulebook.",
                    "sources": []
                }
            
            context = "\n\n".join(doc.page_content for doc in docs)
            
            # Guardrail 2: Ensure context is not empty
            if not context or len(context.strip()) < MIN_CONTEXT_LENGTH:
                return {
                    "answer": "I cannot find specific information about this in the provided cricket rules. Please refer to the official rulebook or consult with a qualified umpire.",
                    "sources": []
                }

            # Build runnable chain
            chain = self.prompt | self.llm | self.output_parser

            # Invoke chain
            answer = chain.invoke({
                "question": query,
                "context": context
            })
            
            # Guardrail 3: Sanitize answer
            answer = self._sanitize_answer(answer)
            
            # Guardrail 4: Validate answer is grounded (optional, can be disabled for performance)
            # Uncomment the following lines for stricter validation (slower but more accurate)
            # if not self._validate_answer(query, context, answer):
            #     return {
            #         "answer": "I cannot find specific information about this in the provided cricket rules. Please refer to the official rulebook or consult with a qualified umpire.",
            #         "sources": []
            #     }

            sources = [
                doc.metadata.get("source", "Unknown")
                for doc in docs
            ]

            return {"answer": answer, "sources": list(set(sources))}

        except Exception as e:
            return {"answer": f"Error: {str(e)}", "sources": []}


# Singleton instance
chatbot = CricketChatbot()
