"""
AI-102 Module 1: Azure AI Services Foundation
Main implementation demonstrating multi-service AI integration
"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

from config import AzureConfig, estimate_api_costs
from azure_auth import (
    get_authenticated_clients, 
    retry_with_backoff, 
    handle_ai_service_errors
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AzureAIFoundation:
    """
    Main class demonstrating Azure AI services integration
    Focuses on practical patterns for AI-102 certification
    """
    
    def __init__(self):
        self.config = AzureConfig()
        self.client_manager = get_authenticated_clients()
        self.results = {}
        self.api_call_count = {
            "text_analytics": 0,
            "computer_vision": 0,
            "form_recognizer": 0
        }
        
        logger.info("Azure AI Foundation initialized")
    
    @retry_with_backoff(max_retries=3)
    @handle_ai_service_errors
    def analyze_text_sentiment(self, texts: List[str]) -> Dict[str, Any]:
        """
        Analyze sentiment of text using Azure Text Analytics
        
        Args:
            texts: List of text strings to analyze
            
        Returns:
            Dictionary with sentiment analysis results
        """
        logger.info(f"Analyzing sentiment for {len(texts)} text samples")
        
        client = self.client_manager.get_text_analytics_client()
        
        try:
            # Perform sentiment analysis
            response = client.analyze_sentiment(documents=texts)
            self.api_call_count["text_analytics"] += 1
            
            results = []
            for idx, doc in enumerate(response):
                if not doc.is_error:
                    result = {
                        "text": texts[idx][:50] + "..." if len(texts[idx]) > 50 else texts[idx],
                        "sentiment": doc.sentiment,
                        "confidence_scores": {
                            "positive": doc.confidence_scores.positive,
                            "neutral": doc.confidence_scores.neutral,
                            "negative": doc.confidence_scores.negative
                        }
                    }
                    results.append(result)
                else:
                    logger.error(f"Error analyzing text {idx}: {doc.error}")
            
            logger.info(f"Successfully analyzed sentiment for {len(results)} texts")
            return {"sentiment_analysis": results, "total_processed": len(results)}
            
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            raise
    
    @retry_with_backoff(max_retries=3)
    @handle_ai_service_errors
    def extract_key_phrases(self, texts: List[str]) -> Dict[str, Any]:
        """
        Extract key phrases from text using Azure Text Analytics
        
        Args:
            texts: List of text strings to analyze
            
        Returns:
            Dictionary with key phrase extraction results
        """
        logger.info(f"Extracting key phrases from {len(texts)} text samples")
        
        client = self.client_manager.get_text_analytics_client()
        
        try:
            response = client.extract_key_phrases(documents=texts)
            self.api_call_count["text_analytics"] += 1
            
            results = []
            for idx, doc in enumerate(response):
                if not doc.is_error:
                    result = {
                        "text": texts[idx][:50] + "..." if len(texts[idx]) > 50 else texts[idx],
                        "key_phrases": doc.key_phrases
                    }
                    results.append(result)
                else:
                    logger.error(f"Error extracting key phrases from text {idx}: {doc.error}")
            
            logger.info(f"Successfully extracted key phrases from {len(results)} texts")
            return {"key_phrases": results, "total_processed": len(results)}
            
        except Exception as e:
            logger.error(f"Key phrase extraction failed: {e}")
            raise
    
    @retry_with_backoff(max_retries=3)
    @handle_ai_service_errors
    def analyze_image_from_url(self, image_url: str) -> Dict[str, Any]:
        """
        Analyze image using Azure Computer Vision
        
        Args:
            image_url: URL of the image to analyze
            
        Returns:
            Dictionary with image analysis results
        """
        logger.info(f"Analyzing image: {image_url}")
        
        client = self.client_manager.get_computer_vision_client()
        
        try:
            # Define features to extract
            features = ["Categories", "Description", "Objects", "Tags", "Adult"]
            
            analysis = client.analyze_image(image_url, visual_features=features)
            self.api_call_count["computer_vision"] += 1
            
            result = {
                "image_url": image_url,
                "description": {
                    "captions": [{"text": cap.text, "confidence": cap.confidence} 
                               for cap in analysis.description.captions],
                    "tags": analysis.description.tags
                },
                "categories": [{"name": cat.name, "score": cat.score} 
                             for cat in analysis.categories],
                "tags": [{"name": tag.name, "confidence": tag.confidence} 
                        for tag in analysis.tags],
                "objects": [{"object": obj.object_property, 
                           "confidence": obj.confidence,
                           "rectangle": {"x": obj.rectangle.x, "y": obj.rectangle.y,
                                       "w": obj.rectangle.w, "h": obj.rectangle.h}}
                          for obj in analysis.objects] if analysis.objects else [],
                "adult_content": {
                    "is_adult_content": analysis.adult.is_adult_content,
                    "adult_score": analysis.adult.adult_score,
                    "is_racy_content": analysis.adult.is_racy_content,
                    "racy_score": analysis.adult.racy_score
                }
            }
            
            logger.info("Successfully analyzed image")
            return result
            
        except Exception as e:
            logger.error(f"Image analysis failed: {e}")
            raise
    
    @retry_with_backoff(max_retries=3)
    @handle_ai_service_errors
    def extract_text_from_image(self, image_url: str) -> Dict[str, Any]:
        """
        Extract text from image using OCR
        
        Args:
            image_url: URL of the image containing text
            
        Returns:
            Dictionary with OCR results
        """
        logger.info(f"Extracting text from image: {image_url}")
        
        client = self.client_manager.get_computer_vision_client()
        
        try:
            # Use Read API for better text extraction
            read_response = client.read(image_url, raw=True)
            self.api_call_count["computer_vision"] += 1
            
            # Get the operation location (URL with an ID at the end)
            operation_location = read_response.headers["Operation-Location"]
            operation_id = operation_location.split("/")[-1]
            
            # Wait for the operation to complete
            import time
            while True:
                read_result = client.get_read_result(operation_id)
                if read_result.status not in ['notStarted', 'running']:
                    break
                time.sleep(1)
            
            # Extract text
            text_results = []
            if read_result.status == 'succeeded':
                for text_result in read_result.analyze_result.read_results:
                    for line in text_result.lines:
                        text_results.append({
                            "text": line.text,
                            "bounding_box": line.bounding_box,
                            "confidence": getattr(line, 'confidence', None)
                        })
            
            result = {
                "image_url": image_url,
                "status": read_result.status,
                "extracted_text": text_results,
                "total_lines": len(text_results),
                "full_text": " ".join([item["text"] for item in text_results])
            }
            
            logger.info(f"Successfully extracted {len(text_results)} lines of text")
            return result
            
        except Exception as e:
            logger.error(f"OCR text extraction failed: {e}")
            raise
    
    def run_comprehensive_demo(self) -> Dict[str, Any]:
        """
        Run a comprehensive demonstration of all AI services
        
        Returns:
            Dictionary with all demonstration results
        """
        logger.info("Starting comprehensive AI services demonstration")
        
        demo_results = {
            "timestamp": datetime.now().isoformat(),
            "services_tested": [],
            "api_call_summary": {},
            "cost_estimate": {}
        }
        
        try:
            # 1. Text Analytics Demo
            logger.info("=== Text Analytics Demonstration ===")
            
            sample_texts = [
                "I love using Azure AI services! They make building intelligent applications so much easier.",
                "The weather today is terrible and I'm feeling frustrated with the delays.",
                "Azure Cognitive Services provide powerful AI capabilities for developers.",
                "This economic analysis shows promising growth trends for the technology sector."
            ]
            
            # Sentiment Analysis
            sentiment_results = self.analyze_text_sentiment(sample_texts)
            demo_results["sentiment_analysis"] = sentiment_results
            demo_results["services_tested"].append("Text Analytics - Sentiment")
            
            # Key Phrase Extraction
            key_phrase_results = self.extract_key_phrases(sample_texts)
            demo_results["key_phrase_extraction"] = key_phrase_results
            demo_results["services_tested"].append("Text Analytics - Key Phrases")
            
            # 2. Computer Vision Demo
            logger.info("=== Computer Vision Demonstration ===")
            
            # Sample images (using publicly available images)
            sample_images = [
                "https://raw.githubusercontent.com/Azure-Samples/cognitive-services-sample-data-files/master/ComputerVision/Images/landmark.jpg",
                "https://raw.githubusercontent.com/Azure-Samples/cognitive-services-sample-data-files/master/ComputerVision/Images/house_yard.jpg"
            ]
            
            vision_results = []
            for image_url in sample_images:
                try:
                    # Image Analysis
                    analysis_result = self.analyze_image_from_url(image_url)
                    vision_results.append(analysis_result)
                    
                    # OCR Text Extraction
                    ocr_result = self.extract_text_from_image(image_url)
                    analysis_result["ocr_results"] = ocr_result
                    
                except Exception as e:
                    logger.warning(f"Skipping image {image_url} due to error: {e}")
            
            demo_results["computer_vision_analysis"] = vision_results
            demo_results["services_tested"].append("Computer Vision - Analysis")
            demo_results["services_tested"].append("Computer Vision - OCR")
            
            # 3. API Call Summary and Cost Estimation
            demo_results["api_call_summary"] = self.api_call_count.copy()
            demo_results["cost_estimate"] = estimate_api_costs(self.api_call_count)
            
            logger.info("=== Demonstration Summary ===")
            logger.info(f"Services tested: {len(demo_results['services_tested'])}")
            logger.info(f"Total API calls: {sum(self.api_call_count.values())}")
            logger.info(f"Estimated cost: ${demo_results['cost_estimate']['total']:.4f}")
            
            return demo_results
            
        except Exception as e:
            logger.error(f"Comprehensive demo failed: {e}")
            raise
    
    def save_results(self, results: Dict[str, Any], filename: str = None):
        """
        Save demonstration results to JSON file
        
        Args:
            results: Results dictionary to save
            filename: Optional custom filename
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"ai_services_demo_results_{timestamp}.json"
        
        results_dir = Path(__file__).parent / "results"
        results_dir.mkdir(exist_ok=True)
        
        filepath = results_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        logger.info(f"Results saved to: {filepath}")
        return filepath

