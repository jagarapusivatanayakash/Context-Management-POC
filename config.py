"""Configuration settings for the Context Management POC."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Project paths
    PROJECT_ROOT: Path = Path(__file__).parent
    DATA_DIR: Path = PROJECT_ROOT / "data"
    SCHEMAS_DIR: Path = PROJECT_ROOT / "schemas"
    PROMPTS_DIR: Path = PROJECT_ROOT / "prompts"
    OUTPUT_DIR: Path = PROJECT_ROOT / "output"

    # Gemini Configuration
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_TEMPERATURE: float = 0.0
    GEMINI_MAX_TOKENS: int = 8192

    # Context Management Settings
    IMAGE_CHUNK_HEIGHT: int = 2000  # Max height per image chunk in pixels

    # Knowledge Graph Settings
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USERNAME: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent / ".env",
        env_file_encoding='utf-8',
        case_sensitive=True,
        extra='ignore'
    )

    @property
    def NEO4J_USER(self) -> str:
        """Alias for NEO4J_USERNAME for backward compatibility."""
        return self.NEO4J_USERNAME

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = str(PROJECT_ROOT / "output" / "pipeline.log")


# Global settings instance
settings = Settings()

# Create output directories
settings.OUTPUT_DIR.mkdir(exist_ok=True)
(settings.OUTPUT_DIR / "extracted_tables").mkdir(exist_ok=True)
(settings.OUTPUT_DIR / "knowledge_graph").mkdir(exist_ok=True)
