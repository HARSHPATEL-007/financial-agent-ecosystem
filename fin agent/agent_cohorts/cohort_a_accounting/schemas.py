from pydantic import BaseModel, Field
from typing import List
from datetime import date

class PerformanceObligation(BaseModel):
    obligation_id: str = Field(..., description="Unique ID for this line item")
    description: str = Field(..., description="What is being delivered (e.g., SaaS Subscription, Setup Fee)")
    delivery_type: str = Field(..., description="Must be either 'Point-in-Time' or 'Over-Time'")
    standalone_selling_price: float = Field(..., description="The standard retail price if sold separately (SSP)")
    start_date: date = Field(..., description="When delivery or subscription begins")
    end_date: date = Field(None, description="When the subscription ends (Null for Point-in-Time)")

class ExtractedContract(BaseModel):
    customer_name: str = Field(..., description="Legal name of the customer")
    total_contract_value: float = Field(..., description="The total transaction price negotiated (TCV)")
    currency: str = Field(default="USD")
    performance_obligations: List[PerformanceObligation] = Field(..., description="List of all deliverables")