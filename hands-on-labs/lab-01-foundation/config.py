"""
Azure AI Services Configuration Management
Handles credentials, endpoints, and service configuration for AI-102 labs
"""

import json
import os
import logging
from typing import Dict, Optional, Any
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

class AzureConfig:
    """Manages Azure AI services configuration and credentials"""
    
    def __init__(self, config_file: str = "azure-config.json"):
        self.config_file = config_file
        self.config_path = Path(__file__).parent / config_file
        self._config_data = None
        self._load_config()
        
        # Setup logging
        self._setup_logging()
        
    def _setup_logging(self):
        """Configure logging for the application"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('azure_ai_lab.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _load_config(self):
        """Load configuration from JSON file or environment variables"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    self._config_data = json.load(f)
                self.logger.info(f"Configuration loaded from {self.config_file}")
            else:
                self.logger.warning(f"Config file {self.config_file} not found, using environment variables")
                self._config_data = self._get_config_from_env()
                
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            raise
            
    def _get_config_from_env(self) -> Dict[str, Any]:
        """Get configuration from environment variables as fallback"""
        return {
            "subscription_id": os.getenv("AZURE_SUBSCRIPTION_ID"),
            "resource_group": os.getenv("AZURE_RESOURCE_GROUP", "ai-102-learning-rg"),
            "location": os.getenv("AZURE_LOCATION", "eastus"),
            "services": {
                "multi_service": {
                    "name": os.getenv("AZURE_AI_SERVICE_NAME", "ai102-multi-service"),
                    "endpoint": os.getenv("AZURE_AI_ENDPOINT"),
                    "key": os.getenv("AZURE_AI_KEY")
                }
            }
        }
        
    def get_service_config(self, service_name: str = "multi_service") -> Dict[str, str]:
        """Get service configuration (endpoint and key)"""
        try:
            service_config = self._config_data["services"][service_name]
            
            # Validate required fields
            if not service_config.get("endpoint") or not service_config.get("key"):
                raise ValueError(f"Missing endpoint or key for service: {service_name}")
                
            return {
                "endpoint": service_config["endpoint"],
                "key": service_config["key"],
                "name": service_config.get("name", service_name)
            }
            
        except KeyError as e:
            self.logger.error(f"Service configuration not found: {service_name}")
            raise
        except Exception as e:
            self.logger.error(f"Error getting service config: {e}")
            raise
            
    def get_resource_group(self) -> str:
        """Get the Azure resource group name"""
        return self._config_data.get("resource_group", "ai-102-learning-rg")
        
    def get_subscription_id(self) -> str:
        """Get the Azure subscription ID"""
        return self._config_data.get("subscription_id")
        
    def get_location(self) -> str:
        """Get the Azure region/location"""
        return self._config_data.get("location", "eastus")
        
    def validate_config(self) -> bool:
        """Validate that all required configuration is present"""
        try:
            # Check multi-service configuration
            multi_service = self.get_service_config("multi_service")
            
            required_fields = ["endpoint", "key"]
            missing_fields = [field for field in required_fields if not multi_service.get(field)]
            
            if missing_fields:
                self.logger.error(f"Missing required configuration fields: {missing_fields}")
                return False
                
            self.logger.info("Configuration validation successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False
            
    def create_sample_config(self):
        """Create a sample configuration file for user reference"""
        sample_config = {
            "subscription_id": "YOUR_SUBSCRIPTION_ID",
            "resource_group": "ai-102-learning-rg",
            "location": "eastus",
            "services": {
                "multi_service": {
                    "name": "ai102-multi-service",
                    "endpoint": "https://ai102-multi-service.cognitiveservices.azure.com/",
                    "key": "YOUR_SERVICE_KEY_HERE"
                }
            },
            "cost_management": {
                "budget_limit": 200,
                "alert_threshold": 0.8
            }
        }
        
        sample_path = Path(__file__).parent / "azure-config-sample.json"
        with open(sample_path, 'w') as f:
            json.dump(sample_config, f, indent=2)
            
        self.logger.info(f"Sample configuration created at: {sample_path}")
        
def estimate_api_costs(api_calls: Dict[str, int], pricing_tier: str = "S0") -> Dict[str, float]:
    """
    Estimate API costs based on call volumes
    
    Args:
        api_calls: Dictionary of service -> number of calls
        pricing_tier: Azure pricing tier (S0, F0, etc.)
    
    Returns:
        Dictionary with cost estimates
    """
    
    # Pricing per 1000 calls (USD) - S0 tier
    pricing = {
        "text_analytics": 1.00,  # Sentiment, key phrases, etc.
        "computer_vision": 1.00,  # Image analysis
        "form_recognizer": 1.00,  # Document processing
        "translator": 10.00,     # Text translation
        "speech": 1.00           # Speech services
    }
    
    # Free tier limits (calls per month)
    free_tier_limits = {
        "text_analytics": 5000,
        "computer_vision": 5000,
        "form_recognizer": 500,
        "translator": 2000000,  # Characters
        "speech": 5000
    }
    
    cost_estimate = {}
    total_cost = 0
    
    for service, calls in api_calls.items():
        if service in pricing:
            if pricing_tier == "F0":  # Free tier
                free_limit = free_tier_limits.get(service, 0)
                billable_calls = max(0, calls - free_limit)
            else:
                billable_calls = calls
                
            service_cost = (billable_calls / 1000) * pricing[service]
            cost_estimate[service] = service_cost
            total_cost += service_cost
            
    cost_estimate["total"] = total_cost
    return cost_estimate

def cleanup_resources(resource_group: str = None, dry_run: bool = True):
    """
    Clean up Azure resources to manage costs
    
    Args:
        resource_group: Resource group to clean up
        dry_run: If True, only show what would be deleted
    """
    import subprocess
    
    config = AzureConfig()
    rg = resource_group or config.get_resource_group()
    
    try:
        if dry_run:
            print(f"DRY RUN: Would delete resources in resource group: {rg}")
            
            # List resources that would be deleted
            result = subprocess.run([
                "az", "resource", "list",
                "--resource-group", rg,
                "--query", "[].{Name:name, Type:type, Location:location}",
                "--output", "table"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("Resources that would be deleted:")
                print(result.stdout)
            else:
                print(f"Error listing resources: {result.stderr}")
        else:
            print(f"DELETING resources in resource group: {rg}")
            
            # Actually delete the resource group
            result = subprocess.run([
                "az", "group", "delete",
                "--name", rg,
                "--yes",
                "--no-wait"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("Resource group deletion initiated")
            else:
                print(f"Error deleting resource group: {result.stderr}")
                
    except Exception as e:
        print(f"Error during cleanup: {e}")

if __name__ == "__main__":
    # Test configuration loading
    config = AzureConfig()
    
    if not config.validate_config():
        print("Creating sample configuration file...")
        config.create_sample_config()
        print("Please update azure-config.json with your Azure service details")
    else:
        print("Configuration is valid!")
        
        # Test cost estimation
        sample_calls = {
            "text_analytics": 1000,
            "computer_vision": 500,
            "form_recognizer": 100
        }
        
        costs = estimate_api_costs(sample_calls)
        print(f"\nEstimated costs for sample usage: ${costs['total']:.2f}")
        
        # Test cleanup (dry run)
        cleanup_resources(dry_run=True)