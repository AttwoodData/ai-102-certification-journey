# Lab 1: Azure AI Services Foundation & Setup

## 🎯 Learning Objectives
By the end of this lab, you will:
- Deploy and configure Azure AI services using both portal and CLI
- Implement secure authentication patterns with Python SDKs
- Create your first AI service integration with proper error handling
- Establish cost monitoring and resource management workflows
- Build reusable code patterns for future modules

## 📋 Prerequisites
- **Azure subscription** with Contributor access (free tier sufficient)
- **Development environment**: Python 3.11+, VS Code, Azure CLI installed
- **Repository cloned** and virtual environment activated
- **Basic Python knowledge** (which you have excellent expertise in)

## 🏗️ Architecture Overview
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Your Python   │───▶│  Azure AI Multi- │───▶│   Text Analytics│
│   Application   │    │  Service Account │    │   Computer Vision│
│                 │    │                  │    │   Form Recognizer│
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌──────────────────┐
│   Monitoring &  │    │   Cost Management│
│   Logging       │    │   Resource Groups│
└─────────────────┘    └──────────────────┘
```

## 📁 Lab Files Structure
```
hands-on-labs/lab-01-foundation/
├── README.md                 # This guide
├── main.py                   # Primary implementation
├── config.py                 # Configuration management
├── azure_auth.py            # Authentication patterns
├── test_services.py         # Service validation tests
├── requirements.txt         # Lab-specific dependencies
├── sample_data/             # Test images and documents
│   ├── sample_image.jpg
│   └── sample_document.pdf
└── results/                 # Output and screenshots
```

## 🚀 Lab Exercises

### Part 1: Azure Service Deployment (45 minutes)

#### 1.1 Create Resource Group and Multi-Service Account
```bash
# Login to Azure (if not already done)
az login

# Set your subscription (replace with your subscription ID)
az account set --subscription "YOUR_SUBSCRIPTION_ID"

# Create resource group
az group create \
  --name ai-102-learning-rg \
  --location eastus \
  --tags "project=ai-102" "environment=learning"

# Create multi-service Cognitive Services account
az cognitiveservices account create \
  --name ai102-multi-service \
  --resource-group ai-102-learning-rg \
  --kind CognitiveServices \
  --sku S0 \
  --location eastus \
  --custom-domain ai102-multi-service
```

#### 1.2 Retrieve Service Keys and Endpoints
```bash
# Get the endpoint
az cognitiveservices account show \
  --name ai102-multi-service \
  --resource-group ai-102-learning-rg \
  --query "properties.endpoint" \
  --output tsv

# Get the primary key
az cognitiveservices account keys list \
  --name ai102-multi-service \
  --resource-group ai-102-learning-rg \
  --query "key1" \
  --output tsv
```

### Part 2: Python SDK Implementation (60 minutes)

#### 2.1 Environment Setup
```bash
# Navigate to lab directory
cd hands-on-labs/lab-01-foundation

# Install requirements
pip install -r requirements.txt

# Create environment file
cp ../../../config/azure-config-template.json azure-config.json
# Edit azure-config.json with your actual values
```

#### 2.2 Authentication and Configuration
Run the authentication test:
```bash
python azure_auth.py
```

#### 2.3 Service Integration Tests
Test each AI service:
```bash
# Run comprehensive service tests
python test_services.py

# Run the main integration example
python main.py
```

### Part 3: Cost Monitoring & Management (15 minutes)

#### 3.1 Set Up Budget Alerts
```bash
# Create a budget for this learning project
az consumption budget create \
  --budget-name "AI-102-Learning-Budget" \
  --amount 200 \
  --time-grain Monthly \
  --resource-group ai-102-learning-rg
