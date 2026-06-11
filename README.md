# 🧬 Life Sciences Ontology & Knowledge Graph Explorer

An end-to-end ontology + Streamlit application for exploring a **Drug Discovery &
Translational Research** knowledge graph. Browse entities, walk relationships, run
pre-built queries, generate insights, score Key Opinion Leaders, and visualize the
multi-typed graph interactively.

---

## 🗂️ Project Structure

```
LIFE_SCIENCES_ONTOLOG_-_KNOWLEDGE_GRAPH_EXPLORER/
├── ontology_definition.md          # Entity / relationship definitions + business meaning
├── knowledge_graph_explorer.py     # Streamlit application (main entry point)
├── requirements.txt                # Python dependencies
├── data/
│   ├── entities.json               # 66 entities across 7 types
│   └── relationships.json          # 125 typed relationships
└── README.md
```

---

## 📐 Ontology at a Glance

**Domain:** Drug Discovery & Translational Research

**Entity Types (7):** Disease, Gene, Protein, Compound, Researcher, Experiment, ClinicalTrial

**Relationship Types (12):** TARGETS, TREATS, CAUSES, EXPRESSES, ASSOCIATED_WITH,
STUDIES, CONDUCTS, TESTS, VALIDATES, EVALUATES_IN, INVESTIGATES, COLLABORATES_WITH

Full definitions and business meanings → [ontology_definition.md](ontology_definition.md)

---

## 📊 Dataset

| Metric | Count |
|---|---|
| Total entities | **66** (req: ≥ 50) |
| Total relationships | **125** (req: ≥ 75) |
| Entity types | 7 (req: ≥ 5) |
| Relationship types | 12 (req: ≥ 8) |

Breakdown: 10 Diseases · 8 Genes · 10 Proteins · 12 Compounds · 10 Researchers · 10 Experiments · 6 Clinical Trials

Storage: **JSON** (`data/entities.json`, `data/relationships.json`).

---

## 🚀 How to Run the Project — Step by Step

These steps work on **Windows, macOS, and Linux**. No prior knowledge of the project is required.

### Prerequisites

| Tool | Version | Check with |
|---|---|---|
| Python | 3.9 or newer | `python --version` |
| pip | latest | `pip --version` |
| Web browser | any modern browser | — |

> If `python` doesn't work, try `python3`. Download Python from <https://www.python.org/downloads/>.

---

### Step 1 — Get the project

Either **clone** the repository or **download & unzip** it, then open a terminal **inside the project folder** (the folder containing `knowledge_graph_explorer.py`).

```bash
git clone <repository-url>
cd LIFE_SCIENCES_ONTOLOG_-_KNOWLEDGE_GRAPH_EXPLORER
```

---

### Step 2 — Create a virtual environment (recommended)

This isolates the project's dependencies from your system Python.

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv .venv
.\.venv\Scripts\activate.bat
```

You should now see `(.venv)` at the start of your prompt.

> **PowerShell blocks the activation script?** Run this once, then retry:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

---

### Step 3 — Install the dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs Streamlit, NetworkX, Pandas, and PyVis.

---

### Step 4 — Launch the app

```bash
streamlit run knowledge_graph_explorer.py
```

You'll see output similar to:

```
You can now view your Streamlit app in your browser.
Local URL:  http://localhost:8501
```

Your default browser should open automatically. If not, visit **<http://localhost:8501>** manually.

---

### Step 5 — Explore the seven tabs

| # | Tab | What you can do |
|---|---|---|
| 1 | **Explore Entities** | List all entities, or filter by type (Disease, Compound, Researcher, …). |
| 2 | **Explore Relationships** | Pick any entity → see its details, relationship table, and 1-hop graph view. |
| 3 | **Search** | Search by name, symbol, title, or ID (e.g. `EGFR`, `Olaparib`, `Lung Cancer`). |
| 4 | **Knowledge Queries** | Run 6 pre-built queries, including a multi-hop Gene → Protein → Drug → Disease path. |
| 5 | **Insights** | View 6 auto-generated insights and the relationship-type bar chart. |
| 6 | **Discovery Rule (KOL)** | See the Key Opinion Leader score and classification for every researcher. |
| 7 | **Graph Visualization** | Filter by entity/relationship type and explore the full interactive graph. |

---

### Step 6 — Stop the app

Press **`Ctrl + C`** in the terminal.

To exit the virtual environment afterward:
```bash
deactivate
```

---

### 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `python: command not found` | Use `python3` instead, or install Python from <https://www.python.org/downloads/>. |
| `streamlit: command not found` | Activate your virtual environment, or run `python -m streamlit run knowledge_graph_explorer.py`. |
| `ModuleNotFoundError: No module named 'streamlit'` | Re-run `pip install -r requirements.txt` inside the activated venv. |
| Port `8501` already in use | Use a different port: `streamlit run knowledge_graph_explorer.py --server.port 8502`. |
| Browser doesn't open | Open <http://localhost:8501> manually. |
| Graph visualization appears blank | Refresh the browser tab — PyVis renders inside an iframe and occasionally needs a moment. |
| PowerShell can't run `Activate.ps1` | Run once: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`. |

---

## ✅ Feature Map (Assignment Requirements)

| Requirement | Where it lives |
|---|---|
| Entity exploration (all + by type) | Tab **Explore Entities** |
| Relationship exploration (pick entity → see connected entities + rel types) | Tab **Explore Relationships** |
| Entity search (by name, view details + relationships) | Tab **Search** |
| ≥ 5 Knowledge queries | Tab **Knowledge Queries** (6 shipped) |
| ≥ 5 Graph insights | Tab **Insights** (6 shipped) |
| ≥ 1 Custom discovery rule | Tab **Discovery Rule (KOL)** |
| ≥ 1 Visualization | Tab **Graph Visualization** (interactive PyVis + 1-hop subgraphs in Tab 2) |

### Knowledge Queries Included

1. Compounds linked to a Disease (TREATS)
2. Researchers studying a given Compound
3. Clinical Trials in a given Country
4. Diseases associated with a given Protein
5. Experiments conducted by a given Researcher
6. **Gene → Protein → Drug → Disease** multi-hop discovery path

### Insights Included

1. Most Connected Entities (top 10)
2. Most Referenced Diseases
3. Most Tested Compounds
4. Most Active Researchers
5. Hottest Target Proteins
6. Relationship Distribution (with bar chart)

### Custom Discovery Rule — Key Opinion Leader (KOL) Score

```
KOL_Score = (diseases STUDIED      × 2)
          + (experiments CONDUCTED × 3)
          + (collaborators         × 4)
          + (compounds tested      × 2)
```

| Score | Classification |
|---|---|
| ≥ 25 | 🏆 Key Opinion Leader |
| 15 – 24 | ⭐ High-Influence Researcher |
| 5 – 14 | ✓ Established Researcher |
| < 5 | • Emerging Researcher |

See [ontology_definition.md](ontology_definition.md) for the rationale.

---

## 🛠️ Tech Stack

- **Streamlit** — UI
- **NetworkX** — in-memory graph engine, traversals, degree analytics
- **PyVis** — interactive HTML graph visualization
- **Pandas** — tabular result rendering
- **JSON** — data storage
