from pydantic import BaseModel, validator

class JournalEntrySchema(BaseModel):
    account_debit: str
    account_credit: str
    amount: float
    memo: str

    @validator("amount")
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Transaction amount must be strictly positive.")
        return v

def post_to_ledger(mutation_data: dict):
    """
    Strictly validates the agent's proposed mutation against the schema 
    before making the actual HTTP request to NetSuite / ERP.
    """
    validated_data = JournalEntrySchema(**mutation_data)
    # execute_http_post_to_erp(validated_data.dict())
    return "SUCCESS: Transaction deterministic validation passed."