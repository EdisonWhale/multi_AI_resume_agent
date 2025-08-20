#!/usr/bin/env python3
"""
Simple test script to validate the OpenAI API key configuration.
"""

import os
import sys
from pathlib import Path

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Loaded .env file")
except ImportError:
    print("⚠️  python-dotenv not available, using system environment")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_config():
    """Test configuration loading."""
    print("\n🔧 Testing Configuration...")
    
    # Check environment variable directly
    api_key = os.getenv("OPENAI_API_KEY", "")
    if api_key:
        print(f"✅ OPENAI_API_KEY found in environment (ending with: ...{api_key[-4:]})")
    else:
        print("❌ OPENAI_API_KEY not found in environment")
        return False
    
    # Test Settings import
    try:
        from src.resume_ai.core.config import Settings
        settings = Settings()
        
        print(f"✅ Settings loaded successfully")
        print(f"✅ OpenAI model: {settings.openai.model}")
        
        if settings.openai.api_key:
            print(f"✅ OpenAI API key loaded (ending with: ...{settings.openai.api_key[-4:]})")
            return True
        else:
            print(f"❌ OpenAI API key not loaded in settings")
            return False
            
    except Exception as e:
        print(f"❌ Failed to load settings: {e}")
        return False

def test_openai_connection():
    """Test actual OpenAI API connection."""
    print("\n🌐 Testing OpenAI API Connection...")
    
    try:
        from src.resume_ai.services.llm import OpenAIService
        
        # Create service
        service = OpenAIService()
        print("✅ OpenAI service created")
        
        # Test simple completion
        messages = [{"role": "user", "content": "Say 'Hello, this is a test!'"}]
        response = service._make_completion_request(messages)
        
        print(f"✅ API call successful!")
        print(f"   Response: {response.content[:50]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ OpenAI API test failed: {e}")
        return False

def main():
    """Main test function."""
    print("Resume AI Configuration and API Test")
    print("=" * 50)
    
    # Test configuration
    config_ok = test_config()
    if not config_ok:
        print("\n❌ Configuration test failed")
        return False
    
    # Test API connection
    api_ok = test_openai_connection()
    if not api_ok:
        print("\n❌ API connection test failed")
        return False
    
    print("\n🎉 ALL TESTS PASSED!")
    print("Your OpenAI integration is working correctly.")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