def main():
    """Main function to run the Azure AI Foundation demonstration"""
    
    print("🚀 Azure AI Services Foundation - Module 1 Demonstration")
    print("=" * 60)
    
    try:
        # Initialize the foundation class
        ai_foundation = AzureAIFoundation()
        
        # Validate configuration
        if not ai_foundation.config.validate_config():
            print("❌ Configuration validation failed!")
            print("Please check your azure-config.json file and ensure all required fields are present.")
            return
        
        print("✅ Configuration validated successfully")
        
        # Run comprehensive demonstration
        print("\n🔄 Running comprehensive AI services demonstration...")
        results = ai_foundation.run_comprehensive_demo()
        
        # Save results
        results_file = ai_foundation.save_results(results)
        
        # Display summary
        print("\n" + "=" * 60)
        print("🎉 DEMONSTRATION COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        print(f"\n📊 Summary:")
        print(f"   • Services tested: {len(results['services_tested'])}")
        print(f"   • Total API calls: {sum(results['api_call_summary'].values())}")
        print(f"   • Estimated cost: ${results['cost_estimate']['total']:.4f}")
        print(f"   • Results saved to: {results_file}")
        
        print(f"\n🧠 Text Analysis Results:")
        sentiment_data = results.get('sentiment_analysis', {})
        if sentiment_data:
            for item in sentiment_data.get('sentiment_analysis', []):
                sentiment = item['sentiment']
                confidence = max(item['confidence_scores'].values())
                print(f"   • '{item['text']}' → {sentiment.upper()} ({confidence:.2f})")
        
        print(f"\n👁️ Vision Analysis Results:")
        vision_data = results.get('computer_vision_analysis', [])
        for idx, analysis in enumerate(vision_data):
            if analysis.get('description', {}).get('captions'):
                caption = analysis['description']['captions'][0]
                print(f"   • Image {idx + 1}: {caption['text']} ({caption['confidence']:.2f})")
        
        print(f"\n💰 Cost Breakdown:")
        cost_data = results.get('cost_estimate', {})
        for service, cost in cost_data.items():
            if service != 'total' and cost > 0:
                print(f"   • {service.replace('_', ' ').title()}: ${cost:.4f}")
        
        print(f"\n✅ Module 1 objectives completed successfully!")
        print(f"   Next step: Update your progress tracker and proceed to Module 2")
        
    except Exception as e:
        print(f"\n❌ Demonstration failed: {e}")
        print("\nTroubleshooting steps:")
        print("1. Verify your Azure subscription has AI services deployed")
        print("2. Check azure-config.json contains valid endpoint and key")
        print("3. Ensure you have network connectivity to Azure services")
        print("4. Review the logs for detailed error information")
        
        logger.exception("Full error details:")

if __name__ == "__main__":
    main()