"""Agent Orchestrator - 5-Step Pipeline

Coordinates the entire analytics workflow:
1. Intent Detection
2. Planning
3. Query Generation
4. Validation & Execution
5. Explanation & Insights
"""

import logging
import time
from typing import Optional

from app.agent.explainer import Explainer, ExplanationError
from app.agent.intent_detector import IntentDetector, IntentDetectionError
from app.agent.planner import Planner, PlanningError
from app.agent.query_generator import QueryGenerator, QueryGenerationError
from app.agent.query_validator import QueryValidator, ValidationError
from app.llm.client import LLMClient
from app.models.schemas import AnalysisRequest, AnalysisResponse, IntentType
from app.shopify.client import ShopifyClient

logger = logging.getLogger(__name__)


class AnalyticsAgent:
    """Orchestrates the 5-step analytics pipeline"""

    def __init__(self, llm_client: LLMClient, shopify_client: ShopifyClient):
        self.llm = llm_client
        self.shopify = shopify_client

        # Initialize pipeline steps
        self.intent_detector = IntentDetector(llm_client)
        self.planner = Planner(llm_client)
        self.query_generator = QueryGenerator(llm_client)
        self.query_validator = QueryValidator(llm_client, shopify_client)
        self.explainer = Explainer(llm_client)

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        """
        Execute full 5-step pipeline

        Args:
            request: User's question and store info

        Returns:
            Final analysis response

        Raises:
            AnalysisError: On any pipeline step failure
        """
        start_time = time.time()
        logger.info(f"Starting analysis for store: {request.store_id}")
        logger.info(f"Question: {request.question}")

        try:
            # STEP 1: Intent Detection
            analysis = self._step_1_detect_intent(request.question)

            # Check if intent is ambiguous
            if self.intent_detector.is_ambiguous(analysis):
                clarification = self.intent_detector.get_clarification_question(analysis)
                logger.warning(f"Ambiguous intent. Clarification: {clarification}")
                return self._return_clarification(clarification, analysis)

            # STEP 2: Planning
            plan = self._step_2_plan(request.question, analysis)

            # STEP 3: Query Generation
            generated_query = self._step_3_generate_query(request.question, plan)

            # STEP 4: Validation & Execution
            validation, results = self._step_4_validate_and_execute(generated_query)

            # STEP 5: Explanation
            response = self._step_5_explain(
                request.question,
                results,
                analysis
            )

            # Add execution metadata
            execution_time = (time.time() - start_time) * 1000
            response = self.explainer.add_metadata(
                response,
                generated_query.query,
                execution_time
            )

            logger.info(f"Analysis complete in {execution_time:.0f}ms")
            return response

        except (IntentDetectionError, PlanningError, QueryGenerationError, ValidationError, ExplanationError) as e:
            logger.error(f"Pipeline error: {e}")
            raise AnalysisError(f"Analysis failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            raise AnalysisError(f"Unexpected error: {e}")

    def _step_1_detect_intent(self, question: str):
        """STEP 1: Intent Detection"""
        logger.info("STEP 1: Detecting intent...")
        try:
            analysis = self.intent_detector.detect(question)
            logger.info(f"✓ Intent: {analysis.intent.value}, Confidence: {analysis.confidence:.2f}")
            return analysis
        except IntentDetectionError as e:
            logger.error(f"✗ Intent detection failed: {e}")
            raise

    def _step_2_plan(self, question: str, analysis):
        """STEP 2: Planning"""
        logger.info("STEP 2: Planning data retrieval...")
        try:
            plan = self.planner.plan(question, analysis)
            plan = self.planner.apply_defaults(plan)
            logger.info(f"✓ Plan: {len(plan.tables)} tables, {len(plan.metrics)} metrics")
            return plan
        except PlanningError as e:
            logger.error(f"✗ Planning failed: {e}")
            raise

    def _step_3_generate_query(self, question: str, plan):
        """STEP 3: Query Generation"""
        logger.info("STEP 3: Generating ShopifyQL query...")
        try:
            generated_query = self.query_generator.generate(question, plan)
            sanitized = self.query_generator.sanitize_query(generated_query.query)
            logger.info(f"✓ Query generated: {len(sanitized)} chars")
            logger.debug(f"Query: {sanitized[:200]}...")
            return generated_query
        except QueryGenerationError as e:
            logger.error(f"✗ Query generation failed: {e}")
            raise

    def _step_4_validate_and_execute(self, generated_query):
        """STEP 4: Validation & Execution"""
        logger.info("STEP 4: Validating and executing query...")
        try:
            validation, results = self.query_validator.validate_and_execute(generated_query)

            if not validation.is_valid:
                logger.warning(f"Query validation failed: {validation.errors}")

            if results:
                logger.info(f"✓ Query executed, returned {len(results.get('data', []))} rows")
            else:
                logger.warning("✓ Query executed but returned no data")

            return validation, results
        except ValidationError as e:
            logger.error(f"✗ Validation/execution failed: {e}")
            raise

    def _step_5_explain(self, question: str, results: Optional[dict], analysis):
        """STEP 5: Explanation & Insights"""
        logger.info("STEP 5: Generating business explanation...")
        try:
            response = self.explainer.explain(question, results, analysis)
            logger.info(f"✓ Explanation generated: confidence={response.confidence.value}")
            return response
        except ExplanationError as e:
            logger.error(f"✗ Explanation generation failed: {e}")
            raise

    def _return_clarification(self, clarification: Optional[str], analysis) -> AnalysisResponse:
        """Return clarification request to user"""
        return AnalysisResponse(
            answer=f"I need clarification: {clarification or 'Could you provide more details about your question?'}",
            confidence="low",
            metadata={
                "intent": analysis.intent.value,
                "intent_confidence": analysis.confidence,
                "requires_clarification": True
            }
        )


class AnalysisError(Exception):
    """Analysis pipeline failed"""
    pass
