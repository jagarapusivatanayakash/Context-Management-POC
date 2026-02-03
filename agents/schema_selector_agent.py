"""
Schema Selector Agent - Simplified version for direct matching.

No RAG or embeddings needed - uses simple key matching.
"""

from typing import Dict, List
from config import settings


class SchemaSelectorAgent:
    """Agent for selecting schemas using simple matching."""

    def __init__(self):
        # Load system prompt for potential future use with LLM-based selection
        prompt_path = settings.PROMPTS_DIR / "schema_selection.md"
        if prompt_path.exists():
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.system_prompt = f.read()
        else:
            self.system_prompt = ""

    async def select_schema_for_table(
        self,
        table_name: str,
        properties: List[Dict],
        schemas_info: List[Dict]
    ) -> Dict:
        """
        Select best schema for a table based on simple matching.
        This is handled by the pipeline's _match_table_to_schema method.

        Args:
            table_name: Name of the table
            properties: List of properties in the table
            schemas_info: Available schemas

        Returns:
            Best matching schema
        """
        # Avoid unused variable warnings - these params are for interface compatibility
        _ = table_name, properties

        # Simple passthrough - matching is done in pipeline
        return schemas_info[0] if schemas_info else {}

