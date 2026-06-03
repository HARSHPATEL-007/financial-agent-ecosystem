from agent_cohorts.cohort_a_accounting.asc606_extractor import ContractParsingAgent
from agent_cohorts.cohort_a_accounting.revenue_engine import revenue_engine
from tools.erp_api_schemas import post_to_ledger

async def process_revenue_recognition(raw_contract_text: str):
    """
    End-to-End ASC 606 Pipeline.
    """
    # 1. Semantic Extraction (LLM)
    extractor = ContractParsingAgent()
    extracted_contract = await extractor.parse_contract(raw_contract_text)
    
    # 2. Deterministic Price Allocation (Python Math)
    allocated_obligations = revenue_engine.allocate_transaction_price(extracted_contract)
    
    # 3. Schedule Generation (Python Logic)
    revenue_schedule = revenue_engine.generate_amortization_schedule(allocated_obligations)
    
    # 4. Post Initial Invoice & Deferred Revenue to ERP (Simulated)
    # Dr. Accounts Receivable | Cr. Deferred Revenue
    initial_booking = {
        "account_debit": "Accounts Receivable",
        "account_credit": "Deferred Revenue",
        "amount": extracted_contract.total_contract_value,
        "memo": f"Initial Contract Booking - {extracted_contract.customer_name}"
    }
    
    # Push through our deterministic validation guardrails before hitting ERP
    post_to_ledger(initial_booking)
    
    return {
        "status": "SUCCESS",
        "customer": extracted_contract.customer_name,
        "total_value": extracted_contract.total_contract_value,
        "scheduled_entries": len(revenue_schedule),
        "audit_trail": allocated_obligations
    }