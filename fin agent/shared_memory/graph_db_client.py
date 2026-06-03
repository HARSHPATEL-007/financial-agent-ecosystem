import os
from typing import Dict, Any, List
from neo4j import GraphDatabase

class FinancialKnowledgeGraph:
    def __init__(self):
        # In production, these variables are loaded via your vault/env system
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "secure_password")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def get_vendor_and_entity_context(self, vendor_name: str, corporate_entity_id: str) -> Dict[str, Any]:
        """
        GraphRAG Retrieval: Traverses the graph to fetch historical chart-of-accounts 
        mappings, localized tax rules, and compliance restrictions for an entity pair.
        """
        query = """
        MATCH (e:CorporateEntity {id: $entity_id})
        MATCH (v:Vendor) WHERE v.name FREEMATCH $vendor_name OR v.name CONTAINS $vendor_name
        OPTIONAL MATCH (v)-[r:DEFAULT_GL_ACCOUNT]->(c:ChartOfAccounts)
        OPTIONAL MATCH (e)-[:TAX_JURISDICTION]->(t:TaxCode)
        RETURN 
            e.name AS entity_name,
            e.sox_threshold AS sox_threshold,
            v.name AS verified_vendor_name,
            v.status AS vendor_status,
            c.account_code AS default_gl_code,
            c.account_name AS default_gl_name,
            collect(t.jurisdiction_code) AS active_tax_codes
        """
        
        with self.driver.session() as session:
            result = session.run(query, entity_id=corporate_entity_id, vendor_name=vendor_name)
            record = result.single()
            
            if not record:
                return {
                    "graph_context_found": False,
                    "default_gl_code": "6000-Unclassified",
                    "sox_threshold": 5000.00,
                    "active_tax_codes": []
                }
                
            return {
                "graph_context_found": True,
                "entity_name": record["entity_name"],
                "sox_threshold": record["sox_threshold"] or 5000.00,
                "verified_vendor_name": record["verified_vendor_name"],
                "vendor_status": record["vendor_status"],
                "default_gl_code": record["default_gl_code"],
                "default_gl_name": record["default_gl_name"],
                "active_tax_codes": record["active_tax_codes"]
            }

# Initialize global singleton for microservices
financial_graph = FinancialKnowledgeGraph()