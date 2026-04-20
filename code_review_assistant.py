"""
TechBit Code Review Assistant
AI-powered Python code analysis with LangSmith observability.
Uses LangChain + Google Gemini AI + LangSmith tracing.
"""

import os
import ast
import time
import json
import sys
import platform
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv

# LangChain imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

# LangSmith tracing
from langsmith import traceable, Client

load_dotenv()

# ─── LangSmith Configuration ──────────────────────────────────────────────────
os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
os.environ.setdefault("LANGCHAIN_PROJECT", os.getenv("LANGCHAIN_PROJECT", "TechBit-CodeReview"))

langsmith_client = Client()  # Uses LANGCHAIN_API_KEY from env


# ─── 1. Input Validation ──────────────────────────────────────────────────────

def validate_code_input(code: str, context: str = "") -> dict:
    """
    Validates a Python code snippet before processing.
    Returns a dict with 'valid' (bool), 'error' (str or None).
    """
    if not code or not code.strip():
        return {"valid": False, "error": "Empty code snippet provided."}

    if len(code) > 5000:
        return {"valid": False, "error": f"Code snippet too long ({len(code)} chars). Max allowed: 5000 chars."}

    try:
        ast.parse(code)
    except SyntaxError as e:
        return {"valid": False, "error": f"Invalid Python syntax detected: {e}"}

    return {"valid": True, "error": None}


# ─── 2. Prompt Template ───────────────────────────────────────────────────────

CODE_REVIEW_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert Python code reviewer at TechBit, a developer productivity company.
Your job is to analyze Python code snippets and produce a structured, actionable code review.

Always respond in the following MARKDOWN format with these exact sections:

## 📊 Code Quality Summary
**Overall Rating:** X/10
**Brief Assessment:** (1-2 sentence summary)

## 🔒 Security Analysis
- List each security issue with line reference if possible
- Note: hardcoded secrets, use of eval()/exec(), unsanitized inputs, SQL injection risks
- If none found: "No security issues detected."

## ⚡ Performance Analysis
- List inefficiencies: nested loops (O(n²)+), redundant computations, memory waste
- If none found: "No performance issues detected."

## 🎨 Code Style (PEP 8)
- Naming conventions, indentation, line length (>79 chars), missing docstrings
- If none found: "Code follows PEP 8 guidelines."

## 🐛 Logic Errors
- Off-by-one errors, incorrect conditionals, unreachable code, missing edge cases
- If none found: "No logic errors detected."

## ✅ Recommendations
1. (Most critical fix)
2. (Second fix)
3. (Additional improvements...)

## 💡 Improved Code Example
```python
# Provide a corrected/improved version of the most critical issue
```
"""),
    ("human", """Please review the following Python code.

**Context / Purpose:** {context}

**Code Snippet:**
```python
{code}
```
""")
])


# ─── 3. Pipeline Construction ─────────────────────────────────────────────────

def build_pipeline():
    """Builds and returns the LangChain code review pipeline."""
    llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.2,
    )

    pipeline = CODE_REVIEW_PROMPT | llm | StrOutputParser()
    return pipeline


# ─── 4. Observability-Traced Review Function ──────────────────────────────────

@traceable(
    name="code_review_run",
    tags=["code-review", "python", "techbit"],
    metadata={
        "app": "TechBit Code Review Assistant",
        "python_version": platform.python_version(),
        "environment": os.getenv("ENVIRONMENT", "development"),
    }
)
def run_code_review(code: str, context: str = "General Python code") -> dict:
    """
    Main entry point for code review.
    Validates input, runs the AI pipeline, and returns structured results.
    Automatically traced via LangSmith @traceable decorator.
    """
    start_time = time.time()
    result = {
        "timestamp": datetime.utcnow().isoformat(),
        "context": context,
        "code_length": len(code),
        "status": "unknown",
        "review": None,
        "error": None,
        "execution_time_ms": None,
    }

    # Step 1: Validate Input
    validation = validate_code_input(code, context)
    if not validation["valid"]:
        result["status"] = "validation_error"
        result["error"] = validation["error"]
        result["execution_time_ms"] = round((time.time() - start_time) * 1000, 2)
        print(f"\n❌ Validation Error: {validation['error']}\n")
        return result

    # Step 2: Build and invoke pipeline
    try:
        pipeline = build_pipeline()
        review_text = pipeline.invoke({
            "code": code,
            "context": context,
        })

        result["status"] = "success"
        result["review"] = review_text
        result["review_length"] = len(review_text)

    except Exception as e:
        result["status"] = "ai_error"
        result["error"] = f"AI model error: {str(e)}"
        print(f"\n❌ AI Error: {e}\n")

    result["execution_time_ms"] = round((time.time() - start_time) * 1000, 2)
    return result


# ─── 5. Test Cases ────────────────────────────────────────────────────────────

TEST_CASES = [
    {
        "name": "TC-1: Security Vulnerability (eval + hardcoded secret)",
        "context": "User authentication module",
        "observability_focus": "Security issue detection, error tracking",
        "code": """
import hashlib

SECRET_KEY = "mysupersecretkey123"  # hardcoded secret

def authenticate_user(username, user_input):
    # Using eval - dangerous!
    result = eval(user_input)
    password_hash = hashlib.md5(SECRET_KEY.encode()).hexdigest()
    if result == password_hash:
        return True
    return False
""",
    },
    {
        "name": "TC-2: Performance Issue (nested loops O(n²))",
        "context": "Data processing function for finding duplicates",
        "observability_focus": "Performance bottleneck detection, response quality",
        "code": """
