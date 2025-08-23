#!/usr/bin/env python3
"""
Docker startup test for the modernized Resume AI application.

Tests that the application can start successfully in the Docker environment
without import errors or dependency issues.
"""

import sys
import os
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, 'src')

def test_core_imports():
    """Test that core modules can import successfully"""
    print("🔧 Testing Core Imports...")
    
    try:
        from resume_ai.core.config import get_settings
        settings = get_settings()
        print("   ✅ Core config loaded")
    except Exception as e:
        print(f"   ❌ Config failed: {e}")
        return False
    
    try:
        from resume_ai.core.logging import get_logger
        logger = get_logger(__name__)
        print("   ✅ Logging system loaded")
    except Exception as e:
        print(f"   ❌ Logging failed: {e}")
        return False
    
    try:
        from resume_ai.services.openai_service import OpenAIResponsesService
        print("   ✅ OpenAI service available")
    except Exception as e:
        print(f"   ❌ OpenAI service failed: {e}")
        return False
    
    return True


def test_workflow_imports():
    """Test that workflow components can import"""
    print("🚀 Testing Workflow Imports...")
    
    try:
        from resume_ai.workflows.modern_thread_supervisor import create_modern_thread_supervisor
        print("   ✅ Modern thread supervisor available")
    except Exception as e:
        print(f"   ❌ Thread supervisor failed: {e}")
        return False
    
    try:
        from resume_ai.schemas.threads import ThreadState, WorkerType
        print("   ✅ Thread schemas loaded")
    except Exception as e:
        print(f"   ❌ Schemas failed: {e}")
        return False
    
    return True


def test_api_imports():
    """Test that API components can import"""
    print("🌐 Testing API Imports...")
    
    try:
        from resume_ai.api.routes.threads import router
        print("   ✅ Threads router loaded")
    except Exception as e:
        print(f"   ❌ Threads router failed: {e}")
        return False
    
    try:
        from resume_ai.api.routes import api_router
        print("   ✅ API router loaded")  
    except Exception as e:
        print(f"   ❌ API router failed: {e}")
        return False
    
    try:
        from resume_ai.api.app import create_app
        print("   ✅ App factory loaded")
    except Exception as e:
        print(f"   ❌ App factory failed: {e}")
        return False
    
    return True


def test_app_creation():
    """Test that the FastAPI app can be created"""
    print("🎯 Testing App Creation...")
    
    try:
        from resume_ai.api.app import create_app
        app = create_app()
        
        print(f"   ✅ App created successfully")
        print(f"   ✅ Title: {app.title}")
        print(f"   ✅ Routes: {len(app.routes)} endpoints")
        
        # Check key endpoints exist
        route_paths = [route.path for route in app.routes]
        key_endpoints = ['/health', '/threads', '/docs']
        
        for endpoint in key_endpoints:
            if any(endpoint in path for path in route_paths):
                print(f"   ✅ {endpoint} endpoint available")
            else:
                print(f"   ⚠️  {endpoint} endpoint not found")
        
        return True
        
    except Exception as e:
        print(f"   ❌ App creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all startup tests"""
    print("🚀 Docker Startup Test for Resume AI")
    print(f"   Timestamp: {datetime.utcnow().isoformat()}")
    print("=" * 60)
    
    tests = [
        ("Core Imports", test_core_imports),
        ("Workflow Imports", test_workflow_imports), 
        ("API Imports", test_api_imports),
        ("App Creation", test_app_creation)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n🧪 Running {test_name}...")
        result = test_func()
        results.append((test_name, result))
    
    print("\n" + "=" * 60)
    print("📋 DOCKER STARTUP TEST SUMMARY")
    
    all_passed = True
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 ALL TESTS PASSED! Application ready for Docker deployment.")
        print("\n📝 Docker Commands:")
        print("   docker-compose up -d      # Start services") 
        print("   docker-compose logs api   # View application logs")
        print("   curl http://localhost:8000/health  # Test health endpoint")
        return 0
    else:
        print("❌ SOME TESTS FAILED! Please review the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)