import abc

from pydantic_settings import BaseSettings

from clara_ai.datamodels.pydantic.config import settings_config


class BaseClaraAiConfig(BaseSettings, abc.ABC):
    """Base class for all Clara AI configuration models."""
    
    model_config = settings_config
