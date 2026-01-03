# Guardrails Implementation 🛡️

This document describes the guardrails implemented to prevent LLM hallucinations in the Cricket Chatbot.

## Problem

Small language models like TinyLlama can hallucinate or generate information not present in the provided context. This is especially problematic for a RAG system where accuracy is critical.

## Solution: Multi-Layer Guardrails

### 1. **Improved Prompt Engineering** ✅

The prompt now includes strict instructions:
- **Explicit context-only requirement**: "ONLY use information from the 'Rules' section"
- **Clear fallback instruction**: If information is missing, respond with a specific message
- **Prohibition of guessing**: "Do NOT make up, infer, or guess information"
- **Domain restriction**: Only answer cricket rule questions

**Location**: `chatbot.py` lines 45-61

### 2. **Temperature Reduction** ✅

- Reduced from `0.7` to `0.1` for more deterministic, factual responses
- Lower temperature reduces creativity and hallucination risk

**Location**: `chatbot.py` line 41

### 3. **Context Relevance Validation** ✅

Before generating an answer, the system checks if retrieved context is actually relevant:

- **Minimum context length check**: Ensures context has sufficient content (50+ characters)
- **Embedding similarity check**: Calculates cosine similarity between query and retrieved documents
- **Fallback keyword matching**: If embeddings fail, uses word overlap as backup
- **Threshold**: Minimum similarity score of 0.3 required

**Location**: `chatbot.py` lines 82-120

### 4. **Answer Sanitization** ✅

Post-generation filtering removes common hallucination patterns:

- **Short answer detection**: Answers < 20 characters are flagged
- **AI disclaimer removal**: Detects phrases like "as an AI" or "I'm sorry"
- **Pattern matching**: Uses regex to catch common hallucination indicators

**Location**: `chatbot.py` lines 145-164

### 5. **Answer Validation (Optional)** ✅

A secondary validation step can verify answers are grounded:

- **LLM-based validation**: Uses the same LLM to fact-check the answer
- **Keyword fallback**: If validation fails, checks for cricket-related terms
- **Currently disabled**: Commented out for performance (can be enabled for stricter checks)

**Location**: `chatbot.py` lines 107-143, 202-208

### 6. **Enhanced Retriever Configuration** ✅

- Retrieves top 5 most relevant documents (increased from default)
- Better coverage of relevant context

**Location**: `chatbot.py` line 30

## Configuration Parameters

```python
MIN_CONTEXT_LENGTH = 50      # Minimum context length to consider valid
MIN_RELEVANCE_SCORE = 0.3    # Minimum similarity score for context relevance
```

## Guardrail Flow

```
User Query
    ↓
Retrieve Documents (k=5)
    ↓
[Guardrail 1] Check Context Relevance
    ├─ No relevant context → Return "I cannot find..."
    └─ Relevant context → Continue
    ↓
[Guardrail 2] Check Context Length
    ├─ Too short → Return "I cannot find..."
    └─ Sufficient → Continue
    ↓
Generate Answer with Strict Prompt
    ↓
[Guardrail 3] Sanitize Answer
    ├─ Detects hallucination patterns → Replace with "I cannot find..."
    └─ Clean answer → Continue
    ↓
[Guardrail 4] Validate Answer (Optional)
    ├─ Not grounded → Return "I cannot find..."
    └─ Grounded → Return answer
    ↓
Return Answer + Sources
```

## Performance Considerations

- **Context relevance check**: Adds ~100-200ms per query (embedding calculation)
- **Answer validation**: Adds ~500-1000ms per query (additional LLM call)
  - Currently disabled by default (commented out)
  - Enable for stricter validation if needed

## Testing Recommendations

1. **Test with out-of-domain questions**: Should redirect to cricket rules only
2. **Test with insufficient context**: Should return "I cannot find..." message
3. **Test with valid cricket questions**: Should provide accurate, grounded answers
4. **Monitor for hallucination patterns**: Watch for made-up rule numbers or details

## Future Improvements

1. **Confidence scoring**: Add confidence scores to answers
2. **Source citation**: More explicit citation of rule numbers/sections
3. **Multi-step validation**: Chain of thought validation for complex questions
4. **Fine-tuning**: Fine-tune TinyLlama on cricket rules for better adherence
5. **Larger model option**: Allow switching to larger models (e.g., llama2) for better accuracy

## Enabling Stricter Validation

To enable the optional answer validation (slower but more accurate):

1. Uncomment lines 204-208 in `chatbot.py`
2. This will add an additional LLM call to verify each answer
3. Expect ~500-1000ms additional latency per query

