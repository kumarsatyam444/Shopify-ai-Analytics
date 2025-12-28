"""Step 2: Planning - Decide data retrieval strategy"""

import logging

from app.llm.client import LLMClient, LLMError
from app.llm.prompts import SYSTEM_PROMPT, PromptBuilder
from app.models.schemas import IntentAnalysis, IntentType, QueryPlan

logger = logging.getLogger(__name__)


class Planner:
    """Creates execution plan based on detected intent"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def plan(self, question: str, analysis: IntentAnalysis) -> QueryPlan:
        """
        Create execution plan for data retrieval

        Flow:
        1. Use intent to guide table selection
        2. Determine required metrics
        3. Define filters and aggregations
        4. Return structured plan

        Args:
            question: Original question
            analysis: Intent analysis from step 1

        Returns:
            QueryPlan with data retrieval strategy

        Raises:
            PlanningError: On planning failure
        """
        logger.info(f"Planning data retrieval for intent: {analysis.intent.value}")

        try:
            # Step 1: Call LLM to generate plan
            user_prompt = PromptBuilder.planning(
                intent=analysis.intent.value,
                question=question
            )

            response = self.llm.call(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.3
            )

            # Step 2: Parse and validate
            plan = QueryPlan(
                tables=response.get("tables", []),
                metrics=response.get("metrics", []),
                filters=response.get("filters", {}),
                grouping=response.get("grouping"),
                sorting=response.get("sorting"),
                aggregation=response.get("aggregation", {}),
                reasoning=response.get("reasoning", "")
            )

            # Step 3: Validate plan is reasonable
            self._validate_plan(plan, analysis)

            logger.info(f"Plan created: {len(plan.tables)} tables, {len(plan.metrics)} metrics")
            return plan

        except LLMError as e:
            raise PlanningError(f"LLM call failed: {e}")
        except (KeyError, ValueError, TypeError) as e:
            raise PlanningError(f"Failed to parse plan response: {e}")

    def _validate_plan(self, plan: QueryPlan, analysis: IntentAnalysis) -> None:
        """Validate plan makes sense for the intent"""

        # Validate tables are appropriate for intent
        valid_tables_by_intent = {
            IntentType.SALES: {"orders", "order_items", "products"},
            IntentType.INVENTORY: {"inventory_levels", "products", "locations"},
            IntentType.CUSTOMERS: {"customers", "orders"},
            IntentType.PRODUCTS: {"products", "order_items"},
        }

        if analysis.intent in valid_tables_by_intent:
            valid_tables = valid_tables_by_intent[analysis.intent]
            for table in plan.tables:
                if table not in valid_tables:
                    logger.warning(f"Unexpected table '{table}' for intent {analysis.intent.value}")

        # Validate has at least one metric
        if not plan.metrics:
            raise PlanningError("Plan has no metrics")

        # Validate aggregation keys
        if plan.aggregation and not isinstance(plan.aggregation, dict):
            raise PlanningError("Aggregation must be a dictionary")

    def apply_defaults(self, plan: QueryPlan) -> QueryPlan:
        """Apply sensible defaults for missing plan elements"""

        # Default timeframe
        if "created_at" not in plan.filters and "date" not in str(plan.filters):
            plan.filters["created_at"] = {"gte": "LAST_7_DAYS"}

        # Default limit
        if "limit" not in plan.filters:
            plan.filters["limit"] = 100

        return plan


class PlanningError(Exception):
    """Planning failed"""
    pass
