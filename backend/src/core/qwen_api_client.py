"""Qwen API client for token refresh operations."""

import asyncio
import json
import time
from typing import Dict, Optional, Any
import httpx
import structlog
from ..core.config import get_settings


logger = structlog.get_logger(__name__)
settings = get_settings()


class QwenAPIClient:
    """Client for interacting with Qwen API for token operations."""

    def __init__(self):
        self.token_url = settings.QWEN_TOKEN_URL
        self.api_base_url = settings.QWEN_API_BASE_URL
        self.client_id = settings.QWEN_CLIENT_ID
        self.timeout = httpx.Timeout(30.0, connect=10.0)

    async def refresh_token(self, refresh_token: str) -> Optional[Dict[str, Any]]:
        """
        Refresh the access token using the refresh token.

        Args:
            refresh_token: The refresh token to use for getting a new access token

        Returns:
            Dictionary containing new token data or None if failed
        """
        if not refresh_token:
            logger.error("Cannot refresh token: refresh_token is empty or None")
            return None

        if not self.client_id:
            logger.error("Cannot refresh token: QWEN_CLIENT_ID is not configured")
            return None

        logger.info("Starting token refresh process")

        payload = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": self.client_id,
        }

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.token_url,
                    data=payload,
                    headers=headers
                )

                logger.debug("Token refresh response received",
                           status_code=response.status_code,
                           url=self.token_url)

                if response.status_code == 200:
                    token_data = response.json()

                    # Validate the response
                    if self._validate_token_response(token_data):
                        # Add calculated expiry date
                        expires_in = token_data.get("expires_in", 21600)  # Default to 6 hours
                        token_data["expiry_date"] = int(time.time() * 1000) + (expires_in * 1000)

                        logger.info("Token refresh successful",
                                  expires_in=expires_in,
                                  expiry_timestamp=token_data["expiry_date"])
                        return token_data
                    else:
                        logger.error("Token refresh response validation failed",
                                   response_data=token_data)
                        return None
                else:
                    logger.error("Token refresh failed",
                               status_code=response.status_code,
                               response_text=response.text[:500])  # Log first 500 chars
                    return None

        except httpx.TimeoutException:
            logger.error("Token refresh timed out")
            return None
        except httpx.RequestError as e:
            logger.error("Token refresh request failed",
                       error=str(e))
            return None
        except json.JSONDecodeError:
            logger.error("Token refresh response is not valid JSON")
            return None
        except Exception as e:
            logger.error("Unexpected error during token refresh",
                       error=str(e))
            return None

    def _validate_token_response(self, response_data: Dict[str, Any]) -> bool:
        """
        Validate the token response from the API.

        Args:
            response_data: Dictionary containing the token response

        Returns:
            True if response is valid, False otherwise
        """
        required_fields = ["access_token", "refresh_token", "expires_in"]

        for field in required_fields:
            if field not in response_data or not response_data[field]:
                logger.warning(f"Token response missing required field: {field}",
                             available_fields=list(response_data.keys()))
                return False

        # Validate data types
        if not isinstance(response_data["access_token"], str):
            logger.warning("access_token is not a string",
                         type_received=type(response_data["access_token"]))
            return False

        if not isinstance(response_data["refresh_token"], str):
            logger.warning("refresh_token is not a string",
                         type_received=type(response_data["refresh_token"]))
            return False

        if not isinstance(response_data["expires_in"], (int, float)) or response_data["expires_in"] <= 0:
            logger.warning("expires_in is not a positive number",
                         expires_in=response_data["expires_in"])
            return False

        return True

    async def test_token_validity(self, access_token: str) -> bool:
        """
        Test if an access token is valid by making a simple API call.

        Args:
            access_token: The access token to test

        Returns:
            True if token is valid, False otherwise
        """
        if not access_token:
            logger.warning("Cannot test token validity: access_token is empty or None")
            return False

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Make a simple API call to test token validity
                response = await client.get(
                    f"{self.api_base_url}/models",  # Assuming this endpoint exists
                    headers=headers
                )

                is_valid = response.status_code == 200
                logger.debug("Token validity test completed",
                           status_code=response.status_code,
                           is_valid=is_valid)

                return is_valid

        except Exception as e:
            logger.error("Error testing token validity",
                       error=str(e))
            return False

    async def get_token_info(self, access_token: str) -> Optional[Dict[str, Any]]:
        """
        Get information about the current token (if the API supports this).

        Args:
            access_token: The access token to get info for

        Returns:
            Dictionary containing token information or None if failed
        """
        if not access_token:
            logger.warning("Cannot get token info: access_token is empty or None")
            return None

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.api_base_url}/token/info",  # This is a hypothetical endpoint
                    headers=headers
                )

                if response.status_code == 200:
                    token_info = response.json()
                    logger.debug("Token info retrieved successfully")
                    return token_info
                else:
                    logger.warning("Token info request failed",
                                 status_code=response.status_code)
                    return None

        except Exception as e:
            logger.error("Error getting token info",
                       error=str(e))
            return None


