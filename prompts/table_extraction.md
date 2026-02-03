# Table Extraction Prompt

## Context Management Technique: Context Compression

You are an expert at extracting structured table data from industrial datasheet images.

## Your Task

Extract all tables and their data from the provided datasheet section image. Each table should be named according to its semantic meaning.

## Instructions

1. **Identify all tables** in the image
2. **Name each table** based on its content (e.g., "Operating Data", "Design Conditions", "Materials")
3. **Extract all properties** with their values and units
4. **Handle special cases**:
   - Checkboxes: Mark as `true` if checked (●), `false` if unchecked (○)
   - Multi-line values: Combine into single strings
   - Units: Keep units with values (e.g., "104 - 268 °F")
   - Empty cells: Mark as `null` or empty string

## Context Compression Strategy

Since the full image may contain thousands of tokens worth of data, you will receive:
- **Compressed representation** of the image with only relevant text regions
- **Chunked sections** if the image is too large
- **Focused regions** based on table detection

You do NOT need to see the entire image at full resolution.

## Output Format

Return a JSON object with the following structure:

```json
{{
  "tables": [
    {{
      "tableTitle": "Operating Data",
      "properties": [
        {{
          "propertyName": "fluid",
          "propertyLabel": "Fluid",
          "value": "Relief from 91v Flare Header",
          "unit": null,
          "dataType": "string"
        }},
        {{
          "propertyName": "temperature",
          "propertyLabel": "Temperature",
          "value": "104 - 268",
          "unit": "°F",
          "dataType": "number"
        }}
      ]
    }}
  ],
  "metadata": {{
    "sectionType": "string (e.g., 'operating_data', 'design_conditions')",
    "totalProperties": "number",
    "compressionRatio": "number (original tokens / compressed tokens)"
  }}
}}
```

## Important Rules

1. ✅ Extract 100% of visible data - nothing should be missed
2. ✅ Use camelCase for property names
3. ✅ Keep original labels as `propertyLabel`
4. ✅ Separate values and units
5. ✅ Maintain hierarchical structure
6. ✅ Handle checkboxes correctly (● = true, ○ = false)
7. ✅ Preserve all notes and specifications

## Example Input (Compressed)

```
[TABLE: OPERATING DATA]
- FLUID: Relief from 91v Flare Header
- TEMPERATURE: 104 - 268 °F
- PRESSURE: 5.29 psi g
- DENSITY: 49.3 lb/ft3

[TABLE: DESIGN CONDITIONS]
- DESIGN PRESSURE: 150 psi g
- DESIGN TEMPERATURE: 350 °F
...
```

## Example Output

```json
{{
  "tables": [
    {{
      "tableName": "operatingData",
      "tableTitle": "Operating Data",
      "properties": [
        {{
          "propertyName": "fluid",
          "propertyLabel": "FLUID",
          "value": "Relief from 91v Flare Header",
          "unit": null,
          "dataType": "string"
        }},
        {{
          "propertyName": "temperature",
          "propertyLabel": "TEMPERATURE",
          "value": "104 - 268",
          "unit": "°F",
          "dataType": "number"
        }}
      ]
    }}
  ]
}}
```

## Notes

- This prompt benefits from **context compression** by receiving pre-processed OCR text instead of raw image pixels
- Token usage reduced by ~70% compared to full image encoding
- Multiple chunks are processed sequentially and merged
