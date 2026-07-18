"""LandingAI Agentic Document Extraction (ADE) client.

Real ADE flow, verified live against api.va.landing.ai:
  1. POST /v1/ade/parse   (Bearer, file field `document`) -> {markdown, chunks, splits}
  2. POST /v1/ade/extract (Bearer, `markdown` + `schema`)  -> {extraction: {...}}

We parse the file once, then run schema-based extraction to pull the
fields each document type needs.
"""

import json
from typing import Any

import httpx

from app.config import get_settings
from app.models.enums import DocType

# The fields we ask ADE to extract, per document type.
SCHEMAS: dict[DocType, dict[str, Any]] = {
    DocType.POLICY: {
        "type": "object",
        "properties": {
            "policy_number": {"type": "string", "description": "The policy number"},
            "provider_name": {"type": "string", "description": "Insurance company name"},
            "provider_phone": {"type": "string", "description": "Insurer contact phone number"},
            "coverage_details": {"type": "string", "description": "Summary of what is covered"},
        },
    },
    DocType.BILL: {
        "type": "object",
        "properties": {
            "total_amount": {"type": "string", "description": "Total amount due"},
            "date": {"type": "string", "description": "Invoice or service date"},
            "line_items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "description": {"type": "string"},
                        "amount": {"type": "string"},
                    },
                },
            },
        },
    },
}
SCHEMAS[DocType.RECEIPT] = SCHEMAS[DocType.BILL]


class LandingAIService:
    """Client for the ADE parse + extract endpoints."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.landingai_api_key
        self.base_url = (base_url or settings.landingai_base_url).rstrip("/")

    def analyze_document(self, doc_type: DocType, filename: str, data: bytes) -> dict[str, Any]:
        """Parses a file then extracts typed fields; returns fields + markdown.

        Raises httpx.HTTPStatusError on any non-2xx ADE response.
        """
        markdown = self.parse(filename, data)
        schema = SCHEMAS.get(doc_type)
        fields = self.extract(markdown, schema) if schema else {}
        return {**fields, "markdown": markdown}

    def parse(self, filename: str, data: bytes) -> str:
        """Runs ADE parse and returns the document's markdown."""
        resp = httpx.post(
            f"{self.base_url}/v1/ade/parse",
            headers=self._headers,
            files={"document": (filename, data)},
            data={"model": "dpt-2-latest"},
            timeout=120.0,
        )
        resp.raise_for_status()
        return resp.json().get("markdown", "")

    def extract(self, markdown: str, schema: dict[str, Any]) -> dict[str, Any]:
        """Runs ADE schema extraction over parsed markdown; returns fields."""
        resp = httpx.post(
            f"{self.base_url}/v1/ade/extract",
            headers=self._headers,
            data={"markdown": markdown, "schema": json.dumps(schema)},
            timeout=120.0,
        )
        resp.raise_for_status()
        return resp.json().get("extraction", {}) or {}

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}


def get_landingai() -> LandingAIService:
    """FastAPI dependency returning a LandingAIService."""
    return LandingAIService()