# Synchronous wrapper for use in non-async contexts
class SyncQwenAPIClient:
    """Synchronous wrapper for QwenAPIClient."""

    def __init__(self):
        self.async_client = QwenAPIClient()

    def refresh_token(self, refresh_token: str) -> Optional[Dict[str, Any]]:
        """
        Synchronous version of refresh_token.

        Args:
            refresh_token: The refresh token to use for getting a new access token

        Returns:
            Dictionary containing new token data or None if failed
        """
        try:
            # Run the async method in a new event loop
            import threading
            if threading.current_thread() is threading.main_thread():
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    return loop.run_until_complete(
                        self.async_client.refresh_token(refresh_token)
                    )
                finally:
                    loop.close()
            else:
                # If called from a thread, we can't easily create a loop
                # So we'll create a simple synchronous HTTP request
                import requests
                import time

                if not refresh_token:
                    logger.error("Cannot refresh token: refresh_token is empty or None")
                    return None

                if not settings.QWEN_CLIENT_ID:
                    logger.error("Cannot refresh token: QWEN_CLIENT_ID is not configured")
                    return None

                logger.info("Starting token refresh process (sync)")

                payload = {
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": settings.QWEN_CLIENT_ID,
                }

                headers = {
                    "Content-Type": "application/x-www-form-urlencoded",
                }

                try:
                    response = requests.post(
                        settings.QWEN_TOKEN_URL,
                        data=payload,
                        headers=headers,
                        timeout=30
                    )

                    logger.debug("Token refresh response received (sync)",
                               status_code=response.status_code)

                    if response.status_code == 200:
                        token_data = response.json()

                        # Validate the response
                        if self._validate_token_response_sync(token_data):
                            # Add calculated expiry date
                            expires_in = token_data.get("expires_in", 21600)  # Default to 6 hours
                            token_data["expiry_date"] = int(time.time() * 1000) + (expires_in * 1000)

                            logger.info("Token refresh successful (sync)",
                                      expires_in=expires_in,
                                      expiry_timestamp=token_data["expiry_date"])
                            return token_data
                        else:
                            logger.error("Token refresh response validation failed (sync)",
                                       response_data=token_data)
                            return None
                    else:
                        logger.error("Token refresh failed (sync)",
                                   status_code=response.status_code,
                                   response_text=response.text[:500])
                        return None

                except Exception as e:
                    logger.error("Error during sync token refresh",
                               error=str(e))
                    return None
        except Exception as e:
            logger.error("Unexpected error in sync token refresh",
                       error=str(e))
            return None

    def _validate_token_response_sync(self, response_data: Dict[str, Any]) -> bool:
        """
        Synchronous version of response validation.
        """
        required_fields = ["access_token", "refresh_token", "expires_in"]

        for field in required_fields:
            if field not in response_data or not response_data[field]:
                logger.warning(f"Token response missing required field: {field}",
                             available_fields=list(response_data.keys()))
                return False

        # Validate data types
        if not isinstance(response_data["access_token"], str):
            logger.warning("access_token is not a string",
                         type_received=type(response_data["access_token"]))
            return False

        if not isinstance(response_data["refresh_token"], str):
            logger.warning("refresh_token is not a string",
                         type_received=type(response_data["refresh_token"]))
            return False

        if not isinstance(response_data["expires_in"], (int, float)) or response_data["expires_in"] <= 0:
            logger.warning("expires_in is not a positive number",
                         expires_in=response_data["expires_in"])
            return False

        return True