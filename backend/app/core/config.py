from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./dev.db"
    SECRET_KEY: str = "dev-secret-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    UPLOAD_DIR: str = "./uploads"
    MAX_RESUME_MB: int = 5
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Weights for the candidate-job matching algorithm (normalised at runtime)
    W_SKILLS: float = 40
    W_EXPERIENCE: float = 25
    W_EDUCATION: float = 15
    W_CERTIFICATIONS: float = 10
    W_LOCATION: float = 10

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def match_weights(self) -> dict[str, float]:
        return {
            "skills": self.W_SKILLS,
            "experience": self.W_EXPERIENCE,
            "education": self.W_EDUCATION,
            "certifications": self.W_CERTIFICATIONS,
            "location": self.W_LOCATION,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
