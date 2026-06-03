from typing import Dict, Any, Tuple
from plugins.base_monitored_adapter import BaseVerticalAdapter, AdapterMetadata

class ConstructionPayrollAdapter(BaseVerticalAdapter):
    def __init__(self):
        meta = AdapterMetadata(
            plugin_id="plg_con_payroll_002",
            vertical_name="Same-Day Heavy Construction Payroll",
            version="1.0.4",
            supported_event_types=["daily_timecard_submitted"]
        )
        super().__init__(meta)
        self.wage_book = {
            "Journeyman_Electrician": {"base_rate": 45.00, "fringe_rate": 18.50}
        }

    async def validate_raw_payload(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        required = ["employee_id", "project_code", "trade_classification", "regular_hours", "overtime_hours"]
        if not all(k in raw_data for k in required):
            return False, "Missing certified payroll parameters."
        return True, "Valid structural payload."

    async def normalize_and_calculate(self, raw_data: Dict[str, Any], transaction_id: str) -> Dict[str, Any]:
        trade = raw_data["trade_classification"]
        reg_h = float(raw_data["regular_hours"])
        ot_h = float(raw_data["overtime_hours"])
        
        rates = self.wage_book.get(trade, {"base_rate": 25.00, "fringe_rate": 5.00})
        
        gross_wages = (reg_h * rates["base_rate"]) + (ot_h * rates["base_rate"] * 1.5)
        gross_fringes = (reg_h + ot_h) * rates["fringe_rate"]
        total_payable = round(gross_wages + gross_fringes, 2)

        return {
            "transaction_id": transaction_id,
            "vertical": self.metadata.vertical_name,
            "total_amount": total_payable,
            "ledger_mutation_proposed": {
                "debit_expense_account": f"Direct_Labor_Expense_Project_{raw_data['project_code']}",
                "credit_liability_account": "Immediate_Accrued_Payroll_Clearing",
                "fringe_allocation": gross_fringes
            }
        }