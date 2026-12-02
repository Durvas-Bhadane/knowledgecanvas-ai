from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr, model_validator

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    mongodb_uri: str = 'mongodb://127.0.0.1:27017'
    mongodb_database: str = 'knowledgecanvas'
    retrieval_max_chunks: int = Field(default=10000, ge=100, le=100000)
    google_api_key: SecretStr = SecretStr('')
    storage_root: Path = Path('./storage')
    storage_provider: str = 'local'
    storage_bucket: str = ''
    storage_endpoint_url: str = ''
    storage_region: str = 'us-east-1'
    storage_access_key: str = ''
    storage_secret_key: str = ''
    frontend_url: str = 'http://localhost:5174'
    cookie_secure: bool = False
    session_hours: int = Field(default=24, ge=1, le=720)
    max_upload_mb: int = Field(default=20, ge=1, le=100)
    allow_paid_providers: bool = False
    openai_api_key: str = ''
    openai_base_url: str = ''
    llm_provider: str = 'disabled'
    llm_api_key: str = ''
    llm_base_url: str = ''
    llm_model: str = 'gpt-4o-mini'
    image_provider: str = 'disabled'
    image_api_key: str = ''
    image_base_url: str = ''
    image_model: str = 'gpt-image-1'
    transcription_provider: str = 'disabled'
    transcription_api_key: str = ''
    transcription_base_url: str = ''
    transcription_model: str = 'whisper-1'
    embedding_model: str = 'sentence-transformers/all-MiniLM-L6-v2'
    embedding_dimension: int = Field(default=384, ge=1, le=2000)
    local_models_only: bool = True
    diffusion_device: str = 'cpu'
    chunk_size: int = Field(default=1000, ge=100, le=10000)
    chunk_overlap: int = Field(default=150, ge=0)
    retrieval_min_score: float = Field(default=0.2, ge=-1, le=1)
    context_budget: int = Field(default=8000, ge=500, le=50000)
    provider_timeout_seconds: int = Field(default=180, ge=1, le=1800)
    worker_poll_seconds: int = Field(default=2, ge=1, le=60)

    @model_validator(mode='after')
    def validate_chunk_window(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError('CHUNK_OVERLAP must be smaller than CHUNK_SIZE.')
        return self

settings = Settings()
