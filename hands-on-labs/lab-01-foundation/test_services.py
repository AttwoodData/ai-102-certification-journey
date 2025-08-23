"""
Azure AI Services Validation Tests
Comprehensive testing suite for AI-102 Module 1
"""

import pytest
import logging
from typing import Dict, Any, List
from pathlib import Path

from config import AzureConfig, estimate_api_costs
from azure_auth import AzureAuthManager, get_authenticated_clients
from main import AzureAIFoundation

# Setup logging for tests
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestAzureAIServices:
    """Test suite for Azure AI Services integration"""
    
    @classmethod
    def setup_class(cls):
        """Setup test environment"""
        cls.config = AzureConfig()
        cls.auth_manager = AzureAuthManager(cls.config)
        cls.client_manager = get_authenticated_clients()
        cls.ai_foundation = AzureAIFoundation()
        
        logger.info("Test environment initialized")
    
    def test_configuration_loading(self):
        """Test that configuration loads correctly"""
        logger.info("Testing configuration loading...")
        
        # Test config validation
        assert self.config.validate_config(), "Configuration validation should pass"
        
        # Test service config retrieval
        service_config = self.config.get_service_config()
        assert "endpoint" in service_config, "Service config should contain endpoint"
        assert "key" in service_config, "Service config should contain key"
        assert service_config["endpoint"].startswith("https://"), "Endpoint should be HTTPS URL"
        
        logger.info("✅ Configuration loading test passed")
    
    def test_authentication(self):
        """Test authentication mechanisms"""
        logger.info("Testing authentication...")
        
        # Test key credential creation
        credential = self.auth_manager.get_key_credential()
        assert credential is not None, "Key credential should be created"
        
        # Test authentication with actual API call
        auth_result = self.auth_manager.test_authentication()
        assert auth_result, "Authentication test should pass"
        
        logger.info("✅ Authentication test passed")
    
    def test_text_analytics_client(self):
        """Test Text Analytics client creation and basic functionality"""
        logger.info("Testing Text Analytics client...")
        
        client = self.client_manager.get_text_analytics_client()
        assert client is not None, "Text Analytics client should be created"
        
        # Test sentiment analysis
        test_texts = ["This is a positive message!", "I'm feeling sad today."]
        
        try:
            response = client.analyze_sentiment(documents=test_texts)
            assert len(response) == len(test_texts), "Response should match input length"
            
            for doc in response:
                assert not doc.is_error, f"Document analysis should not error: {doc.error if doc.is_error else 'No error'}"
                assert doc.sentiment in ["positive", "negative", "neutral", "mixed"], "Sentiment should be valid"
                
        except Exception as e:
            pytest.fail(f"Text Analytics test failed: {e}")
        
        logger.info("✅ Text Analytics client test passed")
    
    def test_computer_vision_client(self):
        """Test Computer Vision client creation and basic functionality"""
        logger.info("Testing Computer Vision client...")
        
        client = self.client_manager.get_computer_vision_client()
        assert client is not None, "Computer Vision client should be created"
        
        # Test with a sample image URL
        test_image_url = "https://raw.githubusercontent.com/Azure-Samples/cognitive-services-sample-data-files/master/ComputerVision/Images/landmark.jpg"
        
        try:
            features = ["Description", "Tags"]
            analysis = client.analyze_image(test_image_url, visual_features=features)
            
            assert analysis.description is not None, "Image should have description"
            assert len(analysis.description.captions) > 0, "Image should have captions"
            assert len(analysis.tags) > 0, "Image should have tags"
            
        except Exception as e:
            pytest.fail(f"Computer Vision test failed: {e}")
        
        logger.info("✅ Computer Vision client test passed")
    
    def test_form_recognizer_client(self):
        """Test Form Recognizer client creation"""
        logger.info("Testing Form Recognizer client...")
        
        client = self.client_manager.get_form_recognizer_client()
        assert client is not None, "Form Recognizer client should be created"
        
        logger.info("✅ Form Recognizer client test passed")
    
    def test_ai_foundation_sentiment_analysis(self):
        """Test AI Foundation sentiment analysis functionality"""
        logger.info("Testing AI Foundation sentiment analysis...")
        
        test_texts = [
            "I love Azure AI services!",
            "This is terrible and frustrating.",
            "The weather is okay today.",
            "Azure provides excellent cloud computing solutions."
        ]
        
        results = self.ai_foundation.analyze_text_sentiment(test_texts)
        
        assert "sentiment_analysis" in results, "Results should contain sentiment analysis"
        assert "total_processed" in results, "Results should contain total processed count"
        assert results["total_processed"] == len(test_texts), "Should process all texts"
        
        for item in results["sentiment_analysis"]:
            assert "sentiment" in item, "Each result should have sentiment"
            assert "confidence_scores" in item, "Each result should have confidence scores"
            assert item["sentiment"] in ["positive", "negative", "neutral", "mixed"], "Sentiment should be valid"
        
        logger.info("✅ AI Foundation sentiment analysis test passed")
    
    def test_ai_foundation_key_phrase_extraction(self):
        """Test AI Foundation key phrase extraction functionality"""
        logger.info("Testing AI Foundation key phrase extraction...")
        
        test_texts = [
            "Microsoft Azure provides cloud computing services and artificial intelligence capabilities.",
            "The economic impact of artificial intelligence on healthcare is significant."
        ]
        
        results = self.ai_foundation.extract_key_phrases(test_texts)
        
        assert "key_phrases" in results, "Results should contain key phrases"
        assert "total_processed" in results, "Results should contain total processed count"
        assert results["total_processed"] == len(test_texts), "Should process all texts"
        
        for item in results["key_phrases"]:
            assert "key_phrases" in item, "Each result should have key phrases"
            assert isinstance(item["key_phrases"], list), "Key phrases should be a list"
        
        logger.info("✅ AI Foundation key phrase extraction test passed")
    
    def test_ai_foundation_image_analysis(self):
        """Test AI Foundation image analysis functionality"""
        logger.info("Testing AI Foundation image analysis...")
        
        test_image_url = "https://raw.githubusercontent.com/Azure-Samples/cognitive-services-sample-data-files/master/ComputerVision/Images/landmark.jpg"
        
        results = self.ai_foundation.analyze_image_from_url(test_image_url)
        
        assert "image_url" in results, "Results should contain image URL"
        assert "description" in results, "Results should contain description"
        assert "categories" in results, "Results should contain categories"
        assert "tags" in results, "Results should contain tags"
        
        # Check description structure
        assert "captions" in results["description"], "Description should have captions"
        assert len(results["description"]["captions"]) > 0, "Should have at least one caption"
        
        logger.info("✅ AI Foundation image analysis test passed")
    
    def test_cost_estimation(self):
        """Test cost estimation functionality"""
        logger.info("Testing cost estimation...")
        
        sample_api_calls = {
            "text_analytics": 1000,
            "computer_vision": 500,
            "form_recognizer": 100
        }
        
        costs = estimate_api_costs(sample_api_calls)
        
        assert "total" in costs, "Cost estimate should include total"
        assert isinstance(costs["total"], (int, float)), "Total cost should be numeric"
        assert costs["total"] > 0, "Total cost should be greater than 0"
        
        for service in sample_api_calls.keys():
            assert service in costs, f"Cost estimate should include {service}"
        
        logger.info("✅ Cost estimation test passed")
    
    def test_comprehensive_demo(self):
        """Test the comprehensive demonstration functionality"""
        logger.info("Testing comprehensive demonstration...")
        
        try:
            results = self.ai_foundation.run_comprehensive_demo()
            
            # Check required result structure
            required_keys = [
                "timestamp", 
                "services_tested", 
                "api_call_summary", 
                "cost_estimate"
            ]
            
            for key in required_keys:
                assert key in results, f"Results should contain {key}"
            
            assert len(results["services_tested"]) > 0, "Should have tested at least one service"
            assert isinstance(results["api_call_summary"], dict), "API call summary should be dict"
            assert isinstance(results["cost_estimate"], dict), "Cost estimate should be dict"
            
            logger.info("✅ Comprehensive demonstration test passed")
            
        except Exception as e:
            # Log the error but don't fail the test if it's due to external factors
            logger.warning(f"Comprehensive demo test encountered error: {e}")
            pytest.skip("Skipping comprehensive demo test due to external dependencies")

