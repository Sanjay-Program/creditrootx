"""
CREDITROOT X — Application Settings
Uses pydantic-settings for type-safe environment variable management.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # =========================================================
    # SERVER
    # =========================================================
    HOST:        str = "0.0.0.0"
    PORT:        int = 8000
    ENVIRONMENT: str = "development"
    DEBUG:       bool = False

    # =========================================================
    # DATABASE
    # =========================================================
    DATABASE_URL:      str = "postgresql+asyncpg://creditrootx:password@localhost:5432/creditrootx"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # =========================================================
    # REDIS
    # =========================================================
    REDIS_URL:      str = "redis://localhost:6379/0"
    CACHE_TTL:      int = 300   # seconds
    RATE_LIMIT_RPM: int = 60    # requests per minute

    # =========================================================
    # SECURITY
    # =========================================================
    SECRET_KEY:          str = "CHANGE_THIS_IN_PRODUCTION_USE_256_BIT_KEY"
    JWT_ALGORITHM:       str = "HS256"
    JWT_EXPIRE_MINUTES:  int = 60 * 24  # 24 hours
    CORS_ORIGINS:        List[str] = [
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:8000",
        "https://creditrootx.app",
    ]

    # =========================================================
    # BLOCKCHAIN
    # =========================================================
    ETHEREUM_RPC_URL:    str = "https://eth-sepolia.g.alchemy.com/v2/YOUR_KEY"
    POLYGON_RPC_URL:     str = "https://polygon-amoy.g.alchemy.com/v2/YOUR_KEY"
    BASE_RPC_URL:        str = "https://base-sepolia.g.alchemy.com/v2/YOUR_KEY"
    CHAIN_ID:            int = 11155111  # Sepolia

    # Contract addresses (populated after deployment)
    CREDIT_SCORER_ADDRESS:     str = ""
    SOUL_TOKEN_ADDRESS:        str = ""
    LENDING_POOL_ADDRESS:      str = ""
    ATTESTATION_ADDRESS:       str = ""
    GOVERNANCE_TOKEN_ADDRESS:  str = ""

    # =========================================================
    # AI ENGINE
    # =========================================================
    AI_ENGINE_URL:    str = "http://localhost:8001"
    AI_ENGINE_KEY:    str = "internal_ai_key"

    # =========================================================
    # INDEXER
    # =========================================================
    INDEXER_URL:      str = "http://localhost:8002"

    # =========================================================
    # IPFS
    # =========================================================
    IPFS_GATEWAY:     str = "https://ipfs.io/ipfs/"
    PINATA_API_KEY:   str = ""
    PINATA_SECRET:    str = ""


settings = Settings()
