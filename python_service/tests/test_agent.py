"""Integration tests for analytics agent pipeline"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from app.agent.orchestrator import AnalyticsAgent, AnalysisError
from app.agent.intent_detector import IntentDetector
from app.agent.planner import Planner
from app.agent.query_generator import QueryGenerator
from app.agent.query_validator import QueryValidator
from app.agent.explainer import Explainer
from app.models.schemas import (
    AnalysisRequest,
    IntentType,
    ConfidenceLevel,
    IntentAnalysis,
    QueryPlan,
    GeneratedQuery,
    ValidationResult
)
from app.llm.client import LLMClient, LLMError
from app.shopify.client import ShopifyClient, ShopifyError


class TestIntentDetector:
    """Test intent detection step"""

    def test_detect_sales_intent(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "intent": "sales",
            "confidence": 0.95,
            "keywords": ["revenue", "products"],
            "timeframe": "last_7_days",
            "product_scope": None,
            "reasoning": "User asking about product revenue"
        }

        detector = IntentDetector(mock_llm)
        analysis = detector.detect("Top 5 products by revenue?")

        assert analysis.intent == IntentType.SALES
        assert analysis.confidence == 0.95
        assert "revenue" in analysis.keywords

    def test_detect_ambiguous_intent(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "intent": "unknown",
            "confidence": 0.3,
            "keywords": [],
            "timeframe": None,
            "product_scope": None,
            "reasoning": "Unclear what user wants"
        }

        detector = IntentDetector(mock_llm)
        analysis = detector.detect("Tell me something?")

        assert analysis.intent == IntentType.UNKNOWN
        assert detector.is_ambiguous(analysis)
        assert detector.get_clarification_question(analysis) is not None

    def test_inventory_intent(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "intent": "inventory",
            "confidence": 0.88,
            "keywords": ["stock", "inventory"],
            "timeframe": "current",
            "product_scope": "low_stock",
            "reasoning": "User asking about inventory"
        }

        detector = IntentDetector(mock_llm)
        analysis = detector.detect("What items are low on stock?")

        assert analysis.intent == IntentType.INVENTORY
        assert analysis.product_scope == "low_stock"


class TestPlanner:
    """Test planning step"""

    def test_plan_for_sales_intent(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "tables": ["orders", "order_items"],
            "metrics": ["revenue", "order_count"],
            "filters": {"created_at": {"gte": "LAST_7_DAYS"}},
            "grouping": ["product_id"],
            "sorting": {"revenue": "DESC"},
            "aggregation": {"revenue": "SUM(price * quantity)"},
            "reasoning": "Need order and item data"
        }

        planner = Planner(mock_llm)
        analysis = IntentAnalysis(
            intent=IntentType.SALES,
            confidence=0.95,
            keywords=["revenue"],
            reasoning="Sales question"
        )

        plan = planner.plan("Top products?", analysis)

        assert "orders" in plan.tables
        assert "revenue" in plan.metrics
        assert plan.grouping == ["product_id"]

    def test_plan_with_defaults(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "tables": ["products"],
            "metrics": ["count"],
            "filters": {},
            "grouping": None,
            "sorting": None,
            "aggregation": {},
            "reasoning": ""
        }

        planner = Planner(mock_llm)
        analysis = IntentAnalysis(
            intent=IntentType.PRODUCTS,
            confidence=0.8,
            keywords=[],
            reasoning=""
        )

        plan = planner.plan("List products", analysis)
        plan = planner.apply_defaults(plan)

        # Defaults should be applied
        assert "created_at" in plan.filters or "limit" in plan.filters


class TestQueryGenerator:
    """Test query generation step"""

    def test_generate_valid_query(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "query": "SELECT product_title, SUM(revenue) FROM order_items GROUP BY product_title ORDER BY revenue DESC",
            "query_type": "SELECT",
            "is_valid": True,
            "table_names": ["order_items"],
            "reasoning": "Basic SELECT with GROUP BY"
        }

        generator = QueryGenerator(mock_llm)
        plan = QueryPlan(
            tables=["order_items"],
            metrics=["revenue"],
            filters={},
            aggregation={"revenue": "SUM(price * qty)"},
            reasoning=""
        )

        query = generator.generate("Top products?", plan)

        assert "SELECT" in query.query
        assert query.is_valid == True

    def test_validate_query_syntax(self):
        generator = QueryGenerator(Mock())

        # Valid query
        valid = "SELECT * FROM orders WHERE created_at > '2024-01-01'"
        is_valid, errors = generator._validate_syntax(valid)
        assert is_valid == True
        assert len(errors) == 0

        # Invalid query - missing FROM
        invalid = "SELECT * WHERE created_at > '2024-01-01'"
        is_valid, errors = generator._validate_syntax(invalid)
        assert is_valid == False
        assert any("FROM" in e for e in errors)

        # Dangerous query
        dangerous = "SELECT * FROM orders; DROP TABLE users;"
        is_valid, errors = generator._validate_syntax(dangerous)
        assert is_valid == False
        assert any("DROP" in e for e in errors)


class TestQueryValidator:
    """Test validation and execution step"""

    def test_validate_and_execute_success(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "fallback_query": None
        }

        mock_shopify = Mock(spec=ShopifyClient)
        mock_shopify.execute_query.return_value = {
            "data": [
                {"product": "Widget A", "revenue": 5200}
            ]
        }

        validator = QueryValidator(mock_llm, mock_shopify)
        query = GeneratedQuery(
            query="SELECT product, SUM(revenue) FROM order_items",
            query_type="SELECT",
            is_valid=True,
            table_names=["order_items"]
        )

        validation, results = validator.validate_and_execute(query)

        assert validation.is_valid == True
        assert results is not None
        assert len(results["data"]) > 0

    def test_fallback_on_query_failure(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "fallback_query": "SELECT * FROM products LIMIT 10"
        }

        mock_shopify = Mock(spec=ShopifyClient)
        # First call fails, second succeeds
        mock_shopify.execute_query.side_effect = [
            ShopifyError("Invalid query"),
            {"data": [{"name": "Product"}]}
        ]

        validator = QueryValidator(mock_llm, mock_shopify)
        query = GeneratedQuery(
            query="SELECT invalid syntax",
            query_type="SELECT",
            is_valid=False,
            table_names=[]
        )

        validation, results = validator.validate_and_execute(query)

        # Should have fallback warning
        assert any("fallback" in w.lower() for w in validation.warnings)
        assert results is not None


class TestExplainer:
    """Test explanation generation"""

    def test_explain_with_data(self):
        mock_llm = Mock(spec=LLMClient)
        mock_llm.call.return_value = {
            "answer": "Your top product is Widget A with $5,200 revenue this week.",
            "confidence": "high",
            "key_insight": "Widget A is your best performer",
            "recommendations": ["Increase stock", "Market Widget A"],
            "data_quality_notes": "Based on 42 orders"
        }

        explainer = Explainer(mock_llm)
        analysis = IntentAnalysis(
            intent=IntentType.SALES,
            confidence=0.95,
            keywords=[],
            reasoning=""
        )
        results = {
            "data": [{"product": "Widget A", "revenue": 5200}]
        }

        response = explainer.explain("Top products?", results, analysis)

        assert response.answer is not None
        assert response.confidence in [ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM, ConfidenceLevel.LOW]
        assert response.metadata["intent"] == "sales"

    def test_explain_no_data(self):
        mock_llm = Mock(spec=LLMClient)

        explainer = Explainer(mock_llm)
        analysis = IntentAnalysis(
            intent=IntentType.SALES,
            confidence=0.95,
            keywords=[],
            reasoning=""
        )

        response = explainer.explain("Top products?", None, analysis)

        assert "No data found" in response.answer
        assert response.confidence == ConfidenceLevel.LOW
        assert response.metadata["data_points_analyzed"] == 0


class TestFullPipeline:
    """Test complete 5-step pipeline"""

    @pytest.mark.asyncio
    async def test_complete_analysis_flow(self):
        # Mock all components
        mock_llm = Mock(spec=LLMClient)
        mock_shopify = Mock(spec=ShopifyClient)

        # Step 1: Intent detection
        mock_llm.call.side_effect = [
            {  # Intent
                "intent": "sales",
                "confidence": 0.95,
                "keywords": ["revenue"],
                "timeframe": "last_7_days",
                "product_scope": None,
                "reasoning": "Sales question"
            },
            {  # Planning
                "tables": ["orders"],
                "metrics": ["revenue"],
                "filters": {},
                "grouping": None,
                "sorting": None,
                "aggregation": {},
                "reasoning": ""
            },
            {  # Query generation
                "query": "SELECT product, SUM(revenue) FROM orders",
                "query_type": "SELECT",
                "is_valid": True,
                "table_names": ["orders"],
                "reasoning": ""
            },
            {  # Validation
                "is_valid": True,
                "errors": [],
                "warnings": [],
                "fallback_query": None
            },
            {  # Explanation
                "answer": "Top product is Widget A with $5,200 revenue",
                "confidence": "high",
                "key_insight": "Widget A leads",
                "recommendations": [],
                "data_quality_notes": ""
            }
        ]

        mock_shopify.execute_query.return_value = {
            "data": [{"product": "Widget A", "revenue": 5200}]
        }

        # Run pipeline
        agent = AnalyticsAgent(mock_llm, mock_shopify)
        request = AnalysisRequest(
            store_id="test.myshopify.com",
            question="Top products by revenue?",
            shopify_token="token123"
        )

        response = agent.analyze(request)

        # Verify response
        assert response.answer is not None
        assert response.confidence is not None
        assert response.metadata["intent"] == "sales"


if __name__ == "__main__":
    pytest.main([__file__])
