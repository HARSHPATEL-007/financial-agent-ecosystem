import uuid
import json
from typing import Dict, Any
from agent_cohorts.cohort_d_ingestion.vision_extractor import IntelligentDocumentProcessor
from core_orchestrator.main import publish_event, FinancialEvent

class DocumentIngestionPipeline:
    def __init__(self):
        self.idp_agent = IntelligentDocumentProcessor()
        self.MIN_CONFIDENCE_THRESHOLD = 0.90

    async def process_document_to_mesh(self, file_path: str, source_system: str = "email_inbox") -> Dict[str, Any]:
        """
        End-to-end flow: Ingest -> Extract -> Validate -> Publish to Event Mesh
        """
        try:
            # 1. Convert to Base64 (Assuming PDF to Image conversion happens before this step if needed)
            base64_img = self.idp_agent.encode_image(file_path)

            # 2. Extract Data via Multimodal Agent
            extracted_json = await self.idp_agent.extract_financial_data(base64_img)

            # 3. Quality Control / Guardrail Routing
            requires_human = False
            if extracted_json.confidence_score < self.MIN_CONFIDENCE_THRESHOLD:
                print(f"[WARNING] Low confidence extraction ({extracted_json.confidence_score}). Flagging for HITL.")
                requires_human = True

            # 4. Construct the Standardized Financial Event
            transaction_id = f"txn_doc_{uuid.uuid4().hex[:8]}"
            event_payload = extracted_json.dict()
            event_payload["source_document"] = file_path
            event_payload["ingestion_source"] = source_system

            event = FinancialEvent(
                transaction_id=transaction_id,
                event_type="document_ingested",
                payload=event_payload,
                requires_human_signoff=requires_human
            )

            # 5. Publish to the FastAPI / Kafka Event Router we built previously
            # In a real microservice, this would be an HTTP POST to the router endpoint
            # For monolithic execution, we call the async function directly:
            await publish_event(event, background_tasks=None) 

            return {
                "status": "SUCCESS",
                "transaction_id": transaction_id,
                "vendor_identified": extracted_json.vendor_name,
                "routed_to_human": requires_human
            }

        except Exception as e:
            # Catch parsing failures and route to exception queue
            print(f"[ERROR] Document Parsing Pipeline Failed: {str(e)}")
            return {"status": "FAILED", "error": str(e)}