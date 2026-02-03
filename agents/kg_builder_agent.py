"""
KG Builder Agent - Builds knowledge graph from aligned data.

Stores in JSON format and directly ingests to Neo4j database
Creates:
- Datasheet node (from metaData)
- Property nodes (operatingData, designConditions, materials, accessories, equipment)
- Relationships: PART_OF_DATASHEET, BELONGS_TO_DOCUMENT
"""

import json
import uuid
from typing import Dict, Any, List
from datetime import datetime
from config import settings
from neo4j import GraphDatabase
from loguru import logger


class KGBuilderAgent:
    """Agent for building knowledge graph from aligned schema data."""

    def __init__(self):
        self.nodes = []
        self.relationships = []
        self.neo4j_driver = None
        self._connect_to_neo4j()

    def _connect_to_neo4j(self):
        """Connect to Neo4j database."""
        try:
            self.neo4j_driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # Test connection
            with self.neo4j_driver.session() as session:
                session.run("RETURN 1")
            logger.info(f"✅ Connected to Neo4j at {settings.NEO4J_URI}")
        except Exception as e:
            logger.warning(f"⚠️  Could not connect to Neo4j: {e}")
            logger.warning("📝 Will generate Cypher files only (no direct ingestion)")
            self.neo4j_driver = None

    def __del__(self):
        """Close Neo4j connection."""
        if self.neo4j_driver:
            self.neo4j_driver.close()

    def _generate_uuid(self) -> str:
        """Generate a unique ID."""
        return str(uuid.uuid4())

    def _flatten_for_neo4j(self, data: Any, prefix: str = '') -> Dict:
        """
        Flatten nested dictionaries for Neo4j.
        Neo4j doesn't support nested maps as properties.
        """
        result = {}

        if isinstance(data, dict):
            for key, value in data.items():
                new_key = f"{prefix}{key}" if prefix else key

                if isinstance(value, dict):
                    # Recursively flatten nested dicts
                    result.update(self._flatten_for_neo4j(value, f"{new_key}_"))
                elif isinstance(value, (list, tuple)):
                    # Convert lists to strings
                    result[new_key] = json.dumps(value)
                elif value is not None:
                    result[new_key] = value

        return result

    def _create_datasheet_node(self, metadata_section: Dict) -> Dict:
        """Create Datasheet node from metaData section."""
        # Extract aligned data directly (flat structure)
        aligned_data = metadata_section.get('alignedData', {})

        node = {
            'id': self._generate_uuid(),
            'label': 'Datasheet',
            'properties': {
                'equipmentType': aligned_data.get('equipmentType'),
                'equipmentTag': aligned_data.get('equipmentTag'),
                'equipmentName': aligned_data.get('equipmentName'),
                'documentNumber': aligned_data.get('documentNumber'),
                'revisionNumber': aligned_data.get('revisionNumber'),
                'sourceImage': metadata_section.get('sourceImage'),
                'createdAt': datetime.now().isoformat()
            }
        }

        return node

    def _create_property_node(
        self,
        section_name: str,
        section_data: Dict,
        datasheet_id: str
    ) -> tuple:
        """
        Create property node and relationship to datasheet.

        Returns:
            Tuple of (node, relationship)
        """
        # Get flat aligned data directly
        aligned_data = section_data.get('alignedData', {})

        # Create node with flat properties
        node = {
            'id': self._generate_uuid(),
            'label': section_name,
            'properties': aligned_data,  # Already flat
            'metadata': {
                'sourceImage': section_data.get('sourceImage'),
                'tableName': section_data.get('tableName'),
                'createdAt': datetime.now().isoformat()
            }
        }

        # Create relationship
        relationship = {
            'id': self._generate_uuid(),
            'type': 'PART_OF_DATASHEET',
            'from': node['id'],
            'to': datasheet_id,
            'properties': {
                'sectionType': section_name,
                'createdAt': datetime.now().isoformat()
            }
        }

        return node, relationship

    async def ingest_tables(self, aligned_tables: List[Dict]) -> Dict:
        """
        Ingest aligned tables into knowledge graph.
        Creates proper graph structure with Datasheet node and relationships.

        Args:
            aligned_tables: List of aligned table data

        Returns:
            Summary of KG ingestion
        """
        # Organize aligned data by schema section (FLAT structure)
        organized_data = {}

        for table in aligned_tables:
            metadata = table.get('metadata', {})
            schema_section = metadata.get('schemaSection', 'unknown')

            # Extract alignedData directly (no extra wrapping)
            aligned_data = table.get('alignedData', {})

            # Add to organized data with flat structure
            if schema_section not in organized_data:
                organized_data[schema_section] = []

            organized_data[schema_section].append({
                'alignedData': aligned_data,  # Flat structure
                'sourceImage': metadata.get('sourceImage'),
                'tableName': metadata.get('tableName')
            })

        # Create graph structure
        self.nodes = []
        self.relationships = []

        # 1. Create Datasheet node from metaData
        datasheet_node = None
        if 'metaData' in organized_data:
            datasheet_node = self._create_datasheet_node(
                organized_data['metaData'][0]
            )
            self.nodes.append(datasheet_node)

        # 2. Create property nodes and relationships
        if datasheet_node:
            for section_name, section_list in organized_data.items():
                if section_name == 'metaData':
                    continue  # Already processed

                for section_data in section_list:
                    node, relationship = self._create_property_node(
                        section_name,
                        section_data,
                        datasheet_node['id']
                    )
                    self.nodes.append(node)
                    self.relationships.append(relationship)

        # Create graph JSON output
        graph_output = {
            'nodes': self.nodes,
            'relationships': self.relationships,
            'summary': {
                'totalNodes': len(self.nodes),
                'totalRelationships': len(self.relationships),
                'nodeTypes': list(set(n['label'] for n in self.nodes)),
                'timestamp': datetime.now().isoformat()
            }
        }

        # Save graph structure
        graph_path = settings.OUTPUT_DIR / "knowledge_graph" / "graph_structure.json"
        graph_path.parent.mkdir(exist_ok=True)
        with open(graph_path, 'w', encoding='utf-8') as f:
            json.dump(graph_output, f, indent=2)

        # Also save aligned data (backward compatibility)
        aligned_output = {
            'alignedData': organized_data,
            'summary': {
                'totalTables': len(aligned_tables),
                'sectionsCovered': list(organized_data.keys()),
                'timestamp': datetime.now().isoformat()
            }
        }

        aligned_path = settings.OUTPUT_DIR / "knowledge_graph" / "aligned_data.json"
        with open(aligned_path, 'w', encoding='utf-8') as f:
            json.dump(aligned_output, f, indent=2)

        # Generate Neo4j Cypher queries
        cypher_queries = self._generate_cypher_queries()
        cypher_path = settings.OUTPUT_DIR / "knowledge_graph" / "neo4j_import.cypher"
        with open(cypher_path, 'w', encoding='utf-8') as f:
            f.write(cypher_queries)

        # Ingest to Neo4j if connected
        ingestion_status = self._ingest_to_neo4j()

        return {
            'totalEntities': len(self.nodes),
            'totalRelationships': len(self.relationships),
            'outputPath': str(graph_path),
            'alignedDataPath': str(aligned_path),
            'cypherPath': str(cypher_path),
            'sectionsCovered': list(organized_data.keys()),
            'nodeTypes': list(set(n['label'] for n in self.nodes)),
            'neo4jIngestion': ingestion_status
        }

    def _extract_entities(self, table: Dict) -> List[Dict]:
        """Extract entities from aligned table."""
        entities = []

        # Extract based on table structure
        metadata = table.get('metadata', {})
        table_name = metadata.get('tableName', 'Unknown')

        # Create entity for this table/record
        entity = {
            'id': self._generate_uuid(),
            'type': table_name,
            'properties': table.get('properties', {}),
            'sourceImage': metadata.get('sourceImage'),
            'schema': metadata.get('schemaUsed')
        }

        entities.append(entity)

        return entities

    def _extract_relationships(self, table: Dict) -> List[Dict]:
        """Extract relationships from aligned table."""
        # Avoid unused variable warning - table param for interface compatibility
        _ = table

        relationships = []

        # For now, just create basic containment relationships
        # This can be expanded based on schema structure

        return relationships

    def _generate_cypher_queries(self) -> str:
        """Generate Neo4j Cypher queries for importing the graph."""
        queries = []

        queries.append("// Neo4j Cypher Import Queries")
        queries.append("// Generated: " + datetime.now().isoformat())
        queries.append("")
        queries.append("// Clear existing data (optional)")
        queries.append("MATCH (n) DETACH DELETE n;")
        queries.append("")

        # Create nodes
        queries.append("// Create Nodes")
        for node in self.nodes:
            label = node['label']
            node_id = node['id']
            props = node['properties']

            # Build properties string
            prop_strings = []
            for key, value in props.items():
                if value is not None:
                    if isinstance(value, str):
                        prop_strings.append(f"{key}: '{value}'")
                    else:
                        prop_strings.append(f"{key}: {value}")

            props_str = ', '.join(prop_strings)
            query = f"CREATE (:{label} {{id: '{node_id}', {props_str}}});"
            queries.append(query)

        queries.append("")
        queries.append("// Create Relationships")

        # Create relationships
        for rel in self.relationships:
            rel_type = rel['type']
            from_id = rel['from']
            to_id = rel['to']

            query = f"""MATCH (a {{id: '{from_id}'}}), (b {{id: '{to_id}'}})
CREATE (a)-[:{rel_type}]->(b);"""
            queries.append(query)

        return '\n'.join(queries)

    def _ingest_to_neo4j(self) -> Dict[str, Any]:
        """Ingest graph data directly to Neo4j database."""
        if not self.neo4j_driver:
            return {
                'status': 'skipped',
                'message': 'Neo4j not connected',
                'nodesCreated': 0,
                'relationshipsCreated': 0
            }

        try:
            with self.neo4j_driver.session() as session:
                # Clear existing data (optional - commented out for safety)
                # session.run("MATCH (n) DETACH DELETE n")

                # Create nodes
                nodes_created = 0
                for node in self.nodes:
                    label = node['label']
                    node_id = node['id']
                    props = node['properties']

                    # Flatten nested properties for Neo4j
                    flat_props = self._flatten_for_neo4j(props)
                    flat_props['id'] = node_id

                    # Add metadata if present
                    if 'metadata' in node:
                        metadata = node['metadata']
                        for key, value in metadata.items():
                            if value is not None:
                                flat_props[f"meta_{key}"] = value

                    # Create node with label and properties
                    query = f"CREATE (n:{label} $props) RETURN n"
                    session.run(query, props=flat_props)
                    nodes_created += 1

                # Create relationships
                relationships_created = 0
                for rel in self.relationships:
                    rel_type = rel['type']
                    from_id = rel['from']
                    to_id = rel['to']

                    query = f"""
                    MATCH (a {{id: $from_id}}), (b {{id: $to_id}})
                    CREATE (a)-[r:{rel_type}]->(b)
                    RETURN r
                    """
                    session.run(query, from_id=from_id, to_id=to_id)
                    relationships_created += 1

                logger.info(
                    f"✅ Ingested to Neo4j: {nodes_created} nodes, "
                    f"{relationships_created} relationships"
                )

                return {
                    'status': 'success',
                    'message': (
                        f'Successfully ingested to Neo4j at '
                        f'{settings.NEO4J_URI}'
                    ),
                    'nodesCreated': nodes_created,
                    'relationshipsCreated': relationships_created
                }

        except Exception as e:
            logger.error(f"❌ Neo4j ingestion failed: {e}")
            return {
                'status': 'failed',
                'message': str(e),
                'nodesCreated': 0,
                'relationshipsCreated': 0
            }

