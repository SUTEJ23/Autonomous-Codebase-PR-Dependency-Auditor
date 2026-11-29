# 🛡️ Autonomous Codebase & PR Dependency Auditor

A hybrid **Static Analysis + Graph Theory (DSA) + Agentic GenAI** developer tool that maps multi-file codebase dependencies, computes the exact **Blast Radius** of a modified file, detects circular imports, and runs a multi-step **LangGraph + Gemini** audit to catch breaking changes and security risks before deployment.

---

## 🎯 Problem Statement
In large multi-file repositories, modifying a single function signature, return type, or data contract can silently break downstream consumer files. Feeding an entire repository into an LLM causes context-window bloat, high token latency, and hallucinations. 

This system solves that by combining **deterministic static analysis & graph algorithms** with **targeted GenAI reasoning**:
1. **Zero-Token Structural Parsing:** Extracts imports, functions, and classes locally using Python's `ast` module and C++ regex strategies.
2. **Graph-Based Context Pruning:** Uses **BFS (Breadth-First Search)** to isolate *only* the files directly or transitively dependent on the modified file—cutting irrelevant context by **>80%**.
3. **Structured AI Auditing:** Passes only the topologically sorted impacted files into a **LangGraph** workflow powered by **Gemini 2.5 Flash** and **Pydantic** to generate actionable bug reports and code patches.

---

## 🏗️ System Architecture & Core Engineering Pillars

### 1. Object-Oriented Design (OOPs)
* **Strategy Pattern (`BaseLanguageParser`):** Defines a uniform parsing interface implemented by concrete language parsers (`PythonASTParser`, `CppRegexParser`), adhering to the **Open/Closed Principle**.
* **Factory Pattern (`ParserFactory`):** Dynamically instantiates the appropriate language parser based on file extensions (`.py`, `.cpp`, `.cc`, `.h`).
* **Domain Modeling (`CodeNode`):** Encapsulates file metadata, AST symbols, and dependency edges cleanly.

### 2. Data Structures & Algorithms (DSA)
* **Directed Dependency Graph (`DependencyGraph`):** Models codebase relationships as an adjacency list where a directed edge `A -> B` signifies that file `B` imports/depends on file `A`.
* **Blast Radius Calculation (BFS):** Traverses outgoing edges from the modified file to identify all direct and transitive consumer files in O(V + E) time.
* **Circular Dependency Detection (DFS + 3-Color Marking):** Runs a depth-first search with recursion-stack coloring (`WHITE`, `GRAY`, `BLACK`) to flag cyclic import loops.
* **Dependency Ordering (Kahn's Topological Sort):** Orders impacted files from base providers to top-level consumers so the LLM reads execution context in logical order.

### 3. Agentic GenAI Pipeline (LangGraph + Gemini + Pydantic)
* **Node 1 — `analyze_change_node`:** Inspects the modified file and developer change notes to extract signature changes, return-type shifts, and edge-case risks.
* **Node 2 — `audit_impact_node`:** Cross-references the Step 1 analysis against the topologically sorted dependent files and enforces a strict **Pydantic `AuditReport` schema** (`risk_score`, `breaking_changes`, `security_warnings`, and `suggested_fix`).

---

## 📁 Project Structure

```text
Autonomous-Codebase-PR-Dependency-Auditor/
├── src/
│   ├── __init__.py
│   ├── models.py          # CodeNode dataclass & Pydantic schemas (AuditReport, BreakingChangeItem)
│   ├── parsers.py         # Strategy & Factory Pattern parsers (Python AST + C++ Regex)
│   ├── graph_engine.py    # Directed Graph, BFS Blast Radius, DFS Cycle Detection, Topological Sort
│   ├── repo_scanner.py    # Directory traversal & dependency graph builder
│   └── ai_auditor.py      # LangGraph state machine & Gemini structured-output auditor
├── app.py                 # Streamlit interactive UI & NetworkX dependency graph visualizer
├── requirements.txt       # Python dependencies
├── .gitignore             # Excludes .env, virtual environments, and __pycache__
└── README.md              # Project documentation
```

---

## 🚀 Installation & Local Setup

### 1. Clone the Repository
```bash
git clone https://github.com
cd Autonomous-Codebase-PR-Dependency-Auditor
```

### 2. Create & Activate a Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the root directory and add your Google Gemini API key:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

### 5. Run the Streamlit Dashboard
```bash
streamlit run app.py
```

---

## 🖥️ Usage Walkthrough
1. **Scan Repository:** Enter any local repository path (default `.` scans the current project) in the sidebar and click **Scan & Build Dependency Graph**.
2. **Inspect Graph Metrics:** View total parsed files, dependency edges, and any circular imports detected via DFS.
3. **Simulate a File Change:** Select a target file from the dropdown to highlight its **BFS Blast Radius** on the live NetworkX graph:
   * 🔴 **Red:** Modified file
   * 🟠 **Orange:** Impacted consumer files (sent to LLM)
   * 🟢 **Green:** Unaffected files (filtered out)
4. **Run AI PR Audit:** Describe your code modification and click **🚀 Run AI PR Audit** to receive a risk score (1–10), breaking-change breakdown, security alerts, and suggested fixes.

---

## 🛠️ Tech Stack
* **Language:** Python 3.10+
* **GenAI & Orchestration:** LangChain, LangGraph, Google Gemini (`gemini-2.5-flash`), Pydantic
* **Static Analysis & Graph Engine:** Python `ast`, `collections.deque`, NetworkX
* **Frontend & Visualization:** Streamlit, Matplotlib

---

## 👤 Author
**Sutej Raj**  
* GitHub: [@SUTEJ23](https://github.com)
