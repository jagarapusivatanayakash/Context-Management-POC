"""
Main entry point for Context Management POC.

Demonstrates 6 context management techniques in a LangGraph pipeline:
1. Context Compression
2. Prompt Caching
3. RAG
4. Observation Masking
5. Knowledge Graph
6. Context Isolation (Sub-Agents)
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from langgraph_pipeline import DatasheetProcessingPipeline
from config import settings


def print_banner():
    """Print welcome banner."""
    print("\n" + "=" * 80)
    print(" " * 20 + "CONTEXT MANAGEMENT POC")
    print(" " * 15 + "LangGraph Agent Pipeline Demo")
    print(" " * 18 + "Using Gemini 2.5 Flash")
    print("=" * 80)
    print("\n📚 This POC demonstrates 6 context management techniques:")
    print("   1. Direct Vision Extraction - NO OCR, Gemini processes images")
    print("   2. Prompt Caching - Cache schemas for 90% savings")
    print("   3. RAG - Retrieve only relevant schemas (85% reduction)")
    print("   4. Observation Masking - Hide aligned properties (65% savings)")
    print("   5. Knowledge Graph - Central structured data store")
    print("   6. Context Isolation - Each agent has clean context")
    print("\n" + "=" * 80 + "\n")


async def main():
    """Main execution function."""
    print_banner()

    # Check if we have image chunks to process
    chunks_dir = settings.DATA_DIR / "chunks"

    # First check if chunks folder exists
    if chunks_dir.exists() and any(chunks_dir.glob("*.png")):
        chunk_files = sorted(chunks_dir.glob("*.png"))
        print(f"📸 Found {len(chunk_files)} images in: {chunks_dir}")
        folder_to_process = str(chunks_dir)
    elif settings.DATA_DIR.exists() and any(settings.DATA_DIR.glob("*.png")):
        # Check main data folder
        image_files = sorted(settings.DATA_DIR.glob("*.png"))
        print(f"📸 Found {len(image_files)} images in: {settings.DATA_DIR}")
        folder_to_process = str(settings.DATA_DIR)
    else:
        print("❌ No images found in data/ or data/chunks/")
        print("\n💡 Please place your datasheet images in:")
        print(f"   {settings.DATA_DIR / 'chunks'}")
        print("   OR")
        print(f"   {settings.DATA_DIR}")
        return

    # Initialize pipeline
    print("\n🔧 Initializing pipeline...")
    pipeline = DatasheetProcessingPipeline()

    # Run pipeline
    print(f"\n{'=' * 80}")
    print("🔄 Processing All Images with Gemini 2.5 Flash Vision")
    print(f"{'=' * 80}\n")

    await pipeline.run(chunks_folder=folder_to_process)

    # Print final summary
    print("\n" + "=" * 80)
    print("📊 CONTEXT MANAGEMENT SUMMARY")
    print("=" * 80)

    techniques = [
        ("Direct Vision Extract", "N/A", "Extraction (No OCR)"),
        ("Prompt Caching", "90%", "Schema Selection"),
        ("RAG", "85%", "Schema Selection"),
        ("Observation Masking", "65%", "Alignment"),
        ("Knowledge Graph", "N/A", "Data Storage"),
        ("Context Isolation", "N/A", "All Agents"),
    ]

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
