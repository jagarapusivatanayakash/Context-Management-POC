# Schema Selection Prompt

## Context Management Technique: RAG + Prompt Caching

You are an expert at selecting the most appropriate schema for industrial datasheet data.

## Your Task

Given extracted table data, select the best matching schema from the available schema library.

## Instructions

1. **Analyze the extracted tables** - understand their structure and content
2. **Review candidate schemas** - only the top relevant schemas are provided (via RAG)
3. **Select the best match** - choose the schema that best fits the data
4. **Provide reasoning** - explain why this schema was selected

## RAG Context

Instead of seeing ALL schemas in the library (which would consume 50,000+ tokens), you receive:
- **Top 3-5 most relevant schemas** based on semantic similarity
- **Schema metadata** (name, equipment type, key sections)
- **Schema excerpts** showing structure (not full definitions)

This reduces context by ~85%.

## Prompt Caching

The schema library structure and descriptions are **cached** across calls:
- ✅ First call: Full schema descriptions loaded
- ✅ Subsequent calls: Retrieved from cache (no token cost)
- ✅ Cache TTL: 7 days
- ✅ Token savings: 90% on repeated calls

## Input

You will receive:

1. **Extracted Table Data** (from previous step):
```json
{
  "tables": [
    {
      "tableName": "operatingData",
      "properties": [...]
    }
  ]
}
```

2. **Candidate Schemas** (retrieved via RAG):
```json
{
  "candidates": [
    {
      "schemaId": "drum_schema",
      "equipmentType": "DRUM",
      "relevanceScore": 0.92,
      "matchingTables": ["operatingData", "designConditions", "materials"],
      "schemaExcerpt": {
        "metaData": {...},
        "operatingData": {...}
      }
    },
    {
      "schemaId": "vessel_schema",
      "equipmentType": "VESSEL",
      "relevanceScore": 0.78,
      "matchingTables": ["operatingData", "equipment"],
      "schemaExcerpt": {...}
    }
  ]
}
```

## Output Format

```json
{
  "selectedSchema": {
    "schemaId": "drum_schema",
    "equipmentType": "DRUM",
    "confidence": 0.95
  },
  "reasoning": {
    "matchingTables": ["operatingData", "designConditions", "materials", "accessories"],
    "matchingProperties": 47,
    "totalProperties": 52,
    "matchScore": 0.90,
    "keyReasons": [
      "Operating Data table structure matches drum schema",
      "Design Conditions includes pressure vessel specific fields",
      "Materials section includes shell/head specifications",
      "Accessories table present (typical for drums)"
    ]
  },
  "alternativeSchemas": [
    {
      "schemaId": "vessel_schema",
      "confidence": 0.72,
      "reason": "Similar but missing drum-specific accessories"
    }
  ]
}
```

## Selection Criteria

Rank schemas based on:

1. **Table Name Matches** (40% weight)
   - How many extracted tables match schema tables?

2. **Property Coverage** (35% weight)
   - What % of extracted properties exist in schema?

3. **Equipment Type Signals** (15% weight)
   - Keywords like "Relief Drum", "Vessel", "Exchanger"

4. **Structural Similarity** (10% weight)
   - Hierarchical organization matches

## Example

**Input Tables**: operatingData, designConditions, materials, accessories

**Candidate Schemas**:
- drum_schema (has all 4 tables) ✅
- vessel_schema (has 3 tables)
- exchanger_schema (has 2 tables)

**Selection**: drum_schema with 95% confidence

## Notes

- This prompt uses **RAG** to retrieve only relevant schemas
- **Prompt caching** saves 90% of schema description tokens
- Combined: ~95% reduction in schema-related token usage
- Faster inference time due to smaller context
