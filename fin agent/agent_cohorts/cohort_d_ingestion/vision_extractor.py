import base64
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from agent_cohorts.cohort_d_ingestion.schemas import ExtractedInvoiceData

class IntelligentDocumentProcessor:
    def __init__(self, model_name: str = "gpt-4o"):
        # Initialize the multimodal model with strict schema enforcement
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.0)
        self.structured_extractor = self.llm.with_structured_output(ExtractedInvoiceData)

    def encode_image(self, image_path: str) -> str:
        """Helper to convert local images/PDF pages to base64 for the vision model."""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    async def extract_financial_data(self, base64_image: str) -> ExtractedInvoiceData:
        """
        Passes the image to the VLM with system instructions to extract 
        data strictly matching the ExtractedInvoiceData schema.
        """
        prompt_instructions = (
            "You are a pixel-perfect financial OCR extraction agent. "
            "Analyze this document and extract all billing fields into the required schema. "
            "If a field like 'tax' or 'shipping' is missing, default to 0.0. "
            "Infer the 3-letter currency code from symbols (e.g., $ = USD, € = EUR). "
            "Calculate your own confidence score. If the document is heavily distorted, lower the score."
        )

        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt_instructions},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                },
            ]
        )

        # The model natively returns our validated Pydantic object
        extracted_data: ExtractedInvoiceData = await self.structured_extractor.ainvoke([message])
        return extracted_data