def find_duplicates(items):
    duplicates = []
    for i in range(len(items)):
        for j in range(len(items)):
            if i != j and items[i] == items[j]:
                if items[i] not in duplicates:
                    duplicates.append(items[i])
    return duplicates

result = find_duplicates([1, 2, 3, 2, 4, 1, 5])
print(result)
""",
    },
    {
        "name": "TC-3: Well-Written Code",
        "context": "File reading utility with proper error handling",
        "observability_focus": "Positive review quality, response length metrics",
        "code": """
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def read_file_safely(filepath: str) -> Optional[str]:
    \"\"\"
    Reads a text file and returns its contents.

    Args:
        filepath: Path to the file to read.

    Returns:
        File contents as a string, or None if reading fails.
    \"\"\"
    path = Path(filepath)
    if not path.exists():
        logger.warning("File not found: %s", filepath)
        return None

    try:
        with path.open("r", encoding="utf-8") as f:
            content = f.read()
        logger.info("Successfully read %d bytes from %s", len(content), filepath)
        return content
    except OSError as exc:
        logger.error("Failed to read file %s: %s", filepath, exc)
        return None
""",
    },
    {
        "name": "TC-4: Invalid Input (empty snippet)",
        "context": "",
        "observability_focus": "Input validation error tracking",
        "code": "",
    },
    {
        "name": "TC-5: Malformed Code (syntax error)",
        "context": "Loop with syntax error",
        "observability_focus": "Syntax validation, error rate monitoring",
        "code": """
def broken_function(x
    for i in range(x)
        print(i
""",
    },
    {
        "name": "TC-6: Logic Error (off-by-one + wrong condition)",
        "context": "Function to check if a number is prime",
        "observability_focus": "Logic error detection accuracy",
        "code": """
def is_prime(n):
    if n < 1:  # Should be n < 2
        return False
    for i in range(2, n):  # Should be range(2, int(n**0.5) + 1)
        if n % i == 0:
            return False
    return True

# Test
for num in range(1, 20):
    if is_prime(num):
        print(f"{num} is prime")
""",
    },
    {
        "name": "TC-7: Missing Exception Handling",
        "context": "API data fetching utility",
        "observability_focus": "Best practices detection, robustness suggestions",
        "code": """
import requests

def fetch_user_data(user_id):
    url = f"https://api.example.com/users/{user_id}"
    response = requests.get(url)
    data = response.json()
    return data["name"], data["email"]

name, email = fetch_user_data(42)
print(name, email)
""",
    },
]


# ─── 6. CLI / Main Runner ─────────────────────────────────────────────────────

def print_separator(char="─", width=70):
    print(char * width)


def run_all_tests() -> list:
    """Runs all test cases and collects results."""
    print("\n" + "═" * 70)
    print("  🤖 TechBit Code Review Assistant — Test Suite")
    print("  Powered by LangChain + Google Gemini + LangSmith")
    print("═" * 70)

    all_results = []
    successful = 0
    failed = 0
    total_review_length = 0
    total_time = 0

    for idx, tc in enumerate(TEST_CASES, 1):
        print(f"\n[{idx}/{len(TEST_CASES)}] {tc['name']}")
        print(f"  📋 Observability Focus: {tc['observability_focus']}")
        print_separator()

        result = run_code_review(tc["code"], tc["context"])
        result["test_case"] = tc["name"]
        result["observability_focus"] = tc["observability_focus"]
        all_results.append(result)

        total_time += result.get("execution_time_ms", 0) or 0

        if result["status"] == "success":
            successful += 1
            review_len = result.get("review_length", 0)
            total_review_length += review_len
            print(f"  ✅ Status: SUCCESS  |  Time: {result['execution_time_ms']}ms  |  Review: {review_len} chars")
            print("\n" + result["review"])
        else:
            failed += 1
            print(f"  ❌ Status: {result['status'].upper()}  |  Error: {result['error']}")

        print_separator()

    # Summary
    avg_length = total_review_length // max(successful, 1)
    print("\n" + "═" * 70)
    print("  📊 TEST SUITE SUMMARY")
    print("═" * 70)
    print(f"  Total Test Cases : {len(TEST_CASES)}")
    print(f"  Successful       : {successful}")
    print(f"  Failed / Errors  : {failed}")
    print(f"  Avg Review Length: {avg_length} chars")
    print(f"  Total Time       : {total_time:.0f}ms")
    print(f"  LangSmith Project: {os.getenv('LANGCHAIN_PROJECT', 'TechBit-CodeReview')}")
    print("  🔍 View traces at: https://smith.langchain.com")
    print("═" * 70 + "\n")

    return all_results


def review_single(code: str, context: str = "General Python code"):
    """Run a single interactive review."""
    print("\n🔍 Reviewing your code...\n")
    result = run_code_review(code, context)
    if result["status"] == "success":
        print(result["review"])
        print(f"\n⏱  Completed in {result['execution_time_ms']}ms")
    else:
        print(f"❌ {result['error']}")
    return result


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "test"

    if mode == "test":
        run_all_tests()

    elif mode == "review":
        # Usage: python code_review_assistant.py review "def foo(): pass" "optional context"
        code = sys.argv[2] if len(sys.argv) > 2 else ""
        context = sys.argv[3] if len(sys.argv) > 3 else "General Python code"
        review_single(code, context)

    else:
        print("Usage:")
        print("  python code_review_assistant.py test             # Run all test cases")
        print('  python code_review_assistant.py review "<code>" "<context>"')
