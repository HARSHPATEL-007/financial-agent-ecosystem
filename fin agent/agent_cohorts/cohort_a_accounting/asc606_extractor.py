from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from agent_cohorts.cohort_a_accounting.schemas import ExtractedContract

class ContractParsingAgent:
    def __init__(self, model_name: str = "gpt-4-turbo"):
        self.llm = ChatOpenAI(model=model_name, temperature=0.0)
        self.structured_extractor = self.llm.with_structured_output(ExtractedContract)

    async def parse_contract(self, contract_text: str) -> ExtractedContract:
        """
        Parses complex legal MSAs/SOWs to extract ASC 606 revenue parameters.
        """
        system_prompt = (
            "You are an expert CPA and Revenue Recognition AI. "
            "Analyze the provided contract text. You must extract the Total Contract Value (TCV) "
            "and every distinct Performance Obligation (POB). "
            "For each POB, determine if it is recognized 'Point-in-Time' (e.g., hardware, one-time setup) "
            "or 'Over-Time' (e.g., SaaS subscription, ongoing support). "
            "Critically: extract the Standalone Selling Price (SSP) for each item as stated in the text or standard pricing tables."
        )

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"CONTRACT TEXT:\n{contract_text}")
        ]

        extracted_data: ExtractedContract = await self.structured_extractor.ainvoke(messages)
        return extracted_data