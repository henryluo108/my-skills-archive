# Confidence Rules Reference

This document defines how confidence scores are calculated for paper classification recommendations.

## Confidence Score Components

The overall confidence (0.0 - 1.0) is computed as a weighted combination:

```
Overall Confidence = 0.40 × Filename Match + 0.60 × Content Analysis
```

### 1. Filename Match (文件名匹配) - Weight: 40%

Analyzes patterns in the PDF filename:

**Score Calculation:**
- **Year prefix** (e.g., `2023-`): +0.1 (confirms academic paper format)
- **Model/Method name** matching category keywords: +0.2 per strong match
- **Topic keywords** in filename (e.g., "Retrieval", "Generation"): +0.15 per keyword
- **Conference name** (e.g., "NeurIPS", "ICML"): +0.1 if conference aligns with category

**Examples:**
```
2020-ColBERT-Retrieval.pdf
→ year (+0.1) + model (ColBERT matches retrieval, +0.2) + topic (Retrieval, +0.15) = 0.45

BART-Pretraining.pdf
→ model (BART matches LLM/Transformer, +0.2) + topic (Pretraining, +0.1) = 0.3
```

### 2. Content Analysis (内容分析) - Weight: 60%

Analyzes extracted text from PDF (first 3 pages, focusing on abstract/introduction):

**Text Quality Factor:**
- Can extract >500 words: +0.1
- Extraction failed (scanned/encrypted): filename-only mode (-0.3 penalty)

**Keyword Density:**
- Count occurrences of category-specific keywords (case-insensitive)
- Normalize by total word count
- Score = min(0.4, keyword_count / total_words × 100)

**Example:**
```
Text: "We propose a novel retrieval model using dual-encoder architecture..."
Keywords: ["retrieval", "encoder", "embedding", "dense"]
Density: 4 / 200 words = 0.02 (capped at 0.4 → 0.02)
```

**LLM-based Understanding (if available):**
- When Claude can analyze text snippets, use semantic understanding
- Prompt-based classification with reasoning
- Boost confidence by +0.2 if LLM agrees with keyword matching

### 3. Directory Pattern Consistency (目录一致性) - Bonus: +0.1

- Does the category have existing papers with similar titles/methods?
- If yes: +0.1 consistency bonus
- Check by scanning target directory for filename keyword matches

## Confidence Thresholds

### Auto-move Threshold: 0.80
- If confidence ≥ 0.80 → automatically move without asking
- Rationale: High certainty, safe to automate

### Suggest Multiple Options: 0.50 - 0.79
- Show top 3 recommendations with confidence scores
- User selects preferred option

### Manual Decision Required: < 0.50
- Low confidence, ambiguous content
- Suggest creating new category or manual review
- Show: "No clear match found (best: 0.35). Consider new directory?"

### Scanned/Unreadable PDF: 0.20 (filename only)
- Only filename analysis possible
- Offer manual classification options

## Multi-Option Generation

When confidence is below auto-threshold, generate multiple candidates:

1. **Primary candidate:** Highest confidence (always include)
2. **Secondary candidate:** Second highest, if confidence差距 < 0.20
3. **Alternative category:** Different top-level directory if topic ambiguity exists

**Display format:**
```
1. 01_Recsys/Retrieval/     [0.72] ✓ Primary
   Reason: ColBERT is a well-known dense retrieval model

2. 02_IR_Search/            [0.58]
   Reason: Passage retrieval falls under IR domain

3. 05_Surveys/              [0.35]
   Reason: Could be a survey paper (title unclear)
```

## New Directory Detection

When no existing category matches well (max confidence < 0.4):

**Topic Extraction:**
- Use NLP to extract main topics from title/content
- Cluster similar keywords to identify new theme
- Example: ["graph", "gnn", "network", "node"] → "Graph Neural Networks"

**Directory Naming Convention:**
- Prefer adding to existing top-level: `01_Recsys/Graph_Enhanced/`
- If truly new domain: `09_Graph_Methods/`
- Use snake_case or CamelCase for multi-word names
- Numbering: Use next available number (09, 10, 11...)

**User Confirmation:**
- Present detected topic with 2-3 suggestions
- Ask user to confirm or provide custom name

## Edge Cases

### Ambiguous Papers (交叉领域)
**Scenario:** Paper spans multiple domains (e.g., "Graph-based Recommender Systems", "Multimodal Retrieval for Recommendation")

**Strategy:**
- Move the paper to its single **primary category** (highest-confidence match / user's choice)
- Create a **same-named symlink** in each other relevant category so it's discoverable from every applicable domain
- The physical file is stored only once; secondary placements are relative symlinks
- See "Cross-Domain Symlink Rules" below for the exact threshold logic

### Cross-Domain Symlink Rules
When a paper fits multiple categories, `filter_cross_domain_targets()` decides which directories receive a symlink:

- **Minimum symlink threshold:** 0.40 — only candidates scoring ≥ 0.40 are linked
- **Primary excluded:** the directory the file was moved into gets no self-link
- **Ancestors skipped:** if the primary lives inside a candidate (e.g., primary `01_Recsys/Retrieval`, candidate `01_Recsys`), the parent is redundant and skipped
- **Deepest wins:** when both a parent and a child qualify, only the more specific child is kept
- **Symlink naming:** identical to the source filename in the primary directory
- **Portability:** symlinks are relative (`../01_Recsys/Retrieval/file.pdf`) so the collection can be moved between machines

**Threshold (configurable):**
```python
SYMLINK_THRESHOLD = 0.40   # Below this → no cross-domain link for that candidate
```

### Survey/Review Papers
**Pattern:** High occurrence of "survey", "review", "overview", "taxonomy"

**Action:**
- Boost confidence for `05_Surveys/` by +0.2
- Check if survey is domain-specific (e.g., "Survey of LLMs") → could go to both

### Workshop/Extended Abstracts
**Pattern:** Short papers, often with "workshop", "demo", "poster"

**Strategy:**
- Lower confidence (shorter content, less definitive)
- Consider separate `00_Workshops/` if many such papers detected

### Non-Academic PDFs
**Pattern:** No academic structure (no abstract, no references)

**Action:**
- Skip with reason: "not_academic_paper"
- Log to separate `skipped_non_academic.jsonl`

## Configuration

Adjust these thresholds in `logger.py` or via command-line args:

```python
AUTO_THRESHOLD = 0.80        # Above this → auto-move
MULTI_OPTION_MIN = 0.50     # Below this → single option only
NEW_DIR_THRESHOLD = 0.40    # Below this → suggest new directory
```

## Future Enhancements

- **Learning from user decisions:** Track manual choices to adjust weights
- **Historical accuracy metrics:** Store actual vs. predicted for validation
- **Collaborative filtering:** If multiple users, cluster by individual preferences
- **Temporal patterns:** New categories may emerge over time; detect trends
