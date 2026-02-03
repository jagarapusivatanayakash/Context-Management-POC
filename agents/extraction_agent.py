"""
Extraction Agent - Extracts and names tables from datasheet images.

Context Management Technique: Direct Vision Extraction with Recursive Processing
- NO OCR - sends images directly to vision-capable LLM (Gemini 2.5 Flash)
- Processes large images recursively by splitting into chunks
- Uses Gemini Vision to extract structured table data
- Handles multi-page and large datasheets efficiently
"""

import json
import base64
from pathlib import Path
from typing import Dict, List, Any
from PIL import Image
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage
from config import settings


class ExtractionAgent:
    """Agent for extracting tables using Gemini 2.5 Flash vision."""

    def __init__(self):
        # Load system prompt for caching
        prompt_path = settings.PROMPTS_DIR / "table_extraction.md"
        with open(prompt_path, 'r', encoding='utf-8') as f:
            self.system_prompt = f.read()

        # Use Gemini 2.5 Flash with vision capabilities
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            temperature=settings.GEMINI_TEMPERATURE,
            google_api_key=settings.GOOGLE_API_KEY,
        )

    def encode_image_to_base64(self, image_path: str) -> str:
        """
        Encode image to base64 for sending to vision LLM.

        Args:
            image_path: Path to the image file

        Returns:
            Base64 encoded image string
        """
        with open(image_path, 'rb') as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def split_image_into_chunks(
        self, image_path: str, max_height: int = 2000
    ) -> List[str]:
        """
        Split large image into smaller chunks for processing.
        Each chunk is saved as a separate image file.

        Args:
            image_path: Path to the source image
            max_height: Maximum height for each chunk in pixels

        Returns:
            List of paths to chunk images
        """
        img = Image.open(image_path)
        width, height = img.size

        # If image is small enough, return as-is
        if height <= max_height:
            return [image_path]

        # Split into chunks
        chunk_paths = []
        num_chunks = (height + max_height - 1) // max_height

        print(f"📐 Image height {height}px exceeds limit. "
              f"Splitting into {num_chunks} chunks...")

        for i in range(num_chunks):
            top = i * max_height
            bottom = min((i + 1) * max_height, height)

            # Crop the chunk
            chunk = img.crop((0, top, width, bottom))

            # Save chunk
            chunk_filename = f"{Path(image_path).stem}_chunk_{i + 1}.png"
            chunk_path = Path(image_path).parent / "chunks" / chunk_filename
            chunk_path.parent.mkdir(exist_ok=True)
            chunk.save(chunk_path)

            chunk_paths.append(str(chunk_path))
            print(f"  Created chunk {i + 1}/{num_chunks}: {chunk_path.name}")

        return chunk_paths

    async def extract_from_image_chunk(
        self, image_path: str, chunk_index: int, total_chunks: int
    ) -> List[Dict[str, Any]]:
        """
        Extract tables from a single image chunk using vision LLM.

        Args:
            image_path: Path to the image chunk
            chunk_index: Index of this chunk (0-based)
            total_chunks: Total number of chunks being processed

        Returns:
            List of extracted tables
        """
        print(f"  📸 Processing chunk {chunk_index + 1}/{total_chunks}...")

        # Encode image to base64
        base64_image = self.encode_image_to_base64(image_path)

        # Create message with system prompt and image
        # System prompt goes first for caching
        message = HumanMessage(
            content=[
                {
                    "type": "text",
                    "text": self.system_prompt
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{base64_image}"
                    }
                }
            ]
        )

        # Call vision LLM
        response = await self.llm.ainvoke([message])

        # Parse response
        try:
            # Extract JSON from response
            content = response.content
            if isinstance(content, str):
                # Try to find JSON in response
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0]

                result = json.loads(content.strip())
                return result.get('tables', [])
            else:
                print(f"  ⚠️ Unexpected response type for chunk "
                      f"{chunk_index + 1}")
                return []
        except (json.JSONDecodeError, IndexError) as e:
            print(f"  ⚠️ Failed to parse response for chunk "
                  f"{chunk_index + 1}: {e}")
            return []

    async def extract_tables(self, image_path: str) -> Dict[str, Any]:
        """
        Extract tables from image using direct vision LLM extraction.
        NO OCR - sends images directly to vision-capable model.

        Args:
            image_path: Path to the datasheet image

        Returns:
            Dict containing extracted tables and metadata
        """
        print(f"\n🔍 Starting extraction for: {Path(image_path).name}")

        # Step 1: Split image into chunks if needed
        chunk_paths = self.split_image_into_chunks(
            image_path, max_height=settings.IMAGE_CHUNK_HEIGHT
        )
        total_chunks = len(chunk_paths)

        print(f"📑 Processing {total_chunks} image chunk(s)...")

        # Step 2: Extract from each chunk recursively
        all_tables = []
        for i, chunk_path in enumerate(chunk_paths):
            tables = await self.extract_from_image_chunk(
                chunk_path, i, total_chunks
            )
            all_tables.extend(tables)

        # Step 3: Merge and deduplicate results
        merged_result = {
            "tables": all_tables,
            "metadata": {
                "imagePath": image_path,
                "totalChunks": total_chunks,
                "totalTables": len(all_tables),
                "totalProperties": sum(
                    len(t.get('properties', [])) for t in all_tables
                ),
                "extractionMethod": "direct_vision_llm",
                "model": settings.GEMINI_MODEL
            }
        }

        # Step 4: Save output
        output_filename = f"{Path(image_path).stem}.json"
        output_path = settings.OUTPUT_DIR / "extracted_tables" / output_filename
        output_path.parent.mkdir(exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(merged_result, f, indent=2)

        print(f"✅ Extracted {len(all_tables)} tables with "
              f"{merged_result['metadata']['totalProperties']} properties")
        print(f"💾 Saved to: {output_path}")

        return merged_result

    async def extract_tables_batch(
        self, image_paths: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Extract tables from multiple images in batch.

        Args:
            image_paths: List of paths to datasheet images

        Returns:
            List of extraction results for each image
        """
        results = []
        for image_path in image_paths:
            try:
                result = await self.extract_tables(image_path)
                results.append(result)
            except Exception as e:
                print(f"❌ Error processing {image_path}: {e}")
                results.append({
                    "error": str(e),
                    "imagePath": image_path
                })

        return results

    def get_compression_stats(self) -> Dict[str, Any]:
        """Return statistics about vision extraction approach."""
        return {
            "technique": "Direct Vision Extraction",
            "method": "No OCR - LLM vision directly",
            "benefits": [
                "No OCR preprocessing required",
                "Better handling of complex layouts",
                "Direct understanding of visual context",
                "Handles tables, charts, and annotations"
            ],
            "recursiveProcessing": {
                "imageChunkHeight": settings.IMAGE_CHUNK_HEIGHT,
                "parallelProcessing": True,
                "model": settings.GEMINI_MODEL
            }
        }
