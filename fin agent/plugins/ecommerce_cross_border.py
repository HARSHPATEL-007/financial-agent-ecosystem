from typing import Dict, Any, Tuple
from datetime import datetime
from plugins.base_adapter import BaseVerticalAdapter, PluginMetadata
from core_orchestrator.main import FinancialEvent
from shared_memory.graph_db_client import financial_graph

class EcommerceCrossBorderAdapter(BaseVerticalAdapter):
    def __init__(self):
        meta = PluginMetadata(
            plugin_id="plg_eco_xborders_001",
            vertical_name="E-commerce Cross-Border Commerce",
            version="1.0.0",
            supported_event_types=["order_settled_multi_currency"]
        )
        super().__init__(meta)
        # Mock exchange rate engine feed (In production, inject Oanda/Fixer API client)
        self.fx_engine = {"EUR": 1.09, "GBP": 1.27, "USD": 1.0}

    async def validate_raw_payload(self, raw_data: Dict[str, Any]) -> Tuple[bool, str]:
        required_fields = ["order_id", "gross_foreign_amount", "foreign_currency", "destination_country"]
        for field in required_fields:
            if field not in raw_data:
                return False, f"Missing required e-commerce metric field: {field}"
        return True, "Payload structurally sound."

    async def normalize_to_event(self, raw_data: Dict[str, Any], transaction_id: str) -> FinancialEvent:
        foreign_curr = raw_data["foreign_currency"]
        foreign_amount = float(raw_data["gross_foreign_amount"])
        dest_country = raw_data["destination_country"]

        # 1. Execute ASC 830 Functional Currency Translation
        fx_rate = self.fx_engine.get(foreign_curr, 1.0)
        base_currency_amount = round(foreign_amount * fx_rate, 2)

        # 2. Extract Cross-Border Tax Rules from Neo4j Graph Context
        # Fetches tax liabilities for destination e-commerce corridors
        graph_context = financial_graph.get_vendor_and_entity_context(
            vendor_name=f"Digital Corridor {dest_country}", 
            corporate_entity_id="ENT_HQ_001"
        )
        
        # Determine tax split (e.g., extract VAT percentage from active tax codes or use fallback)
        vat_rate = 0.20 if dest_country in ["DE", "FR", "GB"] else 0.0
        calculated_vat_provision = round(base_currency_amount * (vat_rate / (1 + vat_rate)), 2)
        net_revenue_allocation = round(base_currency_amount - calculated_vat_provision, 2)

        # 3. Construct Standardized Normalized Event Payload
        normalized_payload = {
            "source_order_id": raw_data["order_id"],
            "original_currency": foreign_curr,
            "original_amount": foreign_amount,
            "fx_conversion_rate": fx_rate,
            "total_amount": base_currency_amount,
            "ledger_mutation_proposed": {
                "amount": base_currency_amount,
                "total_debits": base_currency_amount,
                "total_credits": base_currency_amount,
                "breakdown": {
                    "debit_account": "Accounts_Receivable_Payment_Processor",
                    "credit_revenue_account": "International_SaaS_Product_Revenue",
                    "credit_tax_account": f"VAT_Liability_{dest_country}",
                    "revenue_value": net_revenue_allocation,
                    "tax_value": calculated_vat_provision
                }
            },
            "compliance_flags": {
                "cross_border_corridor": f"USD_TO_{foreign_curr}",
                "tax_jurisdiction_applied": graph_context.get("active_tax_codes", [f"VAT_{dest_country}"])
            }
        }

        return FinancialEvent(
            transaction_id=transaction_id,
            event_type="document_ingested", # Standard type expected downstream
            payload=normalized_payload,
            requires_human_signoff=False
        )