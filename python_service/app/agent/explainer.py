"""Step 5: Explanation - Convert data to business insights"""

import logging
from typing import Optional

from app.llm.client import LLMClient, LLMError
from app.llm.prompts import SYSTEM_PROMPT, PromptBuilder
from app.models.schemas import AnalysisResponse, ConfidenceLevel, IntentAnalysis

logger = logging.getLogger(__name__)


class Explainer:
    """Converts query results into business-friendly insights"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def explain(
        self,
        question: str,
        results: Optional[dict],
        analysis: IntentAnalysis
    ) -> AnalysisResponse:
        """
        Convert query results to business explanation

        Flow:
        1. Check for empty/error results
        2. LLM converts data to plain English
        3. Extract key insights
        4. Calculate confidence score
        5. Return business-friendly response

        Args:
            question: Original question
            results: Query execution results
            analysis: Intent analysis from step 1

        Returns:
            AnalysisResponse with explanation

        Raises:
            ExplanationError: On explanation failure
        """
        logger.info("Generating business explanation...")

        try:
            # Step 1: Check result validity
            if not results or results.get("is_empty"):
                return self._handle_no_data(question, analysis)

            # Step 2: LLM explanation
            user_prompt = PromptBuilder.explanation(
                question=question,
                results=results
            )

            response = self.llm.call(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.4  # Slightly creative for explanation
            )

            # Step 3: Build response
            answer = AnalysisResponse(
                answer=response.get("answer", "Unable to generate answer"),
                confidence=self._determine_confidence(
                    response.get("confidence", "medium"),
                    analysis
                ),
                data=results.get("data"),
                metadata={
                    "intent": analysis.intent.value,
                    "reasoning": response.get("reasoning", ""),
                    "key_insight": response.get("key_insight", ""),
                    "recommendations": response.get("recommendations", []),
                    "data_quality_notes": response.get("data_quality_notes", ""),
                    "timestamp": str(results.get("timestamp", "")),
                    "data_points_analyzed": len(results.get("data", []))
                }
            )

            logger.info(f"Explanation generated: confidence={answer.confidence.value}")
            return answer

        except LLMError as e:
            raise ExplanationError(f"LLM call failed: {e}")
        except (KeyError, ValueError, TypeError) as e:
            raise ExplanationError(f"Failed to parse explanation response: {e}")

    def _handle_no_data(self, question: str, analysis: IntentAnalysis) -> AnalysisResponse:
        """Handle case where no data is found"""
        logger.warning("Query returned no data")

        suggestions = {
            "sales": "Try extending your time range or removing product filters.",
            "inventory": "Check if products have inventory levels recorded.",
            "customers": "Try a longer time period or remove customer filters.",
            "products": "Ensure products exist in your catalog.",
        }

        suggestion = suggestions.get(analysis.intent.value, "Try adjusting your filters.")

        return AnalysisResponse(
            answer=f"No data found for your question. {suggestion}",
            confidence=ConfidenceLevel.LOW,
            data=[],
            metadata={
                "intent": analysis.intent.value,
                "reasoning": "No results from query",
                "data_quality_notes": "Empty result set",
                "data_points_analyzed": 0
            }
        )

    def _determine_confidence(
        self,
        llm_confidence: str,
        analysis: IntentAnalysis
    ) -> ConfidenceLevel:
        """
        Determine final confidence level

        Combines:
        - LLM's stated confidence
        - Intent detection confidence
        - Data quality
        """
        llm_conf_map = {
            "high": ConfidenceLevel.HIGH,
            "medium": ConfidenceLevel.MEDIUM,
            "low": ConfidenceLevel.LOW,
        }

        base_confidence = llm_conf_map.get(llm_confidence.lower(), ConfidenceLevel.MEDIUM)

        # Reduce confidence if intent was ambiguous
        if analysis.confidence < 0.7:
            if base_confidence == ConfidenceLevel.HIGH:
                return ConfidenceLevel.MEDIUM
            elif base_confidence == ConfidenceLevel.MEDIUM:
                return ConfidenceLevel.LOW

        return base_confidence

    def add_metadata(
        self,
        response: AnalysisResponse,
        query: str,
        execution_time_ms: float
    ) -> AnalysisResponse:
        """Add technical metadata to response"""
        response.metadata.update({
            "query": query,
            "execution_time_ms": int(execution_time_ms)
        })
        return response


class ExplanationError(Exception):
    """Explanation generation failed"""
    pass
