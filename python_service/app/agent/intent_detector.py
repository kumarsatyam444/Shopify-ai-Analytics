"""Step 1: Intent Detection - Classify user's business question"""

import logging
from typing import Optional

from app.llm.client import LLMClient, LLMError
from app.llm.prompts import SYSTEM_PROMPT, PromptBuilder
from app.models.schemas import IntentAnalysis, IntentType

logger = logging.getLogger(__name__)


class IntentDetector:
    """Detects intent and context from natural language questions"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def detect(self, question: str) -> IntentAnalysis:
        """
        Detect intent from question using LLM

        Flow:
        1. Send question to LLM with intent classification prompt
        2. Parse structured output
        3. Validate confidence threshold
        4. Return intent analysis

        Args:
            question: Natural language question

        Returns:
            IntentAnalysis with classified intent

        Raises:
            IntentDetectionError: On classification failure
        """
        logger.info(f"Detecting intent for question: {question[:50]}...")

        try:
            # Step 1: Call LLM
            user_prompt = PromptBuilder.intent_detection(question)

            response = self.llm.call(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.2  # Low randomness for classification
            )

            # Step 2: Parse and validate
            intent_str = response.get("intent", "unknown").lower()
            confidence = float(response.get("confidence", 0.0))

            # Ensure valid intent
            try:
                intent = IntentType(intent_str)
            except ValueError:
                intent = IntentType.UNKNOWN
                logger.warning(f"Unknown intent returned: {intent_str}")

            # Build analysis
            analysis = IntentAnalysis(
                intent=intent,
                confidence=confidence,
                keywords=response.get("keywords", []),
                timeframe=response.get("timeframe"),
                product_scope=response.get("product_scope"),
                reasoning=response.get("reasoning", "")
            )

            logger.info(f"Intent detected: {analysis.intent.value} (confidence: {confidence:.2f})")
            return analysis

        except LLMError as e:
            raise IntentDetectionError(f"LLM call failed: {e}")
        except (KeyError, ValueError, TypeError) as e:
            raise IntentDetectionError(f"Failed to parse intent response: {e}")

    def is_ambiguous(self, analysis: IntentAnalysis) -> bool:
        """Check if intent is ambiguous"""
        return (
            analysis.intent == IntentType.UNKNOWN or
            analysis.confidence < 0.6
        )

    def get_clarification_question(self, analysis: IntentAnalysis) -> str:
        """Generate clarification question if needed"""
        if analysis.intent == IntentType.UNKNOWN:
            return "Could you clarify what metrics you're interested in? (e.g., sales, inventory, customers, products)"

        if not analysis.timeframe:
            return "What time period should I analyze? (e.g., last 7 days, this month, last quarter)"

        return None


class IntentDetectionError(Exception):
    """Intent detection failed"""
    pass
