"""Step 4: Validation - Validate and execute query"""

import logging
from typing import Optional

from app.llm.client import LLMClient, LLMError
from app.llm.prompts import SYSTEM_PROMPT, PromptBuilder
from app.models.schemas import GeneratedQuery, ValidationResult
from app.shopify.client import ShopifyClient, ShopifyError

logger = logging.getLogger(__name__)


class QueryValidator:
    """Validates and executes ShopifyQL queries"""

    def __init__(self, llm_client: LLMClient, shopify_client: ShopifyClient):
        self.llm = llm_client
        self.shopify = shopify_client

    def validate_and_execute(
        self,
        generated_query: GeneratedQuery
    ) -> tuple[ValidationResult, Optional[dict]]:
        """
        Validate query and execute against Shopify API

        Flow:
        1. LLM validates syntax and feasibility
        2. If valid, execute against Shopify
        3. If fails, attempt fallback query
        4. Return validation + execution results

        Args:
            generated_query: Generated query to validate

        Returns:
            (ValidationResult, query_results)

        Raises:
            ValidationError: On validation failure
        """
        logger.info("Validating query...")

        try:
            # Step 1: LLM validation
            validation = self._llm_validate(generated_query)

            # Step 2: Execute query
            results = None
            if validation.is_valid:
                try:
                    logger.info("Executing primary query...")
                    results = self.shopify.execute_query(generated_query.query)
                except ShopifyError as e:
                    logger.warning(f"Primary query failed: {e}")
                    validation.errors.append(f"Execution error: {str(e)}")

                    # Step 3: Try fallback
                    if validation.fallback_query:
                        logger.info("Attempting fallback query...")
                        try:
                            results = self.shopify.execute_query(validation.fallback_query)
                            validation.warnings.append("Using fallback query due to primary query failure")
                        except ShopifyError as fallback_error:
                            logger.error(f"Fallback query also failed: {fallback_error}")
                            validation.errors.append(f"Fallback failed: {str(fallback_error)}")

            return validation, results

        except LLMError as e:
            raise ValidationError(f"LLM validation failed: {e}")
        except Exception as e:
            raise ValidationError(f"Unexpected validation error: {e}")

    def _llm_validate(self, generated_query: GeneratedQuery) -> ValidationResult:
        """Ask LLM to validate query syntax"""
        try:
            user_prompt = PromptBuilder.validation(generated_query.query)

            response = self.llm.call(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.1
            )

            validation = ValidationResult(
                is_valid=response.get("is_valid", True),
                errors=response.get("errors", []),
                warnings=response.get("warnings", []),
                fallback_query=response.get("fallback_query"),
            )

            if validation.is_valid:
                logger.info("Query passed LLM validation")
            else:
                logger.warning(f"Query validation failed: {validation.errors}")

            return validation

        except LLMError as e:
            # If LLM validation fails, proceed cautiously
            logger.warning(f"LLM validation unavailable: {e}")
            return ValidationResult(
                is_valid=False,
                errors=[f"LLM validation error: {str(e)}"],
                warnings=["Proceeding without LLM validation"]
            )

    def handle_empty_results(self, results: Optional[dict]) -> dict:
        """Handle case where query returns no data"""
        if not results or not results.get("data"):
            return {
                "data": [],
                "is_empty": True,
                "message": "No data matches your query. Try adjusting your filters or time range."
            }
        return results

    def handle_partial_data(self, results: dict) -> dict:
        """Handle incomplete or limited data"""
        if results.get("truncated"):
            results["warning"] = "Results were truncated. Consider refining your query."

        return results


class ValidationError(Exception):
    """Validation failed"""
    pass