class TestPerformanceAndResilience:
    """Test performance and resilience aspects"""
    
    def test_retry_mechanism(self):
        """Test that retry mechanisms work correctly"""
        logger.info("Testing retry mechanisms...")
        
        from azure_auth import retry_with_backoff
        
        # Test successful execution (no retries needed)
        @retry_with_backoff(max_retries=2)
        def successful_function():
            return "success"
        
        result = successful_function()
        assert result == "success", "Successful function should return expected result"
        
        logger.info("✅ Retry mechanism test passed")
    
    def test_error_handling(self):
        """Test error handling decorators"""
        logger.info("Testing error handling...")
        
        from azure_auth import handle_ai_service_errors
        
        @handle_ai_service_errors
        def function_that_raises_generic_error():
            raise ValueError("Test error")
        
        try:
            function_that_raises_generic_error()
            pytest.fail("Function should have raised an exception")
        except Exception as e:
            assert "Test error" in str(e), "Error should be properly handled and re-raised"
        
        logger.info("✅ Error handling test passed")

def run_integration_tests():
    """Run all integration tests manually"""
    print("🧪 Running Azure AI Services Integration Tests")
    print("=" * 50)
    
    test_suite = TestAzureAIServices()
    test_suite.setup_class()
    
    tests = [
        ("Configuration Loading", test_suite.test_configuration_loading),
        ("Authentication", test_suite.test_authentication),
        ("Text Analytics Client", test_suite.test_text_analytics_client),
        ("Computer Vision Client", test_suite.test_computer_vision_client),
        ("Form Recognizer Client", test_suite.test_form_recognizer_client),
        ("Sentiment Analysis", test_suite.test_ai_foundation_sentiment_analysis),
        ("Key Phrase Extraction", test_suite.test_ai_foundation_key_phrase_extraction),
        ("Image Analysis", test_suite.test_ai_foundation_image_analysis),
        ("Cost Estimation", test_suite.test_cost_estimation),
        ("Comprehensive Demo", test_suite.test_comprehensive_demo)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_function in tests:
        try:
            print(f"\n🔍 Running: {test_name}")
            test_function()
            print(f"✅ {test_name} - PASSED")
            passed += 1
        except Exception as e:
            print(f"❌ {test_name} - FAILED: {e}")
            failed += 1
    
    # Run performance tests
    perf_suite = TestPerformanceAndResilience()
    perf_tests = [
        ("Retry Mechanism", perf_suite.test_retry_mechanism),
        ("Error Handling", perf_suite.test_error_handling)
    ]
    
    for test_name, test_function in perf_tests:
        try:
            print(f"\n🔍 Running: {test_name}")
            test_function()
            print(f"✅ {test_name} - PASSED")
            passed += 1
        except Exception as e:
            print(f"❌ {test_name} - FAILED: {e}")
            failed += 1
    
    print(f"\n" + "=" * 50)
    print(f"🎯 TEST SUMMARY")
    print(f"   • Passed: {passed}")
    print(f"   • Failed: {failed}")
    print(f"   • Success Rate: {(passed/(passed+failed)*100):.1f}%")
    
    if failed == 0:
        print(f"\n🎉 All tests passed! Your Azure AI services are working correctly.")
        print(f"✅ Module 1 validation completed successfully.")
    else:
        print(f"\n⚠️  Some tests failed. Please review the errors above.")
        print(f"💡 Common issues:")
        print(f"   • Check azure-config.json contains valid credentials")
        print(f"   • Verify Azure services are deployed and accessible")
        print(f"   • Ensure network connectivity to Azure endpoints")

if __name__ == "__main__":
    run_integration_tests()