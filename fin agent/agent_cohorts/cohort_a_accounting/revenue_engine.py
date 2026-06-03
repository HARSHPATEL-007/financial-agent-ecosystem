from typing import Dict, Any, List
from datetime import timedelta
from agent_cohorts.cohort_a_accounting.schemas import ExtractedContract

class ASC606RevenueEngine:
    def __init__(self):
        pass

    def allocate_transaction_price(self, contract: ExtractedContract) -> List[Dict[str, Any]]:
        """
        ASC 606 Step 4: Allocates the discounted Total Contract Value (TCV) 
        across performance obligations based on their relative Standalone Selling Price (SSP).
        """
        total_ssp = sum(pob.standalone_selling_price for pob in contract.performance_obligations)
        
        if total_ssp == 0:
            raise ValueError("Total Standalone Selling Price cannot be zero.")

        allocated_pobs = []
        for pob in contract.performance_obligations:
            # Calculate the relative percentage of this POB
            relative_ssp_ratio = pob.standalone_selling_price / total_ssp
            
            # Allocate the actual negotiated price (TCV) to this POB
            allocated_price = contract.total_contract_value * relative_ssp_ratio
            
            allocated_pobs.append({
                "obligation_id": pob.obligation_id,
                "description": pob.description,
                "delivery_type": pob.delivery_type,
                "allocated_revenue": round(allocated_price, 2),
                "start_date": pob.start_date,
                "end_date": pob.end_date
            })
            
        return allocated_pobs

    def generate_amortization_schedule(self, allocated_pobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        ASC 606 Step 5: Recognize Revenue when/as obligations are satisfied.
        Generates the actual Debits/Credits schedule for the ERP.
        """
        journal_entries = []

        for pob in allocated_pobs:
            if pob["delivery_type"] == "Point-in-Time":
                # Recognized immediately upon delivery
                journal_entries.append({
                    "date": pob["start_date"].isoformat(),
                    "memo": f"Revenue Rec - {pob['description']}",
                    "debit_account": "Deferred Revenue",
                    "credit_account": "Recognized Revenue",
                    "amount": pob["allocated_revenue"]
                })
            
            elif pob["delivery_type"] == "Over-Time":
                # Straight-line amortization over the contract term
                months = (pob["end_date"].year - pob["start_date"].year) * 12 + (pob["end_date"].month - pob["start_date"].month)
                if months <= 0: months = 1 # Fallback for sub-month contracts
                
                monthly_revenue = round(pob["allocated_revenue"] / months, 2)
                
                for i in range(months):
                    recognition_date = pob["start_date"] + timedelta(days=30*i) # Simplified month-math
                    
                    journal_entries.append({
                        "date": recognition_date.isoformat(),
                        "memo": f"Amortization - {pob['description']} (Month {i+1}/{months})",
                        "debit_account": "Deferred Revenue",
                        "credit_account": "Recognized Revenue",
                        "amount": monthly_revenue
                    })

        return journal_entries

# Initialize Singleton
revenue_engine = ASC606RevenueEngine()