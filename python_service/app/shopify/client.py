"""Shopify GraphQL Client for ShopifyQL execution"""

import logging
import hashlib
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class ShopifyClient:
    """GraphQL client for Shopify Admin API"""

    def __init__(self, shop_domain: str, access_token: str, api_version: str = "2024-01"):
        self.shop_domain = shop_domain.replace("https://", "").replace("http://", "").rstrip("/")
        self.access_token = access_token
        self.api_version = api_version
        self.base_url = f"https://{self.shop_domain}/admin/api/{api_version}"

    def execute_query(self, shopifyql_query: str, timeout: int = 30) -> dict:
        """
        Execute ShopifyQL query against Shopify API

        Args:
            shopifyql_query: ShopifyQL SELECT statement
            timeout: Request timeout in seconds

        Returns:
            Query results dictionary

        Raises:
            ShopifyError: On API or query errors
        """
        logger.debug(f"Executing ShopifyQL query")

        try:
            # Validate query
            if not shopifyql_query.upper().strip().startswith("SELECT"):
                raise ShopifyError("Only SELECT queries are supported")

            # Execute against Shopify
            headers = self._build_headers()
            payload = {"query": shopifyql_query}

            with httpx.Client(timeout=timeout) as client:
                response = client.post(
                    f"{self.base_url}/graphql.json",
                    json=payload,
                    headers=headers
                )

            # Handle response
            if response.status_code == 401:
                raise ShopifyAuthError("Invalid access token")
            elif response.status_code == 429:
                raise ShopifyRateLimitError("API rate limit exceeded")
            elif response.status_code >= 500:
                raise ShopifyError(f"Shopify API error: {response.status_code}")
            elif response.status_code != 200:
                raise ShopifyError(f"HTTP {response.status_code}: {response.text}")

            # Parse response
            data = response.json()

            # Check for GraphQL errors
            if "errors" in data:
                errors = data.get("errors", [])
                error_msg = ", ".join([str(e) for e in errors])
                raise ShopifyQueryError(f"GraphQL error: {error_msg}")

            # Extract results
            result = data.get("data", {})
            logger.info(f"Query executed successfully")

            return self._format_results(result)

        except httpx.TimeoutException:
            raise ShopifyTimeoutError(f"Query timeout after {timeout}s")
        except httpx.RequestError as e:
            raise ShopifyError(f"Network error: {e}")

    def get_shop_info(self) -> dict:
        """Get basic shop information"""
        query = """
        {
          shop {
            name
            url
            myshopifyDomain
            email
          }
        }
        """
        return self.execute_query(query)

    def validate_token(self) -> bool:
        """Check if access token is valid"""
        try:
            self.get_shop_info()
            return True
        except ShopifyAuthError:
            return False
        except Exception as e:
            logger.warning(f"Token validation error: {e}")
            return False

    def _build_headers(self) -> dict:
        """Build request headers"""
        return {
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": self.access_token,
            "User-Agent": "ShopifyAnalyticsAgent/1.0"
        }

    def _format_results(self, data: dict) -> dict:
        """Format GraphQL results for agent"""
        # Extract data from standard GraphQL response structure
        formatted = {
            "data": [],
            "timestamp": str(__import__('datetime').datetime.utcnow().isoformat()),
        }

        # Navigate through nested response
        if isinstance(data, dict):
            # Find the first non-null value that looks like data
            for key, value in data.items():
                if isinstance(value, dict):
                    # Check for edges/nodes pattern (typical GraphQL)
                    if "edges" in value:
                        formatted["data"] = [edge.get("node", {}) for edge in value["edges"]]
                        break
                    # Check for direct list
                    elif isinstance(value, list):
                        formatted["data"] = value
                        break
                    # Check for nested results
                    elif key in ["orders", "products", "customers"]:
                        formatted["data"] = [value] if not isinstance(value, list) else value
                        break

        return formatted


class ShopifyError(Exception):
    """Base Shopify API error"""
    pass


class ShopifyAuthError(ShopifyError):
    """Authentication error"""
    pass


class ShopifyQueryError(ShopifyError):
    """Query execution error"""
    pass


class ShopifyRateLimitError(ShopifyError):
    """Rate limit exceeded"""
    pass


class ShopifyTimeoutError(ShopifyError):
    """Request timeout"""
    pass
