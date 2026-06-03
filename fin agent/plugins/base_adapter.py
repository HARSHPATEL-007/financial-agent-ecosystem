from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
import pydantic
from core_orchestrator.main import FinancialEvent

class PluginMetadata(pydantic.BaseModel):
    plugin_id: str
    vertical_name: str
    version: str
    supported_event_types: list[str]

class BaseVerticalAdapter(ABC):
    def __init__(self, metadata: PluginMetadata):
        self.metadata = metadata

    @abstractmethod
    async def validate_raw_payload(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Validates upstream webhook/API payload signatures and structure."""
        pass

    @abstractmethod
    async def normalize_to_event(self, raw_data: Dict[str, Any], transaction_id: str) -> FinancialEvent:
        """Translates localized vertical structures into the standard system FinancialEvent."""
        pass