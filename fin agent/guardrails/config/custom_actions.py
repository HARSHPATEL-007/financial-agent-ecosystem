from nemoguardrails.actions import action

@action(name="verify_transaction_limit")
async def verify_transaction_limit(amount: float) -> bool:
    """
    Called automatically by the Colang flow when a transaction intent is detected.
    Enforces the $10,000 autonomous execution limit.
    """
    try:
        # Extract numeric value if passed as a string
        clean_amount = float(str(amount).replace('$', '').replace(',', ''))
        MAX_AUTONOMOUS_LIMIT = 10000.00
        
        if clean_amount > MAX_AUTONOMOUS_LIMIT:
            return False
        return True
    except (ValueError, TypeError):
        # Fail closed: If we cannot parse the amount, block the transaction.
        return False