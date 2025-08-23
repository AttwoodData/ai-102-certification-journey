"""
Azure AI Services Authentication Patterns
Implements secure authentication methods and retry logic for AI-102 labs
"""

import time
import logging
from functools import wraps
from typing import Any, Callable, Optional, Union
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.core.exceptions import (
    ClientAuthenticationError, 
    HttpResponseError, 
    ServiceRequestError,
    ResourceNotFoundError
)
from config import AzureConfig

logger = logging.getLogger(__name__)

class AzureAuthManager:
    """Manages authentication for Azure AI services"""
    
    def __init__(self, config: AzureConfig = None):
        self.config = config or AzureConfig()
        self._credentials = {}
        
    def get_key_credential(self, service_name: str = "multi_service") -> AzureKeyCredential:
        """
        Get Azure Key Credential for API key authentication
        
        Args:
            service_name: Name of the service configuration
            
        Returns:
            AzureKeyCredential object
        """
        if service_name not in self._credentials:
            service_config = self.config.get_service_config(service_name)
            self._credentials[service_name] = AzureKeyCredential(service_config["key"])
            logger.info(f"Created key credential for service: {service_name}")
            
        return self._credentials[service_name]
    
    def get_managed_identity_credential(self) -> DefaultAzureCredential:
        """
        Get managed identity credential for production scenarios
        
        Returns:
            DefaultAzureCredential object
        """
        if "managed_identity" not in self._credentials:
            self._credentials["managed_identity"] = DefaultAzureCredential()
            logger.info("Created managed identity credential")
            
        return self._credentials["managed_identity"]
    
    def get_service_principal_credential(self, 
                                       client_id: str, 
                                       client_secret: str, 
                                       tenant_id: str) -> ClientSecretCredential:
        """
        Get service principal credential for application authentication
        
        Args:
            client_id: Application (client) ID
            client_secret: Client secret
            tenant_id: Directory (tenant) ID
            
        Returns:
            ClientSecretCredential object
        """
        credential_key = f"sp_{client_id}"
        
        if credential_key not in self._credentials:
            self._credentials[credential_key] = ClientSecretCredential(
                tenant_id=tenant_id,
                client_id=client_id,
                client_secret=client_secret
            )
            logger.info(f"Created service principal credential for client: {client_id}")
            
        return self._credentials[credential_key]
    
    def test_authentication(self, service_name: str = "multi_service") -> bool:
        """
        Test authentication by making a simple API call
        
        Args:
            service_name: Service to test
            
        Returns:
            True if authentication successful, False otherwise
        """
        try:
            from azure.ai.textanalytics import TextAnalyticsClient
            
            service_config = self.config.get_service_config(service_name)
            credential = self.get_key_credential(service_name)
            
            client = TextAnalyticsClient(
                endpoint=service_config["endpoint"],
                credential=credential
            )
            
            # Simple test call
            result = client.analyze_sentiment(["This is a test message."])
            
            logger.info("Authentication test successful")
            return True
            
        except Exception as e:
            logger.error(f"Authentication test failed: {e}")
            return False

def retry_with_backoff(max_retries: int = 3, 
                      base_delay: float = 1.0, 
                      backoff_factor: float = 2.0,
                      exceptions: tuple = None):
    """
    Decorator that implements exponential backoff retry logic
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Base delay between retries in seconds
        backoff_factor: Multiplier for delay on each retry
        exceptions: Tuple of exceptions to retry on
    """
    if exceptions is None:
        exceptions = (
            HttpResponseError,
            ServiceRequestError,
            ConnectionError,
            TimeoutError
        )
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                    
                except exceptions as e:
                    last_exception = e
                    
                    # Check if this is a rate limiting error (429)
                    if hasattr(e, 'status_code') and e.status_code == 429:
                        # For rate limiting, use longer delays
                        delay = base_delay * (backoff_factor ** attempt) * 2
                        logger.warning(f"Rate limited. Waiting {delay:.2f}s before retry {attempt + 1}")
                    else:
                        delay = base_delay * (backoff_factor ** attempt)
                        logger.warning(f"Request failed. Waiting {delay:.2f}s before retry {attempt + 1}: {e}")
                    
                    if attempt < max_retries:
                        time.sleep(delay)
                    else:
                        logger.error(f"Max retries ({max_retries}) exceeded")
                        
                except Exception as e:
                    # Don't retry on authentication or configuration errors
                    if isinstance(e, (ClientAuthenticationError, ResourceNotFoundError)):
                        logger.error(f"Non-retryable error: {e}")
                        raise
                    else:
                        logger.error(f"Unexpected error: {e}")
                        raise
            
            # If we get here, all retries failed
            raise last_exception
            
        return wrapper
    return decorator

