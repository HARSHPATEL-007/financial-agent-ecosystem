from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date

class LineItem(BaseModel):
    description: str = Field(..., description="The exact item or service description")
    quantity: float = Field(..., description="Quantity of the item. Default to 1 if not specified.")
    unit_price: float = Field(..., description="Price per individual unit")
    total_price: float = Field(..., description="quantity multiplied by unit_price")

class ExtractedInvoiceData(BaseModel):
    vendor_name: str = Field(..., description="The legal name of the vendor/merchant")
    invoice_number: Optional[str] = Field(None, description="The unique invoice or receipt number")
    date_issued: date = Field(..., description="The date the invoice was issued (YYYY-MM-DD)")
    subtotal: float = Field(..., description="Total before taxes and shipping")
    tax_amount: float = Field(0.0, description="Total tax applied")
    shipping_amount: float = Field(0.0, description="Any shipping or freight costs")
    total_amount: float = Field(..., description="The final amount billed")
    currency: str = Field(default="USD", description="The 3-letter currency code (e.g., USD, EUR)")
    line_items: List[LineItem] = Field(..., description="List of all purchased items")
    confidence_score: float = Field(..., description="Self-assessed confidence of extraction (0.0 to 1.0)")