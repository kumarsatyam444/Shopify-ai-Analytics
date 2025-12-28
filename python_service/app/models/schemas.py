"""Pydantic schemas for request/response validation"""

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class IntentType(str, Enum):
    """Classification of business question intent"""
    SALES = "sales"
    INVENTORY = "inventory"
    CUSTOMERS = "customers"
    PRODUCTS = "products"
    UNKNOWN = "unknown"


class ConfidenceLevel(str, Enum):
    """Confidence in the generated answer"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AnalysisRequest(BaseModel):
    """Request payload for analytics analysis"""
    store_id: str = Field(..., description="Shopify store ID or domain")
    question: str = Field(..., min_length=3, max_length=500, description="Natural language question")
    shopify_token: str = Field(..., description="Shopify access token")

    class Config:
        json_schema_extra = {
            "example": {
                "store_id": "example-store.myshopify.com",
                "question": "What are my top 5 products by revenue this week?",
                "shopify_token": "shpat_xxxxxxxxxxxx"
            }
        }


class IntentAnalysis(BaseModel):
    """Output of intent detection step"""
    intent: IntentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    keywords: list[str]
    timeframe: Optional[str] = None
    product_scope: Optional[str] = None
    reasoning: str


class QueryPlan(BaseModel):
    """Output of planning step"""
    tables: list[str]
    metrics: list[str]
    filters: dict[str, Any]
    grouping: Optional[list[str]] = None
    sorting: Optional[dict[str, str]] = None
    aggregation: dict[str, str]
    reasoning: str


class GeneratedQuery(BaseModel):
    """Output of query generation step"""
    query: str
    query_type: str
    is_valid: bool = True
    table_names: list[str]


class ValidationResult(BaseModel):
    """Output of validation step"""
    is_valid: bool
    errors: list[str] = []
    warnings: list[str] = []
    fallback_query: Optional[str] = None


class AnalysisResponse(BaseModel):
    """Final response sent to client"""
    answer: str = Field(..., description="Human-friendly explanation")
    confidence: ConfidenceLevel = Field(..., description="Confidence level")
    data: Optional[dict[str, Any]] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "answer": "Your top product is Widget A with $5,200 in revenue this week, up 15% from last week.",
                "confidence": "high",
                "data": {
                    "products": [
                        {"name": "Widget A", "revenue": 5200, "orders": 42},
                        {"name": "Widget B", "revenue": 3800, "orders": 31}
                    ]
                },
                "metadata": {
                    "query": "...",
                    "execution_time_ms": 1250,
                    "data_points": 50,
                    "reasoning": "Based on...",
                    "intent": "sales"
                }
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    code: str
    details: Optional[str] = None
    timestamp: str
