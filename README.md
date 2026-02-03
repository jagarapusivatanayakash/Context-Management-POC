# Context Management POC

## The Problem

Organizations have hundreds of **engineering datasheets** (PDFs, multi-page documents). Each page contains multiple **tables** with technical specifications. Sending entire datasheets to LLMs is:

- ❌ **Expensive** - 10K-30K tokens per datasheet (images even more)
- ❌ **Slow** - Large context processing delays
- ❌ **Inefficient** - 90% of content is irrelevant for specific queries

## The Solution: Context Management Pipeline

We demonstrate **6 context management techniques** to reduce token usage by 95% while maintaining data accuracy.

## Complete Pipeline Flow

```
Multi-Page Datasheets (PDFs)
         ↓
[1] Table Detection Model → Individual Table Images  [🔄 Can be added]
         ↓
[2] Image → JSON Extraction (90% reduction)  [✅ Implemented]
         ↓
[3] Selective Schema Retrieval (85% reduction)  [✅ Implemented]
         ↓
[4] Schema Alignment + Validation  [✅ Implemented]
         ↓
[5] Knowledge Graph (Unified Context)  [✅ Implemented]
         ↓
[6] Chatbot Queries → Natural Language Answers  [🔄 Can be added]
```

**Current POC Scope**: Steps 2-5 (Core context management pipeline)

**Context Reduction**: 30K tokens → 1.5K tokens (95% savings)

## File Structure

```
context_management_poc/
├── main.py                   # Entry point
├── langgraph_pipeline.py     # LangGraph workflow
├── config.py                 # Settings
├── .env                      # API keys
├── requirements.txt          # Dependencies
│
├── agents/
│   ├── extraction_agent.py   # Image → JSON (Gemini Vision)
│   ├── schema_selector_agent.py
│   ├── alignment_agent.py
│   └── kg_builder_agent.py
│
├── prompts/
│   ├── table_extraction.md
│   └── schema_alignment.md
│
├── schemas/
│   └── drum_schema.json
│
├── data/
│   └── chunks/              # Place table images here
│       ├── table_1.png
│       └── table_2.png
```

## Context Management Techniques Implemented

### ✅ Active in POC

1. **Context Compression** - Image → JSON (90% reduction)
2. **Context Seclection** - Fetch only relevant schema sections (85% reduction)
3. **Prompt Caching** - Cache system prompts (90% cost reduction)
4. **Knowledge Graph** - Unify all data into queryable graph structure
5. **Rolling Window** - Process tables chunk by chunk (not entire datasheet)
6. **Scratchpads** - Store intermediate state between pipeline stages

### 🔄 Can Be Added

- **Table Detection** - Auto-detect tables from full datasheets (YOLOv8, Table Transformer)
- **Chatbot Interface** - Natural language queries over knowledge graph
- **Vector Search** - Semantic search for similar tables/specifications

---

## Detailed: How Each Technique Works

### 1. Context Compression (Image → JSON)

**Status**: ✅ ACTIVE

- **Input**: Table images from `data/chunks/` (5K-10K tokens per image)
- **Process**: Gemini Vision API extracts structured JSON (NO OCR needed)
- **Output**: Compressed JSON with only table data (500-1K tokens)
- **Savings**: 90% reduction - Image tokens → Structured JSON

### 2. Selective Schema Retrieval

**Status**: ✅ ACTIVE (replaces traditional RAG)

- **Input**: Extracted table names + all available schemas
- **Process**: Match table type to specific schema section only
- **Output**: Selected schema section (not entire schema library)
- **Savings**: 85% reduction - Send only relevant properties

### 3. Schema Alignment

**Status**: ✅ ACTIVE (Simple mode)

- **Input**: Extracted data + selected schema section
- **Process**: Align extracted properties to schema structure
- **Output**: Schema-compliant JSON ready for knowledge graph
- **Note**: Observation masking code exists but NOT called in POC

### 4. Knowledge Graph (Unified Context)

**Status**: ✅ ACTIVE

- **Input**: All aligned tables from multiple datasheets
- **Process**: Combine into single graph with nodes + relationships
- **Output**: Neo4j-compatible graph export
- **Benefit**: Query all data in one unified structure with minimal context

## Setup & Run

### 1. Install Dependencies

```bash
cd sample/context_management_poc
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file:

```env
GOOGLE_API_KEY=your_google_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TEMPERATURE=0.0

# Optional (for Knowledge Graph)
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password
```

### 3. Add Data

Place table chunk images in `data/chunks/`:

- `table_1.png`
- `table_2.png`
- etc.

**Note:** For this POC, manually place pre-extracted table images. In production, these chunks come from an automated table detection model (see "Future Enhancements" below).

### 4. Run Pipeline

```bash
python main.py
```

## Output

```text
Node 1: Extract tables from images → JSON
Node 2: Select relevant schemas → Reduce context 85%
Node 3: Align data to schema → Validate structure
Node 4: Build knowledge graph → Unified context
```

Files generated in `output/`:

- `extracted_tables.json` - Raw extraction results
- `aligned_data.json` - Schema-aligned validated data
- `kg_export.json` - Knowledge graph structure (Neo4j compatible)

---

## Future Enhancements (Not in Current POC)

### 1. Table Detection Module

Add upstream table detection to automate chunk extraction:

```bash
# Detect tables from full datasheets
python detect_tables.py --input datasheets/ --output data/chunks/

# Then process detected chunks
python main.py
```

**Key Insight**: Knowledge graphs enable **"less context, more information"** - store everything once, query efficiently forever.
