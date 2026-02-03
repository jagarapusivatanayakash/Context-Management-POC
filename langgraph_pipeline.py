"""
LangGraph Pipeline for Context Management POC

Flow:
1. Node 1: Loop through chunks folder → Extract with Gemini → Parse JSON
2. Node 2: Match table names with schema keys → Select schemas
3. Node 3: Align each table with corresponding schema
4. Node 4: Ingest into Knowledge Graph
"""

import json
from pathlib import Path
from typing import Dict, Any, TypedDict, List
from langgraph.graph import StateGraph, END
from agents import (
    ExtractionAgent,
    SchemaSelectorAgent,
    AlignmentAgent,
    KGBuilderAgent
)
from config import settings


class PipelineState(TypedDict):
    """State passed between pipeline nodes."""
    chunks_folder: str
    all_extracted_tables: List[Dict]
    table_schema_mappings: List[Dict]
    aligned_tables: List[Dict]
    kg_data: Dict
    error: str


class DatasheetProcessingPipeline:
    """LangGraph pipeline with Gemini 2.5 Flash vision extraction."""

    def __init__(self):
        self.extraction_agent = ExtractionAgent()
        self.schema_selector = SchemaSelectorAgent()
        self.alignment_agent = AlignmentAgent()
        self.kg_builder = KGBuilderAgent()
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build LangGraph workflow."""
        workflow = StateGraph(PipelineState)

        workflow.add_node("extract", self._extract_tables)
        workflow.add_node("select_schema", self._select_schema)
        workflow.add_node("align", self._align_data)
        workflow.add_node("build_kg", self._build_knowledge_graph)

        workflow.set_entry_point("extract")
        workflow.add_edge("extract", "select_schema")
        workflow.add_edge("select_schema", "align")
        workflow.add_edge("align", "build_kg")
        workflow.add_edge("build_kg", END)

        return workflow.compile()

    async def _extract_tables(self, state: PipelineState) -> PipelineState:
        """
        Node 1: Extract tables from all images in chunks folder.
        Loop through all images → Send to Gemini 2.5 Flash → Parse JSON.
        """
        print("\n" + "=" * 60)
        print("🔄 Node 1: Extracting from All Images (Gemini Vision)")
        print("=" * 60)

        chunks_folder = Path(state['chunks_folder'])

        # Get all image files
        image_files = sorted(
            list(chunks_folder.glob("*.png")) +
            list(chunks_folder.glob("*.jpg")) +
            list(chunks_folder.glob("*.jpeg"))
        )

        if not image_files:
            print("⚠️  No images found in chunks folder")
            state['all_extracted_tables'] = []
            return state

        print(f"📸 Found {len(image_files)} images to process")

        # Extract from each image
        all_tables = []
        for idx, image_path in enumerate(image_files, 1):
            print(f"\n--- Processing Image {idx}/{len(image_files)}: "
                  f"{image_path.name} ---")

            extracted = await self.extraction_agent.extract_tables(
                str(image_path)
            )

            # Add metadata to each table
            for table in extracted.get('tables', []):
                table['sourceImage'] = image_path.name
                table['imageIndex'] = idx
                all_tables.append(table)

        state['all_extracted_tables'] = all_tables

        print(f"\n✅ Extracted {len(all_tables)} tables from "
              f"{len(image_files)} images")

        return state

    async def _select_schema(self, state: PipelineState) -> PipelineState:
        """
        Node 2: Schema Selection based on table names.
        Match table names with schema keys → Select best schema.
        """
        print("\n" + "=" * 60)
        print("🔄 Node 2: Schema Selection (Matching)")
        print("=" * 60)

        all_tables = state['all_extracted_tables']

        if not all_tables:
            print("⚠️  No tables to process")
            state['table_schema_mappings'] = []
            return state

        # Load available schemas
        schema_files = list(settings.SCHEMAS_DIR.glob("*.json"))
        schemas_info = []

        for schema_file in schema_files:
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema = json.load(f)
                schemas_info.append({
                    'schemaId': schema_file.stem,
                    'schemaTitle': schema.get('title', schema_file.stem),
                    'schemaKeys': list(schema.get('properties', {}).keys()),
                    'schemaPath': str(schema_file),
                    'schemaData': schema
                })

        print(f"📚 Loaded {len(schemas_info)} schemas")
        
        # Display schema keys for matching
        for schema_info in schemas_info:
            print(f"\n📋 Schema: {schema_info['schemaTitle']}")
            print(f"   Keys: {', '.join(schema_info['schemaKeys'])}")

        # Match each table to best schema
        mappings = []
        for table in all_tables:
            table_name = table.get('tableTitle',
                                   table.get('tableName', 'Unknown'))

            # Find best matching schema
            best_schema = self._match_table_to_schema(
                table_name,
                table.get('properties', []),
                schemas_info
            )

            mappings.append({
                'table': table,
                'tableName': table_name,
                'selectedSchema': best_schema,
                'schemaSection': best_schema.get('schemaSection'),
                'schemaSectionData': best_schema.get('schemaSectionData'),
                'matchScore': best_schema.get('matchScore', 0),
                'sourceImage': table.get('sourceImage'),
                'imageIndex': table.get('imageIndex')
            })

            schema_section = best_schema.get('schemaSection', 'N/A')
            print(f"   • {table_name} → {schema_section}")

        state['table_schema_mappings'] = mappings

        print(f"\n✅ Mapped {len(mappings)} tables to schema sections")

        return state

    def _match_table_to_schema(
        self,
        table_name: str,
        properties: List[Dict],
        schemas: List[Dict]
    ) -> Dict:
        """Match a table to the best schema based on name and keys."""
        table_name_lower = table_name.lower()

        # Extract property names from table
        # Define mapping rules for table names to schema sections
        mapping_rules = {
            'metaData': ['general', 'information', 'metadata', 'item', 'cable'],
            'operatingData': ['operating', 'operation', 'data'],
            'designConditions': ['design', 'condition'],
            'materials': ['material'],
            'accessories': ['accessor', 'supplied'],
            'equipment': ['equipment', 'capacity', 'diameter']
        }

        # Find best matching schema section
        best_section = None
        best_score = 0

        for section_name, keywords in mapping_rules.items():
            score = sum(1 for keyword in keywords if keyword in table_name_lower)
            if score > best_score:
                best_score = score
                best_section = section_name

        # Default to metaData if no match
        if not best_section or best_score == 0:
            best_section = 'metaData'

        # Get schema and extract specific section
        schema = schemas[0] if schemas else {}
        schema_data = schema.get('schemaData', {})
        schema_section = schema_data.get('properties', {}).get(best_section, {})

        return {
            'schemaId': schema.get('schemaId'),
            'schemaTitle': schema.get('schemaTitle'),
            'schemaSection': best_section,
            'schemaSectionData': schema_section,
            'schemaPath': schema.get('schemaPath'),
            'matchScore': best_score
        }

    async def _align_data(self, state: PipelineState) -> PipelineState:
        """
        Node 3: Align each table with its schema.
        Send table + schema to LLM → Get aligned JSON.
        """
        print("\n" + "=" * 60)
        print("🔄 Node 3: Schema Alignment")
        print("=" * 60)

        mappings = state['table_schema_mappings']

        if not mappings:
            print("⚠️  No mappings to align")
            state['aligned_tables'] = []
            return state

        aligned_tables = []

        for idx, mapping in enumerate(mappings, 1):
            table = mapping['table']
            schema_section = mapping.get('schemaSection', 'unknown')
            schema_section_data = mapping.get('schemaSectionData', {})
            table_name = mapping['tableName']

            print(f"\n--- Aligning {idx}/{len(mappings)}: "
                  f"{table_name} → {schema_section} ---")

            # Align table to specific schema section
            aligned = await self.alignment_agent.align_table_to_schema(
                table,
                schema_section_data
            )

            aligned['metadata'] = {
                'tableName': table_name,
                'schemaSection': schema_section,
                'sourceImage': mapping['sourceImage'],
                'imageIndex': mapping['imageIndex']
            }

            aligned_tables.append(aligned)

        state['aligned_tables'] = aligned_tables

        print(f"\n✅ Aligned {len(aligned_tables)} tables to schemas")

        return state

    async def _build_knowledge_graph(
        self,
        state: PipelineState
    ) -> PipelineState:
        """
        Node 4: Build knowledge graph.
        Ingest aligned data into KG.
        """
        print("\n" + "=" * 60)
        print("🔄 Node 4: Building Knowledge Graph")
        print("=" * 60)

        aligned_tables = state['aligned_tables']

        if not aligned_tables:
            print("⚠️  No aligned tables to ingest")
            state['kg_data'] = {}
            return state

        # Build KG
        kg_result = await self.kg_builder.ingest_tables(aligned_tables)

        state['kg_data'] = kg_result

        # Display results
        print("\n✅ Built Knowledge Graph:")
        print(f"   • Total Nodes: {kg_result.get('totalEntities', 0)}")
        print(f"   • Node Types: {', '.join(kg_result.get('nodeTypes', []))}")
        print(f"   • Relationships: {kg_result.get('totalRelationships', 0)}")
        print(f"   • Graph: {kg_result.get('outputPath', 'N/A')}")
        print(f"   • Cypher: {kg_result.get('cypherPath', 'N/A')}")
        
        # Display Neo4j ingestion status
        neo4j_status = kg_result.get('neo4jIngestion', {})
        status = neo4j_status.get('status', 'unknown')
        
        if status == 'success':
            print("\n✅ Neo4j Ingestion Successful:")
            print(f"   • Database: {settings.NEO4J_URI}")
            print(
                f"   • Nodes Created: "
                f"{neo4j_status.get('nodesCreated', 0)}"
            )
            print(
                f"   • Relationships Created: "
                f"{neo4j_status.get('relationshipsCreated', 0)}"
            )
        elif status == 'skipped':
            print("\n⚠️  Neo4j Ingestion Skipped:")
            print(f"   • Reason: {neo4j_status.get('message', 'Unknown')}")
            print("   • Use Cypher file for manual import")
        else:
            print("\n❌ Neo4j Ingestion Failed:")
            print(f"   • Error: {neo4j_status.get('message', 'Unknown')}")

        return state

    async def run(self, chunks_folder: str = None) -> Dict[str, Any]:
        """
        Run the complete pipeline.

        Args:
            chunks_folder: Path to folder containing image chunks
                          Defaults to data/chunks

        Returns:
            Final pipeline state
        """
        if chunks_folder is None:
            chunks_folder = str(settings.DATA_DIR / "chunks")

        # Ensure chunks folder exists
        chunks_path = Path(chunks_folder)
        if not chunks_path.exists():
            # Try parent folder
            chunks_path = settings.DATA_DIR
            if not chunks_path.exists():
                raise ValueError(f"Folder not found: {chunks_folder}")

        print(f"📂 Using folder: {chunks_path}")

        initial_state = PipelineState(
            chunks_folder=str(chunks_path),
            all_extracted_tables=[],
            table_schema_mappings=[],
            aligned_tables=[],
            kg_data={},
            error=""
        )

        # Run pipeline
        result = await self.graph.ainvoke(initial_state)

        return result
