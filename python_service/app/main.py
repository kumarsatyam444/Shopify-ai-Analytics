"""FastAPI application - Python AI Service"""

import logging
import os
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, Header, status
from fastapi.responses import JSONResponse

from app.agent.orchestrator import AnalyticsAgent, AnalysisError
from app.llm.client import LLMClient, LLMError
from app.models.schemas import AnalysisRequest, AnalysisResponse, ErrorResponse
from app.shopify.client import ShopifyClient, ShopifyError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Shopify Analytics AI Service",
    description="LLM-powered analytics agent for Shopify stores",
    version="1.0.0"
)

# Initialize dependencies
llm_client = LLMClient(api_key=os.environ.get("OPENAI_API_KEY"))


@app.on_event("startup")
async def startup_event():
    """Validate configuration on startup"""
    logger.info("Starting Shopify Analytics AI Service")

    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set")

    if not os.environ.get("PYTHON_SERVICE_SECRET"):
        raise RuntimeError("PYTHON_SERVICE_SECRET not set")

    logger.info("Configuration validated")


@app.get("/health", tags=["System"])
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "shopify-analytics-ai",
        "timestamp": datetime.utcnow().isoformat()
    }


def verify_auth(authorization: str = Header(None)) -> str:
    """Verify request authorization"""
    expected_token = f"Bearer {os.environ.get('PYTHON_SERVICE_SECRET')}"

    if not authorization or authorization != expected_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization token"
        )

    return "authorized"


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    summary="Analyze business question",
    tags=["Analytics"]
)
async def analyze_question(
    request: AnalysisRequest,
    _: str = Depends(verify_auth)
) -> AnalysisResponse:
    """
    Analyze a natural language business question

    **Request:**
    - `store_id`: Shopify store domain (e.g., "mystore.myshopify.com")
    - `question`: Natural language question (e.g., "What are my top products?")
    - `shopify_token`: Valid Shopify access token

    **Response:**
    - `answer`: Human-friendly explanation
    - `confidence`: Confidence level (low/medium/high)
    - `data`: Query results
    - `metadata`: Execution details and reasoning

    **Example Question:**
    - "How much revenue did I make this week?"
    - "What are my slowest selling products?"
    - "Which customers spent the most?"
    - "What's my inventory turnover rate?"
    """
    logger.info(f"Received analysis request: {request.store_id}")
    logger.debug(f"Question: {request.question}")

    try:
        # Initialize Shopify client
        shopify_client = ShopifyClient(
            shop_domain=request.store_id,
            access_token=request.shopify_token
        )

        # Validate token
        if not shopify_client.validate_token():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Shopify access token"
            )

        # Initialize agent and run analysis
        agent = AnalyticsAgent(llm_client, shopify_client)
        response = agent.analyze(request)

        logger.info(f"Analysis successful: {response.confidence.value} confidence")
        return response

    except ShopifyError as e:
        logger.error(f"Shopify error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Shopify API error: {str(e)}"
        )
    except AnalysisError as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Analysis failed: {str(e)}"
        )
    except LLMError as e:
        logger.error(f"LLM error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM service unavailable"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "code": "HTTP_ERROR",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Catch-all exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "code": "INTERNAL_ERROR",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
