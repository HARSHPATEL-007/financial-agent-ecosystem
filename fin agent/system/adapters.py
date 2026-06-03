from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
from pydantic import BaseModel, Field

class AdapterMetadata(BaseModel):
    plugin_id: str
    vertical_name: str
    supported_events: list[str]

class BaseVerticalAdapter(ABC):
    def __init__(self, metadata: AdapterMetadata):
        self.metadata = metadata

    @abstractmethod
    async def validate_schema(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        pass

    @abstractmethod
    async def normalize(self, raw_data: Dict[str, Any], transaction_id: str) -> Dict[str, Any]:
        pass

class EcommerceCrossBorderAdapter(BaseVerticalAdapter):
    def __init__(self):
        super().__init__(AdapterMetadata(
            plugin_id="plg_eco_v1",
            vertical_name="E-commerce Cross-Border",
            supported_events=["order_settled"]
        ))
        self.fx_rates = {"EUR": 1.09, "GBP": 1.27, "USD": 1.0}

    async def validate_schema(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        required = ["order_id", "gross_foreign_amount", "foreign_currency", "destination_country"]
        if not all(k in raw_data for k in required):
            return False, "Missing core cross-border parameters."
        return True, "Schema validated."

    async def normalize(self, raw_data: Dict[str, Any], transaction_id: str) -> Dict[str, Any]:
        fx_rate = self.fx_rates.get(raw_data["foreign_currency"], 1.0)
        base_amount = round(float(raw_data["gross_foreign_amount"]) * fx_rate, 2)
        
        vat_rate = 0.20 if raw_data["destination_country"] in ["DE", "FR", "GB"] else 0.0
        calculated_vat = round(base_amount * (vat_rate / (1 + vat_rate)), 2)
        net_revenue = round(base_amount - calculated_vat, 2)

        return {
            "transaction_id": transaction_id,
            "vertical": self.metadata.vertical_name,
            "base_amount": base_amount,
            "proposed_ledger_mutation": {
                "debit_account": "Accounts_Receivable_Processor",
                "credit_revenue_account": "International_Product_Revenue",
                "credit_tax_account": f"VAT_Liability_{raw_data['destination_country']}",
                "revenue_allocated": net_revenue,
                "tax_allocated": calculated_vat
            }
        }

class ConstructionPayrollAdapter(BaseVerticalAdapter):
    def __init__(self):
        super().__init__(AdapterMetadata(
            plugin_id="plg_con_v1",
            vertical_name="Construction Payroll",
            supported_events=["timecard_submitted"]
        ))
        self.wage_tables = {"Journeyman_Electrician": {"base_rate": 45.00, "fringe_rate": 18.50}}

    async def validate_schema(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        required = ["employee_id", "project_code", "trade_classification", "regular_hours", "overtime_hours"]
        if not all(k in raw_data for k in required):
            return False, "Missing compliance payroll parameters."
        return True, "Schema validated."

    async def normalize(self, raw_data: Dict[str, Any], transaction_id: str) -> Dict[str, Any]:
        trade = raw_data["trade_classification"]
        reg_h, ot_h = float(raw_data["regular_hours"]), float(raw_data["overtime_hours"])
        rates = self.wage_tables.get(trade, {"base_rate": 25.00, "fringe_rate": 5.00})
        
        gross_wages = (reg_h * rates["base_rate"]) + (ot_h * rates["base_rate"] * 1.5)
        gross_fringes = (reg_h + ot_h) * rates["fringe_rate"]
        total_payable = round(gross_wages + gross_fringes, 2)

        return {
            "transaction_id": transaction_id,
            "vertical": self.metadata.vertical_name,
            "base_amount": total_payable,
            "proposed_ledger_mutation": {
                "debit_expense_account": f"Direct_Labor_Project_{raw_data['project_code']}",
                "credit_liability_account": "Accrued_Payroll_Clearing",
                "fringe_allocation": gross_fringes
            }
        }