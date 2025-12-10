"""Configuration settings."""

import os
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # API
    api_title: str = "Workflow Orchestration Engine"
    api_description: str = "A flexible workflow orchestration engine with code review example"
    api_version: str = "0.1.0"

    # Execution
    default_max_steps: int = 100
    default_max_iterations: int = 10

    model_config = {"env_file": ".env", "case_sensitive": False}


# Global settings instance
settings = Settings()

