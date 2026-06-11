"""
Knowledge Graph Explorer — Life Sciences Ontology (Drug Discovery)
==================================================================

A Streamlit application that lets users:
  - Explore entities & their relationships
  - Search the knowledge base
  - Execute pre-defined knowledge queries
  - Generate graph insights
  - Visualize the multi-typed knowledge graph

Run:
    pip install -r requirements.txt
    streamlit run knowledge_graph_explorer.py
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx
import pandas as pd
import streamlit as st
from pyvis.network import Network
import streamlit.components.v1 as components


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DATA_DIR = Path(__file__).parent / "data"
ENTITIES_FILE = DATA_DIR / "entities.json"
RELATIONSHIPS_FILE = DATA_DIR / "relationships.json"

ENTITY_GROUPS = {
    "diseases": "Disease",
    "genes": "Gene",
    "proteins": "Protein",
    "compounds": "Compound",
    "researchers": "Researcher",
    "experiments": "Experiment",
    "clinical_trials": "ClinicalTrial",
}

TYPE_COLORS = {
    "Disease": "#E74C3C",
    "Gene": "#9B59B6",
    "Protein": "#3498DB",
    "Compound": "#1ABC9C",
    "Researcher": "#F39C12",
    "Experiment": "#34495E",
    "ClinicalTrial": "#E67E22",
}


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

@st.cache_data
def load_knowledge_graph():
    """Load entities & relationships, return (nodes_by_id, relationships, networkx graph)."""
    with open(ENTITIES_FILE, "r", encoding="utf-8") as f:
        entities = json.load(f)
    with open(RELATIONSHIPS_FILE, "r", encoding="utf-8") as f:
        rels = json.load(f)["relationships"]

    nodes = {}
    for group_key, type_label in ENTITY_GROUPS.items():
        for ent in entities.get(group_key, []):
            node = dict(ent)
            node["type"] = type_label
            # Provide a unified display label
            node["label"] = ent.get("name") or ent.get("symbol") or ent.get("title") or ent.get("nct_id") or ent["id"]
            nodes[ent["id"]] = node

    g = nx.MultiDiGraph()
    for node_id, attrs in nodes.items():
        g.add_node(node_id, **attrs)
    for r in rels:
        if r["source"] in nodes and r["target"] in nodes:
            g.add_edge(r["source"], r["target"], type=r["type"])

    return nodes, rels, g


NODES, RELATIONSHIPS, G = load_knowledge_graph()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def nodes_of_type(type_label: str) -> list[dict]:
    return [n for n in NODES.values() if n["type"] == type_label]


def neighbors(node_id: str):
    """Return list of (direction, neighbor_id, rel_type)."""
    out = []
    for _, tgt, data in G.out_edges(node_id, data=True):
        out.append(("out", tgt, data["type"]))
    for src, _, data in G.in_edges(node_id, data=True):
        out.append(("in", src, data["type"]))
    return out


def render_pyvis(subgraph: nx.MultiDiGraph, height_px: int = 600) -> None:
    net = Network(height=f"{height_px}px", width="100%", directed=True, bgcolor="#ffffff", font_color="#222")
    net.barnes_hut(gravity=-8000, central_gravity=0.3, spring_length=140)

    for n, attrs in subgraph.nodes(data=True):
        ntype = attrs.get("type", "Node")
        color = TYPE_COLORS.get(ntype, "#7f8c8d")
        tooltip_bits = [f"<b>{attrs.get('label', n)}</b>", f"Type: {ntype}", f"ID: {n}"]
        for k, v in attrs.items():
            if k in ("label", "type"):
                continue
            tooltip_bits.append(f"{k}: {v}")
        net.add_node(
            n,
            label=attrs.get("label", n),
            color=color,
            title="<br>".join(tooltip_bits),
            shape="dot",
            size=22,
        )

    for src, tgt, data in subgraph.edges(data=True):
        net.add_edge(src, tgt, label=data.get("type", ""), arrows="to", color="#95a5a6")

    html = net.generate_html(notebook=False)
    components.html(html, height=height_px + 30, scrolling=True)


def entity_detail_block(node_id: str) -> None:
    n = NODES[node_id]
    st.markdown(f"### {n['label']}  \n`{n['type']}` · `{node_id}`")
    detail_cols = st.columns(2)
    items = [(k, v) for k, v in n.items() if k not in ("label", "type", "id")]
    for i, (k, v) in enumerate(items):
        detail_cols[i % 2].markdown(f"**{k}:** {v}")

    nbrs = neighbors(node_id)
    if not nbrs:
        st.info("No relationships in the graph.")
        return

    rows = []
    for direction, other, rtype in nbrs:
        other_node = NODES[other]
        if direction == "out":
            rows.append({"Relationship": rtype, "Direction": "→", "Connected Entity": other_node["label"], "Connected Type": other_node["type"], "Connected ID": other})
        else:
            rows.append({"Relationship": rtype, "Direction": "←", "Connected Entity": other_node["label"], "Connected Type": other_node["type"], "Connected ID": other})
    st.markdown(f"**Relationships ({len(rows)}):**")
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


# ---------------------------------------------------------------------------
# Knowledge queries
# ---------------------------------------------------------------------------

def q_compounds_for_disease(disease_id: str) -> pd.DataFrame:
    """Compounds that TREAT a given disease, plus their protein targets."""
    rows = []
    for cmp_node in nodes_of_type("Compound"):
        if G.has_edge(cmp_node["id"], disease_id):
            if any(d["type"] == "TREATS" for d in G.get_edge_data(cmp_node["id"], disease_id).values()):
                targets = [
                    NODES[t]["label"]
                    for _, t, d in G.out_edges(cmp_node["id"], data=True)
                    if d["type"] == "TARGETS"
                ]
                rows.append({
                    "Compound": cmp_node["label"],
                    "Phase": cmp_node.get("phase", ""),
                    "Modality": cmp_node.get("modality", ""),
                    "Targets": ", ".join(targets) or "—",
                })
    return pd.DataFrame(rows)


def q_researchers_studying_compound(compound_id: str) -> pd.DataFrame:
    """Researchers who CONDUCT an experiment that TESTS the compound."""
    rows = []
    seen = set()
    for src, _, d in G.in_edges(compound_id, data=True):
        if d["type"] != "TESTS":
            continue
        exp_id = src
        for r_src, _, d2 in G.in_edges(exp_id, data=True):
            if d2["type"] == "CONDUCTS" and r_src not in seen:
                seen.add(r_src)
                r = NODES[r_src]
                rows.append({
                    "Researcher": r["label"],
                    "Affiliation": r.get("affiliation", ""),
                    "Country": r.get("country", ""),
                    "Via Experiment": NODES[exp_id]["label"],
                })
    return pd.DataFrame(rows)


def q_trials_by_country(country: str) -> pd.DataFrame:
    """Clinical trials located in a country, with their compound + disease."""
    rows = []
    for trial in nodes_of_type("ClinicalTrial"):
        if trial.get("country", "").lower() != country.lower():
            continue
        cmp_names, dis_names = [], []
        for _, t, d in G.out_edges(trial["id"], data=True):
            if d["type"] == "EVALUATES_IN":
                cmp_names.append(NODES[t]["label"])
            elif d["type"] == "INVESTIGATES":
                dis_names.append(NODES[t]["label"])
        rows.append({
            "Trial NCT": trial.get("nct_id", trial["id"]),
            "Phase": trial.get("phase", ""),
            "Status": trial.get("status", ""),
            "Compound(s)": ", ".join(cmp_names) or "—",
            "Disease(s)": ", ".join(dis_names) or "—",
        })
    return pd.DataFrame(rows)


def q_diseases_for_protein(protein_id: str) -> pd.DataFrame:
    """Diseases ASSOCIATED_WITH a protein + compounds that target the protein."""
    rows = []
    compounds_targeting = [
        NODES[src]["label"]
        for src, _, d in G.in_edges(protein_id, data=True)
        if d["type"] == "TARGETS"
    ]
    for _, tgt, d in G.out_edges(protein_id, data=True):
        if d["type"] == "ASSOCIATED_WITH":
            dnode = NODES[tgt]
            rows.append({
                "Disease": dnode["label"],
                "Category": dnode.get("category", ""),
                "Targeting Compounds": ", ".join(compounds_targeting) or "—",
            })
    return pd.DataFrame(rows)


def q_experiments_by_researcher(researcher_id: str) -> pd.DataFrame:
    """All experiments conducted by a researcher, with tested compounds."""
    rows = []
    for _, exp_id, d in G.out_edges(researcher_id, data=True):
        if d["type"] != "CONDUCTS":
            continue
        exp = NODES[exp_id]
        tested = [
            NODES[t]["label"]
            for _, t, d2 in G.out_edges(exp_id, data=True)
            if d2["type"] == "TESTS"
        ]
        validated = [
            NODES[t]["label"]
            for _, t, d2 in G.out_edges(exp_id, data=True)
            if d2["type"] == "VALIDATES"
        ]
        rows.append({
            "Experiment": exp["label"],
            "Assay Type": exp.get("assay_type", ""),
            "Year": exp.get("year", ""),
            "Location": exp.get("location", ""),
            "Tested Compounds": ", ".join(tested) or "—",
            "Validated Proteins": ", ".join(validated) or "—",
        })
    return pd.DataFrame(rows)


def q_gene_to_drug_path(gene_id: str) -> pd.DataFrame:
    """Gene → Protein → Compound → Disease 4-hop path (knowledge discovery)."""
    rows = []
    for _, protein_id, d1 in G.out_edges(gene_id, data=True):
        if d1["type"] != "EXPRESSES":
            continue
        for src, _, d2 in G.in_edges(protein_id, data=True):
            if d2["type"] != "TARGETS":
                continue
            compound_id = src
            for _, disease_id, d3 in G.out_edges(compound_id, data=True):
                if d3["type"] != "TREATS":
                    continue
                rows.append({
                    "Gene": NODES[gene_id]["label"],
                    "→ Expresses": NODES[protein_id]["label"],
                    "← Targeted by": NODES[compound_id]["label"],
                    "→ Treats": NODES[disease_id]["label"],
                })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Insights
# ---------------------------------------------------------------------------

def insight_most_connected() -> pd.DataFrame:
    rows = []
    for nid in G.nodes():
        rows.append({
            "Entity": NODES[nid]["label"],
            "Type": NODES[nid]["type"],
            "Total Connections": G.in_degree(nid) + G.out_degree(nid),
        })
    return pd.DataFrame(rows).sort_values("Total Connections", ascending=False).head(10).reset_index(drop=True)


def insight_most_studied_disease() -> pd.DataFrame:
    counter = Counter()
    for nid in NODES:
        if NODES[nid]["type"] != "Disease":
            continue
        in_count = sum(1 for _ in G.in_edges(nid))
        counter[nid] = in_count
    rows = [{"Disease": NODES[nid]["label"], "Inbound References": c} for nid, c in counter.most_common(10)]
    return pd.DataFrame(rows)


def insight_most_tested_compound() -> pd.DataFrame:
    counter = Counter()
    for src, tgt, d in G.edges(data=True):
        if d["type"] == "TESTS":
            counter[tgt] += 1
    rows = [{"Compound": NODES[nid]["label"], "# Experiments Testing It": c} for nid, c in counter.most_common(10)]
    return pd.DataFrame(rows)


def insight_most_active_researcher() -> pd.DataFrame:
    counter = Counter()
    for src, _, d in G.edges(data=True):
        if d["type"] == "CONDUCTS":
            counter[src] += 1
    rows = [{"Researcher": NODES[nid]["label"], "Affiliation": NODES[nid].get("affiliation", ""), "# Experiments Conducted": c} for nid, c in counter.most_common(10)]
    return pd.DataFrame(rows)


def insight_hottest_target_protein() -> pd.DataFrame:
    counter = Counter()
    for src, tgt, d in G.edges(data=True):
        if d["type"] == "TARGETS":
            counter[tgt] += 1
    rows = [{"Protein": NODES[nid]["label"], "Family": NODES[nid].get("family", ""), "# Compounds Targeting It": c} for nid, c in counter.most_common(10)]
    return pd.DataFrame(rows)


def insight_relationship_distribution() -> pd.DataFrame:
    c = Counter(d["type"] for _, _, d in G.edges(data=True))
    return pd.DataFrame(sorted(c.items(), key=lambda x: -x[1]), columns=["Relationship Type", "Count"])


# ---------------------------------------------------------------------------
# Custom discovery rule: Key Opinion Leader (KOL) score
# ---------------------------------------------------------------------------

def compute_kol_scores() -> pd.DataFrame:
    """
    KOL_Score(researcher) =
          (# diseases STUDIED)        × 2
        + (# experiments CONDUCTED)   × 3
        + (# collaborators)           × 4
        + (# distinct compounds tested via their experiments) × 2

    >=25 -> Key Opinion Leader
    15-24 -> High-Influence Researcher
    5-14  -> Established Researcher
    <5    -> Emerging Researcher
    """
    rows = []
    for r in nodes_of_type("Researcher"):
        rid = r["id"]
        diseases = {t for _, t, d in G.out_edges(rid, data=True) if d["type"] == "STUDIES"}
        experiments = [t for _, t, d in G.out_edges(rid, data=True) if d["type"] == "CONDUCTS"]
        collaborators = set()
        for s, t, d in G.out_edges(rid, data=True):
            if d["type"] == "COLLABORATES_WITH":
                collaborators.add(t)
        for s, t, d in G.in_edges(rid, data=True):
            if d["type"] == "COLLABORATES_WITH":
                collaborators.add(s)
        compounds = set()
        for exp_id in experiments:
            for _, t, d in G.out_edges(exp_id, data=True):
                if d["type"] == "TESTS":
                    compounds.add(t)
        score = len(diseases) * 2 + len(experiments) * 3 + len(collaborators) * 4 + len(compounds) * 2

        if score >= 25:
            cls = "🏆 Key Opinion Leader"
        elif score >= 15:
            cls = "⭐ High-Influence Researcher"
        elif score >= 5:
            cls = "✓ Established Researcher"
        else:
            cls = "• Emerging Researcher"

        rows.append({
            "Researcher": r["label"],
            "Affiliation": r.get("affiliation", ""),
            "Country": r.get("country", ""),
            "Diseases Studied": len(diseases),
            "Experiments": len(experiments),
            "Collaborators": len(collaborators),
            "Compounds Tested": len(compounds),
            "KOL Score": score,
            "Classification": cls,
        })
    return pd.DataFrame(rows).sort_values("KOL Score", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Life Sciences KG Explorer", page_icon="🧬", layout="wide")

st.title("🧬 Life Sciences Knowledge Graph Explorer")
st.caption("Domain: Drug Discovery & Translational Research · Storage: JSON · Engine: NetworkX")

# Sidebar — graph stats
with st.sidebar:
    st.header("📊 Graph Stats")
    st.metric("Entities", len(NODES))
    st.metric("Relationships", G.number_of_edges())
    st.metric("Entity Types", len({n["type"] for n in NODES.values()}))
    st.metric("Relationship Types", len({d["type"] for _, _, d in G.edges(data=True)}))
    st.divider()
    st.markdown("**Entity Type Legend**")
    for t, c in TYPE_COLORS.items():
        st.markdown(
            f"<span style='display:inline-block;width:12px;height:12px;background:{c};"
            f"border-radius:50%;margin-right:6px;'></span>{t}",
            unsafe_allow_html=True,
        )

tab_explore, tab_relationships, tab_search, tab_queries, tab_insights, tab_rule, tab_viz = st.tabs([
    "🧭 Explore Entities",
    "🔗 Explore Relationships",
    "🔍 Search",
    "❓ Knowledge Queries",
    "💡 Insights",
    "🎯 Discovery Rule (KOL)",
    "🌐 Graph Visualization",
])


# --- Tab 1: Explore entities ---------------------------------------------
with tab_explore:
    st.subheader("Browse entities by type")
    type_choice = st.selectbox("Entity type", ["All"] + list(TYPE_COLORS.keys()))
    if type_choice == "All":
        listing = list(NODES.values())
    else:
        listing = nodes_of_type(type_choice)

    df = pd.DataFrame([
        {"ID": n["id"], "Type": n["type"], "Name / Label": n["label"], **{k: v for k, v in n.items() if k not in ("id", "type", "label")}}
        for n in listing
    ])
    st.markdown(f"**{len(listing)} entities**")
    st.dataframe(df, hide_index=True, use_container_width=True)


# --- Tab 2: Explore relationships ----------------------------------------
with tab_relationships:
    st.subheader("Pick an entity and explore its connections")
    options = {f"[{n['type']}] {n['label']}  ({n['id']})": n["id"] for n in NODES.values()}
    pick = st.selectbox("Entity", sorted(options.keys()))
    node_id = options[pick]

    entity_detail_block(node_id)

    st.markdown("#### 1-hop neighborhood")
    sub_ids = {node_id} | {tgt for _, tgt, _ in G.out_edges(node_id, data=True)} | {src for src, _, _ in G.in_edges(node_id, data=True)}
    subgraph = G.subgraph(sub_ids).copy()
    render_pyvis(subgraph, height_px=550)


# --- Tab 3: Search --------------------------------------------------------
with tab_search:
    st.subheader("Search the knowledge base")
    query = st.text_input("Search by name, symbol, title, or ID", placeholder="e.g. EGFR, Olaparib, Lung Cancer, RES001")
    if query:
        q = query.strip().lower()
        hits = []
        for nid, n in NODES.items():
            haystack = " ".join(str(v).lower() for v in n.values())
            if q in haystack:
                hits.append(n)
        st.markdown(f"**{len(hits)} match(es)**")
        if hits:
            for n in hits[:25]:
                with st.expander(f"[{n['type']}] {n['label']}  ({n['id']})"):
                    entity_detail_block(n["id"])


# --- Tab 4: Knowledge queries --------------------------------------------
with tab_queries:
    st.subheader("Pre-defined Knowledge Queries")

    queries = {
        "Q1. Compounds linked to a Disease (TREATS)": "q1",
        "Q2. Researchers studying a given Compound": "q2",
        "Q3. Clinical Trials in a given Country": "q3",
        "Q4. Diseases associated with a given Protein": "q4",
        "Q5. Experiments conducted by a given Researcher": "q5",
        "Q6. Gene → Protein → Drug → Disease discovery path": "q6",
    }
    choice = st.selectbox("Choose a query", list(queries.keys()))

    if queries[choice] == "q1":
        opts = {n["label"]: n["id"] for n in nodes_of_type("Disease")}
        pick = st.selectbox("Disease", sorted(opts))
        st.dataframe(q_compounds_for_disease(opts[pick]), hide_index=True, use_container_width=True)

    elif queries[choice] == "q2":
        opts = {n["label"]: n["id"] for n in nodes_of_type("Compound")}
        pick = st.selectbox("Compound", sorted(opts))
        st.dataframe(q_researchers_studying_compound(opts[pick]), hide_index=True, use_container_width=True)

    elif queries[choice] == "q3":
        countries = sorted({n.get("country") for n in nodes_of_type("ClinicalTrial") if n.get("country")})
        pick = st.selectbox("Country", countries)
        st.dataframe(q_trials_by_country(pick), hide_index=True, use_container_width=True)

    elif queries[choice] == "q4":
        opts = {n["label"]: n["id"] for n in nodes_of_type("Protein")}
        pick = st.selectbox("Protein", sorted(opts))
        st.dataframe(q_diseases_for_protein(opts[pick]), hide_index=True, use_container_width=True)

    elif queries[choice] == "q5":
        opts = {n["label"]: n["id"] for n in nodes_of_type("Researcher")}
        pick = st.selectbox("Researcher", sorted(opts))
        st.dataframe(q_experiments_by_researcher(opts[pick]), hide_index=True, use_container_width=True)

    elif queries[choice] == "q6":
        opts = {n["label"]: n["id"] for n in nodes_of_type("Gene")}
        pick = st.selectbox("Gene", sorted(opts))
        df_path = q_gene_to_drug_path(opts[pick])
        if df_path.empty:
            st.info("No complete gene→protein→drug→disease path found for this gene.")
        else:
            st.dataframe(df_path, hide_index=True, use_container_width=True)


# --- Tab 5: Insights ------------------------------------------------------
with tab_insights:
    st.subheader("Graph Insights")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("##### 🔝 Most Connected Entities")
        st.dataframe(insight_most_connected(), hide_index=True, use_container_width=True)
        st.markdown("##### 🔬 Most Tested Compounds")
        st.dataframe(insight_most_tested_compound(), hide_index=True, use_container_width=True)
        st.markdown("##### 🎯 Hottest Target Proteins")
        st.dataframe(insight_hottest_target_protein(), hide_index=True, use_container_width=True)

    with col2:
        st.markdown("##### 🦠 Most Referenced Diseases")
        st.dataframe(insight_most_studied_disease(), hide_index=True, use_container_width=True)
        st.markdown("##### 👨‍🔬 Most Active Researchers")
        st.dataframe(insight_most_active_researcher(), hide_index=True, use_container_width=True)
        st.markdown("##### 📈 Relationship Distribution")
        rel_df = insight_relationship_distribution()
        st.dataframe(rel_df, hide_index=True, use_container_width=True)
        st.bar_chart(rel_df.set_index("Relationship Type"))


# --- Tab 6: Custom rule — KOL --------------------------------------------
with tab_rule:
    st.subheader("🎯 Custom Discovery Rule — Key Opinion Leader (KOL) Score")

    st.markdown(
        """
**Why this rule was created**
Identifying *Key Opinion Leaders* is critical for life-sciences companies when forming
advisory boards, selecting clinical-trial principal investigators, and building strategic
partnerships. A KOL is not just someone with many publications — they typically combine
**breadth** (multiple disease areas), **depth** (many experiments), and **influence**
(strong collaboration network and exposure to many drug candidates).

**How the rule works**
For every `Researcher` node, we walk the graph and combine four signals into a single score.

**Score formula**

```
KOL_Score =   (diseases STUDIED)            × 2
            + (experiments CONDUCTED)       × 3
            + (collaborators)               × 4
            + (distinct compounds tested
               via their experiments)       × 2
```

**Classification**

| Score | Classification |
|---|---|
| ≥ 25 | 🏆 Key Opinion Leader |
| 15 – 24 | ⭐ High-Influence Researcher |
| 5 – 14 | ✓ Established Researcher |
| < 5 | • Emerging Researcher |
"""
    )

    kol_df = compute_kol_scores()
    st.dataframe(kol_df, hide_index=True, use_container_width=True)
    st.bar_chart(kol_df.set_index("Researcher")["KOL Score"])


# --- Tab 7: Visualization ------------------------------------------------
with tab_viz:
    st.subheader("Interactive Knowledge Graph")

    filter_types = st.multiselect(
        "Show entity types",
        list(TYPE_COLORS.keys()),
        default=list(TYPE_COLORS.keys()),
    )
    filter_rels = st.multiselect(
        "Show relationship types",
        sorted({d["type"] for _, _, d in G.edges(data=True)}),
        default=sorted({d["type"] for _, _, d in G.edges(data=True)}),
    )

    sub = nx.MultiDiGraph()
    for nid, attrs in G.nodes(data=True):
        if attrs.get("type") in filter_types:
            sub.add_node(nid, **attrs)
    for s, t, d in G.edges(data=True):
        if s in sub and t in sub and d["type"] in filter_rels:
            sub.add_edge(s, t, **d)

    st.caption(f"Rendering {sub.number_of_nodes()} nodes / {sub.number_of_edges()} edges")
    render_pyvis(sub, height_px=720)
