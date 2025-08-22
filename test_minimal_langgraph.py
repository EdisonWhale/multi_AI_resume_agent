#!/usr/bin/env python3
"""
Minimal test to debug LangGraph integration issues.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "src"))

async def test_direct_langgraph():
    """Test LangGraph components directly."""
    
    print("🔧 Direct LangGraph Integration Test")
    print("=" * 40)
    
    try:
        # Test 1: Basic imports
        print("1️⃣ Testing imports...")
        from resume_ai.core.dependencies import get_postgres_saver
        from resume_ai.workflows.thread_supervisor import ThreadSupervisor
        from resume_ai.schemas.threads import create_initial_thread_state
        print("✅ Imports successful")
        
        # Test 2: PostgresSaver creation
        print("2️⃣ Testing PostgresSaver...")
        try:
            saver = await get_postgres_saver()
            print(f"✅ PostgresSaver created: {type(saver)}")
        except Exception as e:
            print(f"❌ PostgresSaver failed: {e}")
            return False
        
        # Test 3: ThreadSupervisor creation
        print("3️⃣ Testing ThreadSupervisor...")
        try:
            supervisor = ThreadSupervisor(
                checkpointer=saver,
                store=None,
                enable_human_in_loop=False
            )
            print("✅ ThreadSupervisor created successfully")
            print(f"   Compiled graph: {supervisor.compiled_graph is not None}")
        except Exception as e:
            print(f"❌ ThreadSupervisor failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 4: Thread state creation
        print("4️⃣ Testing thread state...")
        try:
            initial_state = create_initial_thread_state(
                thread_id="test_direct_123",
                user_id="test_user"
            )
            print(f"✅ Thread state created with {len(initial_state['messages'])} messages")
        except Exception as e:
            print(f"❌ Thread state creation failed: {e}")
            return False
        
        # Test 5: Thread initialization
        print("5️⃣ Testing thread initialization...")
        try:
            result = await supervisor.initialize_thread(
                thread_id="test_direct_123",
                initial_state=initial_state
            )
            print(f"✅ Thread initialized successfully")
            print(f"   Result type: {type(result)}")
            print(f"   Result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
        except Exception as e:
            print(f"❌ Thread initialization failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 6: Simple message processing
        print("6️⃣ Testing message processing...")
        try:
            result = await supervisor.process_message(
                thread_id="test_direct_123",
                message="Hello, test message",
                attachments=[],
                command_hint=None,
                metadata={"test": True}
            )
            print(f"✅ Message processed successfully")
            print(f"   Result type: {type(result)}")
            if isinstance(result, dict):
                print(f"   Current stage: {result.get('current_stage')}")
                print(f"   Message count: {len(result.get('messages', []))}")
        except Exception as e:
            print(f"❌ Message processing failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        print("\n🎉 ALL DIRECT TESTS PASSED!")
        print("This means LangGraph integration is working correctly.")
        print("The issue might be in the API layer or error handling.")
        return True
        
    except Exception as e:
        print(f"❌ Direct test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_direct_langgraph())
    if success:
        print("\n✅ LangGraph integration is working!")
        print("Check API layer and error handling for remaining issues.")
    else:
        print("\n❌ LangGraph integration needs more fixes.")
    exit(0 if success else 1)