def handle_ai_service_errors(func: Callable) -> Callable:
    """
    Decorator that provides comprehensive error handling for AI service calls
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
            
        except ClientAuthenticationError as e:
            logger.error("Authentication failed. Check your API key and endpoint.")
            raise Exception(f"Authentication error: {e}")
            
        except ResourceNotFoundError as e:
            logger.error("Resource not found. Check your service configuration.")
            raise Exception(f"Resource not found: {e}")
            
        except HttpResponseError as e:
            if e.status_code == 429:
                logger.error("Rate limit exceeded. Consider implementing backoff or upgrading tier.")
                raise Exception(f"Rate limit exceeded: {e}")
            elif e.status_code == 400:
                logger.error("Bad request. Check your input data and parameters.")
                raise Exception(f"Bad request: {e}")
            elif e.status_code == 403:
                logger.error("Forbidden. Check your permissions and service configuration.")
                raise Exception(f"Forbidden: {e}")
            else:
                logger.error(f"HTTP error {e.status_code}: {e}")
                raise Exception(f"HTTP error: {e}")
                
        except ServiceRequestError as e:
            logger.error("Service request failed. Check network connectivity.")
            raise Exception(f"Service request error: {e}")
            
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            raise
            
    return wrapper

class ServiceClientManager:
    """Manages AI service clients with proper authentication and error handling"""
    
    def __init__(self, auth_manager: AzureAuthManager = None):
        self.auth_manager = auth_manager or AzureAuthManager()
        self._clients = {}
        
    def get_text_analytics_client(self):
        """Get Text Analytics client with authentication"""
        if "text_analytics" not in self._clients:
            from azure.ai.textanalytics import TextAnalyticsClient
            
            service_config = self.auth_manager.config.get_service_config()
            credential = self.auth_manager.get_key_credential()
            
            self._clients["text_analytics"] = TextAnalyticsClient(
                endpoint=service_config["endpoint"],
                credential=credential
            )
            logger.info("Created Text Analytics client")
            
        return self._clients["text_analytics"]
    
    def get_computer_vision_client(self):
        """Get Computer Vision client with authentication"""
        if "computer_vision" not in self._clients:
            from azure.cognitiveservices.vision.computervision import ComputerVisionClient
            from msrest.authentication import CognitiveServicesCredentials
            
            service_config = self.auth_manager.config.get_service_config()
            
            self._clients["computer_vision"] = ComputerVisionClient(
                service_config["endpoint"],
                CognitiveServicesCredentials(service_config["key"])
            )
            logger.info("Created Computer Vision client")
            
        return self._clients["computer_vision"]
    
    def get_form_recognizer_client(self):
        """Get Form Recognizer client with authentication"""
        if "form_recognizer" not in self._clients:
            from azure.ai.formrecognizer import DocumentAnalysisClient
            
            service_config = self.auth_manager.config.get_service_config()
            credential = self.auth_manager.get_key_credential()
            
            self._clients["form_recognizer"] = DocumentAnalysisClient(
                endpoint=service_config["endpoint"],
                credential=credential
            )
            logger.info("Created Form Recognizer client")
            
        return self._clients["form_recognizer"]

# Convenience function for quick client access
def get_authenticated_clients() -> ServiceClientManager:
    """
    Get a ServiceClientManager with all AI service clients ready to use
    
    Returns:
        ServiceClientManager instance
    """
    return ServiceClientManager()

if __name__ == "__main__":
    # Test authentication patterns
    print("Testing Azure AI Services Authentication...")
    
    try:
        # Test configuration and authentication
        auth_manager = AzureAuthManager()
        
        if auth_manager.test_authentication():
            print("✅ Authentication test passed!")
            
            # Test client creation
            client_manager = get_authenticated_clients()
            
            # Test each service client
            try:
                text_client = client_manager.get_text_analytics_client()
                print("✅ Text Analytics client created successfully")
            except Exception as e:
                print(f"❌ Text Analytics client failed: {e}")
            
            try:
                vision_client = client_manager.get_computer_vision_client()
                print("✅ Computer Vision client created successfully")
            except Exception as e:
                print(f"❌ Computer Vision client failed: {e}")
                
            try:
                form_client = client_manager.get_form_recognizer_client()
                print("✅ Form Recognizer client created successfully")
            except Exception as e:
                print(f"❌ Form Recognizer client failed: {e}")
                
        else:
            print("❌ Authentication test failed!")
            print("Please check your azure-config.json file and ensure it contains valid credentials.")
            
    except Exception as e:
        print(f"❌ Authentication setup failed: {e}")
        print("\nPlease ensure you have:")
        print("1. Created azure-config.json with valid Azure service credentials")
        print("2. Deployed Azure AI services in your subscription")
        print("3. Updated the configuration with correct endpoint and key values")