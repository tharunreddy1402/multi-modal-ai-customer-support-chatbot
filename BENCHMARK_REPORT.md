# Multi-Modal AI Customer Support Chatbot — Benchmark Report

## 1. Overview

This report records preliminary tests of intent classification, end-to-end chatbot response latency, RAG retrieval, conversation memory, summarization, context retention, and the FastAPI order service.

**Important:** These results come from small, controlled test samples. They are initial project benchmarks, not production-level accuracy, reliability, or scalability claims.

## 2. Results

| Component | Test cases / checks | Result | Additional measurement |
|---|---:|---:|---|
| Intent classification | 7 | 7 correct (100%) | Average: 0.29 s; min: 0.17 s; max: 0.49 s |
| End-to-end chatbot response | 3 | 3 successful | Average: 4.22 s; min: 2.87 s; max: 6.59 s |
| RAG retrieval availability | 6 | 6 returned results (100%) | Average: 0.0182 s; min: 0.0141 s; max: 0.0245 s |
| RAG expected-source matching | 6 | 6 matched expected source (100%) | Average: 0.0166 s |
| Customer memory | 3 checks | 3 passed (100%) | Runtime memory, follow-up recall, SQLite persistence |
| Conversation summarization | 3 checks | 3 passed (100%) | Summary generated, order ID retained, SQLite persistence |
| Summary context retention | 3 checks | 3 passed (100%) | Summary generated, order ID retained, follow-up recall |
| FastAPI order service | 4 | 4 passed (100%) | Average: 32.78 ms; min: 3.83 ms; max: 61.70 ms |

## 3. Test methodology and interpretation

### Intent classification
Seven predefined customer messages were passed through the intent classifier and compared with expected labels. All seven matched. This is a preliminary result from a small sample, not a reliable estimate of general classification accuracy.

### End-to-end chatbot response latency
Three questions covering return policy, product information, and order lookup were measured through the chatbot's complete response method. The 4.22-second average is end-to-end pipeline latency, not model-only latency.

### RAG retrieval availability
Six queries were checked to see whether retrieval returned at least one document. All six returned results. This measures retrieval availability, not whether the passages were relevant or factually sufficient.

### RAG expected-source matching
Six queries were checked for the expected knowledge-base source among the retrieved results. All six matched. This is a source-match check, not a human-rated semantic relevance or answer-correctness score.

### Customer memory
Three checks passed in one controlled conversation: the order ID was present in runtime memory, appeared in a follow-up response, and was persisted in SQLite. This is a functional check, not a broad memory-accuracy benchmark.

### Conversation summarization
Three checks passed: a summary was generated, the test order ID was present in it, and the summary was saved in SQLite.

### Summary context retention
A controlled conversation was summarized, then the chatbot was asked for the earlier order ID without repeating it in the follow-up. The summary retained the ID and the chatbot returned it. This tests one controlled recall example.

### FastAPI order service
Four order lookup requests were tested: three known sample order IDs and one unknown ID. All four returned the expected HTTP status codes. The latency is from the local test environment and should not be assumed to represent deployed Render latency.

## 4. Limitations

- Sample sizes are small (3–7 cases for most tests).
- The tests do not cover the full range of real customer language, ambiguous queries, or adversarial inputs.
- RAG retrieval and expected-source matching do not prove semantic relevance or answer correctness.
- Memory and summarization tests use a small number of controlled checks.
- Local API latency can differ from deployed latency because of network conditions, cold starts, and service load.
- LLM-generated evaluations are not independent ground truth.
- These results do not establish throughput, concurrency, uptime, or production scalability.

## 5. Recommended next improvements

1. Expand intent tests to at least 50–100 representative examples across supported intents.
2. Create a human-reviewed RAG test set with expected answers and relevant source passages.
3. Measure retrieval relevance with human ratings or suitable precision/recall metrics.
4. Run repeated API latency tests and report median and 95th-percentile latency separately for local and deployed environments.
5. Test memory and summarization over longer conversations with multiple entities, corrections, and irrelevant details.
6. Record benchmark date, environment, model identifier, and dataset version for reproducibility.

## 6. Resume-safe project statement

Implemented and tested a multi-modal AI customer-support chatbot with intent routing, multi-collection RAG, conversation memory and summarization, SQLite persistence, and a FastAPI order lookup service. Initial controlled benchmarks included 7/7 intent-label matches, 6/6 expected-source matches, and 4/4 API status-code checks; these small test sets are preliminary and are not production accuracy claims.

---
*Prepared from benchmark outputs recorded during project development. Update this report whenever tests, code, model versions, or deployment environments change.*
