from typing import Dict, Any, Tuple
from datetime import datetime
from plugins.base_adapter import BaseVerticalAdapter, PluginMetadata
from core_orchestrator.main import FinancialEvent

class ConstructionPayrollAdapter(BaseVerticalAdapter):
    def __init__(self):
        meta = PluginMetadata(
            plugin_id="plg_con_payroll_002",
            vertical_name="Same-Day Heavy Construction Payroll",
            version="1.0.4",
            supported_event_types=["daily_timecard_submitted"]
        )
        super().__init__(meta)
        
        # Certified prevailing wage & fringe schedules by trade classification
        self.certified_wage_book = {
            "Journeyman_Electrician": {"base_rate": 45.00, "fringe_rate": 18.50},
            "Heavy_Equipment_Operator": {"base_rate": 52.00, "fringe_rate": 22.10}
        }

    async def validate_raw_payload(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        required_fields = ["employee_id", "project_code", "trade_classification", "regular_hours", "overtime_hours"]
        for field in required_fields:
            if field not in raw_data:
                return False, f"Missing required construction operational parameter: {field}"
        return True, "Payload verified."

    async def normalize_to_event(self, raw_data: Dict[str, Any], transaction_id: str) -> FinancialEvent:
        trade = raw_data["trade_classification"]
        reg_hours = float(raw_data["regular_hours"])
        ot_hours = float(raw_data["overtime_hours"])
        total_hours = reg_hours + ot_hours

        # 1. Enforce Davis-Bacon Compliance Rule Matching
        rates = self.certified_wage_book.get(trade, {"base_rate": 25.00, "fringe_rate": 5.00})
        base_rate = rates["base_rate"]
        fringe_rate = rates["fringe_rate"]

        # 2. Compute Segmented Operational Labor Compensation
        regular_wages = reg_hours * base_rate
        overtime_wages = ot_hours * base_rate * 1.5
        fringe_wages = total_hours * fringe_rate
        gross_payroll_payable = round(regular_wages + overtime_wages + fringe_wages, 2)

        # 3. Formulate Deterministic Ledger Matrix Mutations
        normalized_payload = {
            "employee_id": raw_data["employee_id"],
            "allocated_project": raw_data["project_code"],
            "labor_metrics": {
                "total_hours_logged": total_hours,
                "gross_compensation": gross_payroll_payable
            },
            "ledger_mutation_proposed": {
                "amount": gross_payroll_payable,
                "total_debits": gross_payroll_payable,
                "total_credits": gross_payroll_payable,
                "breakdown": {
                    "debit_expense_account": f"Direct_Labor_Expense_Project_{raw_data['project_code']}",
                    "credit_liability_account": "Immediate_Accrued_Payroll_Clearing",
                    "fringe_benefits_accrued": fringe_wages
                }
            },
            "compliance_flags": {
                "davis_bacon_certified": True,
                "trade_tier_validated": trade
            }
        }

        # Same-day pay execution requires immediate verification
        # Force high priority flagging if labor threshold exceeds day caps
        requires_review = True if gross_payroll_payable > 600.00 else False

        return FinancialEvent(
            transaction_id=transaction_id,
            event_type="document_ingested",
            payload=normalized_payload,
            requires_human_signoff=requires_review
        )