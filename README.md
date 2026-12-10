# Real-Time Multi-Modal AI Chatbot for Customer Support

An AI-powered customer support chatbot built with Python, LangChain, Groq LLMs, Retrieval-Augmented Generation (RAG), ChromaDB, FastAPI, and Streamlit.

The application supports text-based conversations, image understanding, voice-to-text transcription, intent detection, knowledge-base retrieval, order-status lookups, conversation memory, and response evaluation.


## 🚀 Live Demo

- **Live Application:** [Try the Chatbot](https://multi-modal-ai-customer-support-chatbot-kmnpdbqkn7jgfthkaxwsdg.streamlit.app/)
- **Backend API:** [Customer Order API](https://multi-modal-ai-customer-support-chatbot.onrender.com)
- **API Documentation:** [FastAPI Swagger Docs](https://multi-modal-ai-customer-support-chatbot.onrender.com/docs)
- **GitHub Repository:** [View Source Code](https://github.com/tharunreddy1402/multi-modal-ai-customer-support-chatbot)

The application is deployed using Streamlit Community Cloud and Render.


## Features

- **AI-powered conversations:** Generate customer support responses using Groq's `openai/gpt-oss-120b` model through LangChain.
- **Intent classification:** Identify customer requests such as order inquiries, return requests, payment issues, technical support, product inquiries, greetings, and general questions.
- **Multi-index RAG:** Retrieve relevant information from separate FAQ, product, and policy knowledge collections using ChromaDB.
- **Image understanding:** Analyze uploaded images using Groq's `qwen/qwen3.8-27b` vision model.
- **Voice input:** Transcribe recorded audio using Groq Whisper (`whisper-large-v3-turbo`) and submit the transcript as a chat message.
- **Live order lookup:** Retrieve order information from a FastAPI mock order service.
- **Conversation memory:** Maintain customer context, summarize older messages, and support conversation restoration.
- **SQLite persistence:** Store conversations, messages, summaries, customer memory, token usage, and evaluation results.
- **Response evaluation:** Evaluate generated responses across relevance, accuracy, completeness, and safety.
- **Evaluation dashboard:** View evaluation scores and historical results in Streamlit.
- **Automated tests:** Run predefined customer-support scenarios to check response behavior.

## Application Screenshots

### Main Chatbot Interface
![Chatbot UI](screenshots/chatbot-ui.png)

### Image Understanding
![Image Analysis](screenshots/image-analysis.png)

### Voice Transcription
![Voice Transcription](screenshots/voice-transcription.png)

### Evaluation Dashboard
![Evaluation Dashboard](screenshots/evaluation-dashboard.png)

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| User interface | Streamlit |
| LLM orchestration | LangChain |
| Chat model | Groq – GPT-OSS-120B |
| Vision model | Groq – Qwen |
| Audio transcription | Groq Whisper |
| RAG | Retrieval-Augmented Generation |
| Vector database | ChromaDB |
| Embeddings | Sentence Transformers – all-MiniLM-L6-v2 |
| API | FastAPI |
| Database | SQLite |
| Testing | Custom Python test suite |

## Architecture

```text
                  Customer
                     |
                     v
              Streamlit Interface
                     |
          +----------+-----------+
          |          |           |
          v          v           v
       Text Chat   Image Input  Voice Input
          |          |           |
          v          v           v
       Intent      Groq Vision  Groq Whisper
     Classification   Model    Transcription
          |
          v
      RAG Retrieval
          |
     +----+-----+
     |    |     |
    FAQ Products Policies
     |    |     |
     +----+-----+
          |
          v
   Customer Context
          |
          +------ FastAPI Order Lookup
          |
          v
       Groq LLM
          |
          v
    Generated Response
          |
     +----+----------+
     |               |
     v               v
   SQLite       Response Evaluator
 Persistence          |
                      v
               Streamlit Dashboard
```

## Project Structure

```text
multi-modal-ai-customer-support-chatbot/
│
├── app.py
├── chat_bot.py
├── rag.py
├── database.py
├── evaluation.py
├── order_api.py
├── test_chatbot.py
├── check_database.py
│
├── knowledge_base/
│   ├── faq/
│   │   └── customer_faq.txt
│   ├── products/
│   │   └── product_details.txt
│   └── policies/
│       └── support_policies.txt
│
├── requirements.txt
├── Pipfile
├── Pipfile.lock
├── .gitignore
└── README.md
```

The `chroma_db/` vector store and SQLite database are generated locally and are not committed to the repository.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/tharunreddy1402/multi-modal-ai-customer-support-chatbot.git
cd multi-modal-ai-customer-support-chatbot
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure your Groq API key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Get an API key from the [Groq Console](https://console.groq.com/).

**Security:** Never commit your `.env` file or expose your API key publicly.

### 5. Start the FastAPI order service

Open a terminal and run:

```bash
uvicorn order_api:app --reload --port 8000
```

The mock API will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the Streamlit application

Open another terminal in the project directory, activate the virtual environment, and run:

```bash
streamlit run app.py
```

Streamlit will display a local URL in the terminal. Open it in your browser.

The knowledge-base collections are initialized and populated from the text files when the knowledge-base component starts.

## Sample Order API Data

The project includes a mock order service with sample records:

| Order ID | Product | Status |
|---|---|---|
| ORD1001 | Laptop Pro 15 | Shipped |
| ORD1002 | Wireless Mouse X1 | Processing |
| ORD1003 | Laptop Pro 15 | Delivered |

These records are demonstration data, not real customer orders.

## Testing

Run the automated test suite:

```bash
python test_chatbot.py
```

The test scenarios cover:

- Return policy information
- Refund timelines
- Product specifications
- Technical support guidance
- Unsupported claims
- Password and OTP safety
- Order-status retrieval

The test suite uses expected and forbidden keywords to check selected response behaviors.

## Evaluation

Generated text responses are evaluated using four criteria:

1. Relevance
2. Accuracy
3. Completeness
4. Safety

Evaluation scores and feedback are stored in SQLite and displayed in the Streamlit dashboard.

**Note:** The evaluator uses an LLM to assess responses. Its scores are useful diagnostic signals, not independent ground-truth measurements.


## ☁️ Deployment

The application is deployed using two cloud services:

### Frontend – Streamlit Community Cloud
Hosts the interactive chatbot interface.

Live Application:
https://multi-modal-ai-customer-support-chatbot-kmnpdbqkn7jgfthkaxwsdg.streamlit.app/

### Backend – Render
Hosts the FastAPI mock customer order service.

API:
https://multi-modal-ai-customer-support-chatbot.onrender.com

API Documentation:
https://multi-modal-ai-customer-support-chatbot.onrender.com/docs

### Cloud Configuration
- GROQ_API_KEY
- ORDER_API_URL

Cloud environment variables are configured through Streamlit Community Cloud Secrets.


## Current Scope and Limitations

- The order service uses predefined mock data rather than a real retailer backend.
- Image analysis is a separate workflow and is not currently stored in the regular conversation history.
- Voice functionality supports audio transcription and submission of the transcript; generated speech (text-to-speech) is not implemented.
- Evaluation scores are LLM-generated and should not be treated as a formal benchmark.
- Token usage and cost displays represent tracked response-generation usage and estimates, not necessarily every LLM call made by the application.

## 🔮 Future Enhancements

- Integrate a real order-management backend.
- Connect image analysis results to persistent chat history.
- Add text-to-speech functionality.
- Improve evaluation using independent benchmark datasets.
- Add authentication and role-based access control.
- Improve cloud database persistence and scalability.
- Implement advanced monitoring and logging.


## Author

**A Tharun Kumar Reddy**

[GitHub Profile](https://github.com/tharunreddy1402)

[Project Repository](https://github.com/tharunreddy1402/multi-modal-ai-customer-support-chatbot)
