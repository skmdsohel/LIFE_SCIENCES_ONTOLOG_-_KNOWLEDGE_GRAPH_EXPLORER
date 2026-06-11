# Life Sciences Ontology — Drug Discovery & Translational Research

**Version:** 1.0
**Domain:** Drug Discovery
**Author:** Knowledge Graph Explorer Project

---

## 1. Domain Overview

This ontology models the **Drug Discovery & Translational Research** domain — the end-to-end
scientific process by which biological targets are identified, chemical compounds are designed
and tested against those targets, and candidate drugs are advanced through experiments and
clinical trials toward therapies for human diseases.

The model captures the *people* (researchers), *places* (organizations / labs), *biology*
(genes, proteins, diseases), *chemistry* (compounds), and *evidence* (experiments, clinical
trials) involved in producing actionable scientific knowledge.

---

## 2. Entity Definitions

The ontology defines **7 entity types** (requirement: ≥ 5).

| # | Entity Type | Definition | Key Attributes |
|---|-------------|------------|----------------|
| 1 | **Compound** | A chemical or biological molecule synthesized or isolated for therapeutic evaluation. | `id`, `name`, `molecular_formula`, `phase`, `modality` |
| 2 | **Protein** | A functional biomolecule that may act as a drug target or biomarker. | `id`, `name`, `uniprot_id`, `family` |
| 3 | **Gene** | A unit of heredity encoding one or more proteins; may harbor disease-associated variants. | `id`, `symbol`, `chromosome`, `function` |
| 4 | **Disease** | A pathological condition the research aims to understand or treat. | `id`, `name`, `category`, `icd10` |
| 5 | **Researcher** | A scientist who designs, runs, or supervises experiments and studies. | `id`, `name`, `affiliation`, `specialty`, `country` |
| 6 | **Experiment** | A controlled laboratory study (in vitro, in vivo, or computational) producing evidence. | `id`, `title`, `assay_type`, `year`, `location` |
| 7 | **ClinicalTrial** | A regulated human study evaluating a compound for a disease. | `id`, `nct_id`, `phase`, `status`, `country` |

---

## 3. Relationship Definitions

The ontology defines **10 relationship types** (requirement: ≥ 8). Each relationship has a
defined **source → target** signature and a **business meaning**.

| # | Relationship | Source → Target | Business Meaning |
|---|--------------|-----------------|------------------|
| 1 | **TARGETS** | Compound → Protein | The compound is designed to bind / modulate this protein. |
| 2 | **TREATS** | Compound → Disease | The compound has demonstrated therapeutic effect on the disease. |
| 3 | **CAUSES** | Gene → Disease | Mutations in this gene are causally implicated in the disease. |
| 4 | **EXPRESSES** | Gene → Protein | The gene encodes (is translated into) this protein. |
| 5 | **ASSOCIATED_WITH** | Protein → Disease | The protein is a biomarker for, or pathologically linked to, the disease. |
| 6 | **STUDIES** | Researcher → Disease | The researcher's primary research focus includes this disease. |
| 7 | **CONDUCTS** | Researcher → Experiment | The researcher designed / led this experiment. |
| 8 | **TESTS** | Experiment → Compound | The experiment evaluates this compound. |
| 9 | **VALIDATES** | Experiment → Protein | The experiment confirms a protein's role as a target or biomarker. |
| 10 | **EVALUATES_IN** | ClinicalTrial → Compound | The clinical trial is testing this compound in humans. |
| 11 | **INVESTIGATES** | ClinicalTrial → Disease | The clinical trial is being run for patients with this disease. |
| 12 | **COLLABORATES_WITH** | Researcher → Researcher | Two researchers co-author or co-run studies. |

> Note: While the requirement is a minimum of 8 relationship types, we model 12 to support
> richer query and insight generation.

---

## 4. Ontology Structure

```
                    ┌────────────┐  CAUSES   ┌────────────┐
                    │    Gene    │──────────▶│  Disease   │
                    └─────┬──────┘           └─────▲──────┘
                          │ EXPRESSES              │
                          ▼                        │ ASSOCIATED_WITH
                    ┌────────────┐                 │
                    │  Protein   │─────────────────┘
                    └─────▲──────┘
                          │ TARGETS / VALIDATES
                          │
   ┌──────────────┐ TESTS │           TREATS    ┌────────────┐
   │  Experiment  │───────┼────────────────────▶│  Compound  │
   └─────▲────────┘       │                     └─────▲──────┘
         │ CONDUCTS       │                           │ EVALUATES_IN
         │                                            │
   ┌─────┴────────┐ STUDIES                    ┌──────┴──────────┐
   │  Researcher  │────────────────────────────│  ClinicalTrial  │
   └──────┬───────┘   COLLABORATES_WITH        └──────┬──────────┘
          │                                           │ INVESTIGATES
          └───────────────────────────────────────────┘
```

This is a **multi-hop, multi-typed property graph**. Diseases sit at the center because
nearly every other entity ultimately resolves to "what disease are we trying to treat?".

---

## 5. Business Meaning of Relationships

| Relationship | Business Question Answered |
|--------------|----------------------------|
| TARGETS | *What proteins is our pipeline addressing?* |
| TREATS | *Which of our compounds have shown disease-modifying activity?* |
| CAUSES | *What is the genetic basis of this disease?* |
| EXPRESSES | *Which proteins can we drug to modulate this gene's pathway?* |
| ASSOCIATED_WITH | *Which proteins are validated biomarkers for this indication?* |
| STUDIES | *Who are our internal experts on a given disease area?* |
| CONDUCTS | *Who designed the experiment whose data we're reviewing?* |
| TESTS | *What evidence do we have for this compound?* |
| VALIDATES | *Is this target de-risked by experimental evidence?* |
| EVALUATES_IN | *Where is this compound in clinical development?* |
| INVESTIGATES | *What disease portfolio are our trials covering?* |
| COLLABORATES_WITH | *Where are our most productive scientific partnerships?* |

---

## 6. Custom Discovery Rule — Key Opinion Leader (KOL) Score

A **Key Opinion Leader** is a researcher whose combined breadth (diseases studied), depth
(experiments conducted), and influence (collaborations) make them a strategic asset for
partnerships, advisory boards, and trial site selection.

**Formula:**

```
KOL_Score(researcher) =
       (# diseases STUDIED)        × 2
     + (# experiments CONDUCTED)   × 3
     + (# collaborators)           × 4
     + (# distinct compounds TESTED via their experiments) × 2
```

**Classification:**

| Score Range | Classification |
|-------------|----------------|
| ≥ 25 | Key Opinion Leader |
| 15 – 24 | High-Influence Researcher |
| 5 – 14 | Established Researcher |
| < 5 | Emerging Researcher |

The rule is implemented in `knowledge_graph_explorer.py` and surfaced in the **Insights** tab.
