"""Step 3: Query Generation - Build ShopifyQL query"""

import logging
import re

from app.llm.client import LLMClient, LLMError
from app.llm.prompts import SYSTEM_PROMPT, PromptBuilder
from app.models.schemas import GeneratedQuery, QueryPlan

logger = logging.getLogger(__name__)


class QueryGenerator:
    """Generates ShopifyQL queries from execution plans"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def generate(self, question: str, plan: QueryPlan) -> GeneratedQuery:
        """
        Generate ShopifyQL query from plan

        Flow:
        1. Use LLM to write ShopifyQL based on plan
        2. Extract query from response
        3. Perform basic syntax validation
        4. Return generated query

        Args:
            question: Original question
            plan: Execution plan from step 2

        Returns:
            GeneratedQuery with ShopifyQL statement

        Raises:
            QueryGenerationError: On generation failure
        """
        logger.info("Generating ShopifyQL query...")

        try:
            # Step 1: Call LLM
            user_prompt = PromptBuilder.query_generation(
                tables=plan.tables,
                metrics=plan.metrics,
                filters=plan.filters,
                grouping=plan.grouping or [],
                sorting=plan.sorting or {},
                question=question
            )

            response = self.llm.call(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.2  # Deterministic for SQL
            )

            # Step 2: Extract query
            query_text = response.get("query", "").strip()
            if not query_text:
                raise QueryGenerationError("LLM returned empty query")

            # Step 3: Basic validation
            is_valid, errors = self._validate_syntax(query_text)

            generated = GeneratedQuery(
                query=query_text,
                query_type=response.get("query_type", "SELECT"),
                is_valid=is_valid,
                table_names=response.get("table_names", plan.tables)
            )

            if not is_valid:
                logger.warning(f"Generated query has syntax issues: {errors}")

            logger.info(f"Query generated: {len(query_text)} chars")
            return generated

        except LLMError as e:
            raise QueryGenerationError(f"LLM call failed: {e}")
        except (KeyError, ValueError, TypeError) as e:
            raise QueryGenerationError(f"Failed to parse query response: {e}")

    def _validate_syntax(self, query: str) -> tuple[bool, list[str]]:
        """
        Perform basic syntax validation

        Checks for:
        - Balanced parentheses
        - SELECT/FROM/WHERE structure
        - No obvious SQL injection patterns

        Args:
            query: ShopifyQL query string

        Returns:
            (is_valid, error_list)
        """
        errors = []
        query_upper = query.upper()

        # Check for SELECT and FROM
        if "SELECT" not in query_upper:
            errors.append("Query missing SELECT clause")
        if "FROM" not in query_upper:
            errors.append("Query missing FROM clause")

        # Check parentheses balance
        if query.count("(") != query.count(")"):
            errors.append("Unbalanced parentheses")

        # Check for dangerous patterns (basic SQL injection check)
        dangerous_patterns = [r";\s*DROP", r";\s*DELETE", r"UNION\s+SELECT"]
        for pattern in dangerous_patterns:
            if re.search(pattern, query_upper):
                errors.append(f"Query contains dangerous pattern: {pattern}")

        # Check for required keywords are in right order
        select_pos = query_upper.find("SELECT")
        from_pos = query_upper.find("FROM")
        where_pos = query_upper.find("WHERE")

        if from_pos != -1 and select_pos > from_pos:
            errors.append("SELECT appears after FROM")
        if where_pos != -1 and where_pos < from_pos:
            errors.append("WHERE appears before FROM")

        return len(errors) == 0, errors

    def sanitize_query(self, query: str) -> str:
        """
        Sanitize query for safe execution

        Args:
            query: Raw query string

        Returns:
            Sanitized query
        """
        # Remove leading/trailing whitespace
        query = query.strip()

        # Remove comments
        query = re.sub(r"--.*$", "", query, flags=re.MULTILINE)
        query = re.sub(r"/\*.*?\*/", "", query, flags=re.DOTALL)

        # Normalize whitespace
        query = re.sub(r"\s+", " ", query)

        return query


class QueryGenerationError(Exception):
    """Query generation failed"""
    pass
