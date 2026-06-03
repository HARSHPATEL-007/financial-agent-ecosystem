from typing import Dict, Any, Tuple
from plugins.base_monitored_adapter import BaseVerticalAdapter, AdapterMetadata

class EcommerceCrossBorderAdapter(BaseVerticalAdapter):
    def __init__(self):
        meta = AdapterMetadata(
            plugin_id="plg_eco_xborders_001",
            vertical_name="E-commerce Cross-Border Commerce",
            version="1.0.0",
            supported_event_types=["order_settled_multi_currency"]
        )
        super().__init__(meta)
        self.fx_engine = {"EUR": 1.09, "GBP": 1.27, "USD": 1.0}

    async def validate_raw_payload(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        required = ["order_id", "gross_foreign_amount", "foreign_currency", "destination_country"]
        if not all(k in raw_data for k in required):
            return False, "Missing core cross-border parameters."
        return True, "Valid structural payload."

    async def normalize_and_calculate(self, raw_data: Dict[str, Any], transaction_id: str) -> Dict[str, Any]:
        foreign_curr = raw_data["foreign_currency"]
        foreign_amount = float(raw_data["gross_foreign_amount"])
        dest_country = raw_data["destination_country"]

        fx_rate = self.fx_engine.get(foreign_curr, 1.0)
        base_amount = round(foreign_amount * fx_rate, 2)
        
        vat_rate = 0.20 if dest_country in ["DE", "FR", "GB"] else 0.0
        calculated_vat = round(base_amount * (vat_rate / (1 + vat_rate)), 2)
        net_revenue = round(base_amount - calculated_vat, 2)

        return {
            "transaction_id": transaction_id,
            "vertical": self.metadata.vertical_name,
            "total_amount": base_amount,
            "ledger_mutation_proposed": {
                "debit_account": "Accounts_Receivable_Payment_Processor",
                "credit_revenue_account": "International_Product_Revenue",
                "credit_tax_account": f"VAT_Liability_{dest_country}",
                "revenue_value": net_revenue,
                "tax_value": calculated_vat
            }
        }