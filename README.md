# TechBit Code Review Assistant
AI-powered Python code analysis with LangSmith Observability  
**Module 09 — AI Agent Observability and AgentOPs**

---

## 📁 Project Files

| File | Description |
|------|-------------|
| `code_review_assistant.py` | Main agent script — full pipeline, validation, test cases |
| `.env.template` | Template for API keys — copy to `.env` and fill in values |
| `requirements.txt` | All Python dependencies |
| `TechBit_CodeReview_Report.docx` | Full documentation report |
| `README.md` | This file — setup and run instructions |

---

## ⚙️ Prerequisites

- Python 3.9 or higher
- A **Google Gemini API key** → https://aistudio.google.com/app/apikey
- A **LangSmith API key** → https://smith.langchain.com → Settings → API Keys

---

## 🚀 Setup & Run (Step by Step)

### Step 1 — Clone / enter the project folder
```bash
cd techbit-code-review
```

### Step 2 — (Optional) Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Configure environment variables
```bash
cp .env.template .env
```
Then open `.env` and fill in:
```
GOOGLE_API_KEY=your_google_gemini_api_key_here
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=TechBit-CodeReview
```

### Step 5 — Run all test cases
```bash
python code_review_assistant.py test
```

### Step 6 — Review a custom code snippet
```bash
python code_review_assistant.py review "def foo(x): return eval(x)" "utility function"
```

---

## 🔍 View Observability Traces

1. Go to https://smith.langchain.com
2. Open project: **TechBit-CodeReview**
3. Click **Traces** to see every run with inputs, outputs, latency, and errors

---

## 🧪 Test Cases Included

| # | Scenario | Expected Outcome |
|---|----------|-----------------|
| TC-1 | Security vulnerability (`eval` + hardcoded secret) | Security issues flagged |
| TC-2 | Performance issue (O(n²) nested loops) | Optimization suggested |
| TC-3 | Well-written code (proper error handling) | High quality rating |
| TC-4 | Empty code snippet | Validation error (no API call) |
| TC-5 | Malformed Python (syntax error) | Syntax error caught |
| TC-6 | Logic error (off-by-one in prime check) | Logic bug identified |
| TC-7 | Missing exception handling | Best practice improvements listed |

---

## 🛠️ Tech Stack

- **LangChain** — Pipeline orchestration (LCEL)
- **Google Gemini 1.5 Flash** — AI model for code analysis
- **LangSmith** — Observability: tracing, metrics, error monitoring
- **Python AST** — Static syntax validation
- **python-dotenv** — Environment variable management