```

#### 3.2 Resource Cleanup Script
```bash
# Test resource cleanup (creates cleanup script)
python -c "from config import cleanup_resources; cleanup_resources(dry_run=True)"
```

## 📊 Expected Outcomes

### Success Criteria
- [ ] ✅ Azure multi-service account deployed and accessible
- [ ] ✅ Python SDK authentication working for all services
- [ ] ✅ Text Analytics API calls successful (sentiment, key phrases)
- [ ] ✅ Computer Vision API calls successful (image analysis)
- [ ] ✅ Form Recognizer API calls successful (document processing)
- [ ] ✅ Proper error handling implemented for all API calls
- [ ] ✅ Cost monitoring and budget alerts configured
- [ ] ✅ Resource cleanup procedures tested

### Key Performance Indicators
- **Response Time**: All API calls complete within 5 seconds
- **Error Rate**: Less than 5% API call failures during testing
- **Cost Efficiency**: Service deployment under $10 for first week
- **Code Quality**: All functions include error handling and logging

## 🧪 Hands-On Challenges

### Challenge 1: Multi-Modal Analysis Pipeline
Create a Python function that:
1. Takes an image URL as input
2. Analyzes the image with Computer Vision
3. Extracts any text using OCR
4. Performs sentiment analysis on extracted text
5. Returns structured results

### Challenge 2: Business Cost Calculator
Build a function that:
1. Estimates monthly costs based on API call volume
2. Compares free tier vs. paid tier benefits
3. Provides recommendations for cost optimization

### Challenge 3: Error Resilience Testing
Implement robust error handling for:
1. Network timeouts and retries
2. API rate limiting (429 errors)
3. Invalid authentication scenarios
4. Service unavailability

## 🔍 Troubleshooting Guide

### Common Issues & Solutions

**Issue**: Authentication failures
```bash
# Solution: Verify your credentials
az cognitiveservices account keys list --name ai102-multi-service --resource-group ai-102-learning-rg
```

**Issue**: Rate limiting errors (429)
```python
# Solution: Implement exponential backoff (already in azure_auth.py)
from azure_auth import retry_with_backoff
```

**Issue**: SSL certificate errors
```bash
# Solution: Update certificates
pip install --upgrade certifi
```

**Issue**: Import errors with Azure SDKs
```bash
# Solution: Reinstall with specific versions
pip install --force-reinstall -r requirements.txt
```

## 📈 Progress Validation

### Self-Assessment Checklist
- [ ] I can deploy Azure AI services via CLI and portal
- [ ] I understand the pricing model and cost implications
- [ ] I can authenticate securely using both keys and managed identity
- [ ] I can call multiple AI services from a single Python script
- [ ] I can handle errors gracefully and implement retries
- [ ] I can monitor and manage Azure resource costs

### Knowledge Check Questions
1. **What's the difference between individual AI services vs. multi-service accounts?**
2. **When should you use managed identity vs. API keys for authentication?**
3. **How do you calculate the cost per API call for different service tiers?**
4. **What are the key error codes you should handle for production applications?**

## 🎯 Business Application Context

### Economics + AI Integration Opportunities
Based on your background, consider these applications:

**Healthcare Economics**: 
- Document processing for insurance claims
- Sentiment analysis of patient feedback
- Cost analysis of treatment outcomes

**Government Efficiency**:
- Automated document classification
- Multi-language citizen service support
- Budget impact analysis of AI implementations

**Financial Risk Assessment**:
- Document intelligence for compliance
- Market sentiment analysis
- Automated report generation

## 🔄 Next Steps

### Upon Completion
1. **Update progress tracker** with completion status and insights
2. **Commit your working code** to the repository
3. **Document any challenges** encountered for future reference
4. **Prepare for Module 2** - Security & Governance patterns

### Module 1 Completion Checklist
- [ ] All lab exercises completed successfully
- [ ] Code committed to GitHub with proper documentation
- [ ] Progress tracker updated with learning insights
- [ ] Cost monitoring configured and tested
- [ ] Ready to advance to Module 2

## 💡 Pro Tips for Success

### Development Best Practices
- **Always use environment variables** for sensitive information
- **Implement comprehensive logging** for debugging
- **Test with both small and large data sets**
- **Monitor API usage** to avoid unexpected costs

### Learning Optimization
- **Document your code** as if teaching someone else
- **Create reusable functions** for common operations
- **Keep a learning journal** of insights and challenges
- **Test edge cases** to understand service limitations

---

## 📞 Need Help?

If you encounter issues during this lab:
1. **Check the troubleshooting guide** above
2. **Review Azure service status** at https://status.azure.com/
3. **Consult the progress tracker** for collaboration with your AI assistant
4. **Document specific errors** for targeted assistance

---

**Estimated Completion Time**: 2-3 hours  
**Difficulty Level**: Foundational  
**Prerequisites Met**: ✅ Python expertise, ✅ Azure subscription, ✅ Development environment

**Ready to build your Azure AI foundation? Let's begin! 🚀**