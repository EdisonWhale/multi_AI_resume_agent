#!/usr/bin/env python3
"""
测试OpenAI API与LangGraph的基础连接
Test basic OpenAI API connection with LangGraph
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "src"))

async def test_openai_connection():
    """测试OpenAI API连接"""
    
    print("🔧 测试OpenAI API连接")
    print("=" * 40)
    
    try:
        # 检查环境变量
        print("1️⃣ 检查OpenAI API密钥...")
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("❌ OPENAI_API_KEY 环境变量未设置")
            return False
        
        print(f"✅ API密钥已设置 (前8位: {api_key[:8]}...)")
        
        # 测试OpenAI客户端创建
        print("2️⃣ 创建OpenAI客户端...")
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=api_key)
            print("✅ OpenAI客户端创建成功")
        except Exception as e:
            print(f"❌ OpenAI客户端创建失败: {e}")
            return False
        
        # 测试简单的API调用
        print("3️⃣ 测试基础API调用...")
        try:
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "user", "content": "Say hello in one word"}
                ],
                max_tokens=10,
                temperature=0.1
            )
            
            message = response.choices[0].message.content
            print(f"✅ API调用成功: {message}")
            
        except Exception as e:
            print(f"❌ API调用失败: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ OpenAI连接测试失败: {e}")
        return False


async def test_langgraph_basic():
    """测试LangGraph基础功能"""
    
    print("\n🔧 测试LangGraph基础功能")
    print("=" * 40)
    
    try:
        # 测试LangGraph导入
        print("1️⃣ 测试LangGraph导入...")
        try:
            from langgraph.graph import StateGraph, END
            from typing_extensions import TypedDict
            print("✅ LangGraph导入成功")
        except Exception as e:
            print(f"❌ LangGraph导入失败: {e}")
            return False
        
        # 创建简单的状态定义
        print("2️⃣ 创建状态定义...")
        try:
            class SimpleState(TypedDict):
                message: str
                count: int
            
            print("✅ 状态定义创建成功")
        except Exception as e:
            print(f"❌ 状态定义创建失败: {e}")
            return False
        
        # 创建简单的图
        print("3️⃣ 创建简单的工作流图...")
        try:
            def simple_node(state: SimpleState):
                return {
                    "message": f"处理了: {state['message']}",
                    "count": state.get("count", 0) + 1
                }
            
            workflow = StateGraph(SimpleState)
            workflow.add_node("process", simple_node)
            workflow.set_entry_point("process")
            workflow.add_edge("process", END)
            
            print("✅ 工作流图创建成功")
        except Exception as e:
            print(f"❌ 工作流图创建失败: {e}")
            return False
        
        # 编译图
        print("4️⃣ 编译工作流图...")
        try:
            app = workflow.compile()
            print("✅ 工作流图编译成功")
        except Exception as e:
            print(f"❌ 工作流图编译失败: {e}")
            return False
        
        # 测试执行
        print("5️⃣ 测试工作流执行...")
        try:
            result = await app.ainvoke({"message": "测试消息", "count": 0})
            print(f"✅ 工作流执行成功: {result}")
        except Exception as e:
            print(f"❌ 工作流执行失败: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ LangGraph基础测试失败: {e}")
        return False


async def test_openai_with_langgraph():
    """测试OpenAI与LangGraph的集成"""
    
    print("\n🔧 测试OpenAI与LangGraph集成")
    print("=" * 40)
    
    try:
        from langgraph.graph import StateGraph, END
        from typing_extensions import TypedDict
        from openai import AsyncOpenAI
        
        # 获取API密钥
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("❌ 需要OPENAI_API_KEY环境变量")
            return False
        
        client = AsyncOpenAI(api_key=api_key)
        
        # 定义状态
        print("1️⃣ 定义对话状态...")
        class ChatState(TypedDict):
            messages: list
            response: str
        
        # 定义调用OpenAI的节点
        print("2️⃣ 创建OpenAI调用节点...")
        async def call_openai(state: ChatState):
            try:
                # 准备消息
                messages = state.get("messages", [])
                if not messages:
                    messages = [{"role": "user", "content": "Hello"}]
                
                # 调用OpenAI
                response = await client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    max_tokens=50,
                    temperature=0.1
                )
                
                assistant_message = response.choices[0].message.content
                
                return {
                    "messages": messages + [{"role": "assistant", "content": assistant_message}],
                    "response": assistant_message
                }
                
            except Exception as e:
                print(f"OpenAI调用错误: {e}")
                return {
                    "messages": state.get("messages", []),
                    "response": f"错误: {str(e)}"
                }
        
        # 创建工作流
        print("3️⃣ 创建集成工作流...")
        workflow = StateGraph(ChatState)
        workflow.add_node("chat", call_openai)
        workflow.set_entry_point("chat")
        workflow.add_edge("chat", END)
        
        # 编译
        print("4️⃣ 编译集成工作流...")
        app = workflow.compile()
        
        # 测试执行
        print("5️⃣ 测试集成执行...")
        result = await app.ainvoke({
            "messages": [{"role": "user", "content": "请用中文说一句话"}],
            "response": ""
        })
        
        print(f"✅ 集成测试成功!")
        print(f"   用户消息: {result['messages'][0]['content']}")
        print(f"   AI响应: {result['response']}")
        
        return True
        
    except Exception as e:
        print(f"❌ OpenAI-LangGraph集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_postgres_checkpointer():
    """测试PostgreSQL检查点保存器"""
    
    print("\n🔧 测试PostgreSQL检查点保存器")
    print("=" * 40)
    
    try:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from langgraph.graph import StateGraph, END
        from typing_extensions import TypedDict
        
        # 导入配置
        print("1️⃣ 导入配置...")
        from resume_ai.core.config import settings
        
        # 创建状态
        class TestState(TypedDict):
            counter: int
            message: str
        
        # 创建节点
        def increment_node(state: TestState):
            return {
                "counter": state.get("counter", 0) + 1,
                "message": f"计数器: {state.get('counter', 0) + 1}"
            }
        
        # 创建工作流
        print("2️⃣ 创建带检查点的工作流...")
        workflow = StateGraph(TestState)
        workflow.add_node("increment", increment_node)
        workflow.set_entry_point("increment")
        workflow.add_edge("increment", END)
        
        # 创建PostgreSQL检查点保存器
        print("3️⃣ 创建PostgreSQL检查点保存器...")
        async_url = settings.database.url
        if "postgresql+asyncpg://" in async_url:
            async_url = async_url.replace("postgresql+asyncpg://", "postgresql://")
        
        checkpointer = AsyncPostgresSaver.from_conn_string(async_url)
        
        # 编译带检查点的工作流
        print("4️⃣ 编译带检查点的工作流...")
        app = workflow.compile(checkpointer=checkpointer)
        
        # 测试执行
        print("5️⃣ 测试检查点执行...")
        from langchain_core.runnables import RunnableConfig
        
        config = RunnableConfig(configurable={"thread_id": "test_thread_123"})
        
        result = await app.ainvoke(
            {"counter": 0, "message": "开始"}, 
            config=config
        )
        
        print(f"✅ 检查点测试成功!")
        print(f"   结果: {result}")
        
        # 测试状态恢复
        print("6️⃣ 测试状态恢复...")
        state = await app.aget_state(config)
        print(f"✅ 状态恢复成功: {state.values}")
        
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL检查点测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """运行所有测试"""
    
    print("🚀 OpenAI + LangGraph 集成测试套件")
    print("=" * 50)
    
    tests = [
        ("OpenAI API连接", test_openai_connection),
        ("LangGraph基础功能", test_langgraph_basic),
        ("OpenAI与LangGraph集成", test_openai_with_langgraph),
        ("PostgreSQL检查点保存器", test_postgres_checkpointer)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            success = await test_func()
            results[test_name] = success
            if success:
                print(f"✅ {test_name} 测试通过")
            else:
                print(f"❌ {test_name} 测试失败")
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")
            results[test_name] = False
    
    # 总结
    print(f"\n{'='*50}")
    print("📊 测试结果总结")
    print("=" * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, success in results.items():
        status = "✅ 通过" if success else "❌ 失败"
        print(f"   {test_name}: {status}")
    
    print(f"\n🎯 总体结果: {passed}/{total} 测试通过")
    
    if passed == total:
        print("🎉 所有测试都通过了！OpenAI + LangGraph 集成正常工作。")
    elif passed > 0:
        print("⚠️ 部分测试通过。需要修复失败的组件。")
    else:
        print("💥 所有测试都失败了。需要检查基础配置。")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)