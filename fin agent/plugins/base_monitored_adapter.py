from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
from pydantic import BaseModel, Field

class AdapterMetadata(BaseModel):
    plugin_id: str
    vertical_name: str
    version: str
    supported_event_types: list[str]

class BaseVerticalAdapter(ABC):
    def __init__(self, metadata: AdapterMetadata):
        self.metadata = metadata

    @abstractmethod
    async def validate_raw_payload(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate inbound webhook or API payload structures before processing."""
        pass

    @abstractmethod
    async def normalize_and_calculate(self, raw_data: Dict[str, Any], transaction_id: str) -> Dict[str, Any]:
        """Execute deterministic vertical math and map to standard ledger variables."""
        pass