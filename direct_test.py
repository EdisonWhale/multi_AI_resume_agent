#!/usr/bin/env python3
"""
Direct test of OpenAI integration without full config system.
"""

import os
import sys
from pathlib import Path

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Loaded .env file")
except ImportError:
    print("⚠️  python-dotenv not available")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_openai_direct():
    """Test OpenAI directly."""
    print("\n🌐 Testing OpenAI API Connection...")
    
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        print("❌ No OPENAI_API_KEY found")
        return False
    
    print(f"✅ API key found (ending with: ...{api_key[-4:]})")
    
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key)
        
        # Test simple completion
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Say 'Hello, this is a test!'"}],
            max_tokens=50
        )
        
        print(f"✅ API call successful!")
        print(f"   Response: {response.choices[0].message.content}")
        print(f"   Tokens used: {response.usage.total_tokens}")
        
        return True
        
    except Exception as e:
        print(f"❌ OpenAI API test failed: {e}")
        return False

def test_agents():
    """Test agent initialization."""
    print("\n🤖 Testing Agent Initialization...")
    
    try:
        # Set environment for OpenAI
        os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", "")
        
        from src.resume_ai.services.llm import OpenAIService
        
        # Test service creation
        service = OpenAIService(
            api_key=os.getenv("OPENAI_API_KEY", ""),
            model="gpt-4o"
        )
        print("✅ OpenAI service created")
        
        # Test agents
        from src.resume_ai.agents.ats.agent import ATSAgent
        from src.resume_ai.agents.hr.agent import HRAgent
        
        ats_agent = ATSAgent()
        hr_agent = HRAgent()
        
        print("✅ ATS and HR agents created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Agent initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function."""
    print("Direct OpenAI and Agent Test")
    print("=" * 40)
    
    # Test OpenAI directly
    openai_ok = test_openai_direct()
    if not openai_ok:
        return False
    
    # Test agents
    agents_ok = test_agents()
    if not agents_ok:
        return False
    
    print("\n🎉 ALL TESTS PASSED!")
    print("OpenAI integration and agents are working correctly.")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
