#!/usr/bin/env python3
"""
测试PostgreSQL连接的不同方式
"""

import asyncio
import os
from dotenv import load_dotenv
load_dotenv()

async def test_async_postgres():
    """测试AsyncPG直接连接"""
    print("🔧 测试AsyncPG直接连接")
    
    try:
        import asyncpg
        
        # 从环境变量获取连接信息
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:password@postgres:5432/resume_ai")
        
        # 解析URL
        if "postgresql+asyncpg://" in db_url:
            db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        
        print(f"  🔗 连接URL: {db_url.split('@')[0]}@...")
        
        # 尝试连接
        conn = await asyncpg.connect(db_url)
        
        # 测试简单查询
        result = await conn.fetchval("SELECT version()")
        print(f"  ✅ PostgreSQL版本: {result[:50]}...")
        
        await conn.close()
        return True
        
    except Exception as e:
        print(f"  ❌ AsyncPG连接失败: {e}")
        return False

async def test_sqlalchemy_async():
    """测试SQLAlchemy异步连接"""
    print("\n🔧 测试SQLAlchemy异步连接")
    
    try:
        from sqlalchemy.ext.asyncio import create_async_engine
        
        db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:password@postgres:5432/resume_ai")
        print(f"  🔗 SQLAlchemy URL: {db_url.split('@')[0]}@...")
        
        engine = create_async_engine(db_url)
        
        async with engine.begin() as conn:
            result = await conn.execute("SELECT version()")
            version = result.scalar()
            print(f"  ✅ SQLAlchemy连接成功: {version[:50]}...")
        
        await engine.dispose()
        return True
        
    except Exception as e:
        print(f"  ❌ SQLAlchemy连接失败: {e}")
        return False

async def test_memory_checkpointer():
    """测试内存检查点保存器（作为后备方案）"""
    print("\n🔧 测试内存检查点保存器")
    
    try:
        from langgraph.checkpoint.memory import MemorySaver
        from langgraph.graph import StateGraph, END
        from typing_extensions import TypedDict
        
        class TestState(TypedDict):
            message: str
            count: int
        
        def test_node(state: TestState):
            return {
                "message": f"处理: {state['message']}",
                "count": state.get("count", 0) + 1
            }
        
        # 创建工作流
        workflow = StateGraph(TestState)
        workflow.add_node("test", test_node)
        workflow.set_entry_point("test")
        workflow.add_edge("test", END)
        
        # 使用内存检查点保存器
        memory_saver = MemorySaver()
        app = workflow.compile(checkpointer=memory_saver)
        
        # 测试执行
        from langchain_core.runnables import RunnableConfig
        config = RunnableConfig(configurable={"thread_id": "test_memory_123"})
        
        result = await app.ainvoke({
            "message": "测试内存持久化",
            "count": 0
        }, config=config)
        
        print(f"  ✅ 内存检查点测试成功: {result}")
        
        # 测试状态恢复
        state = await app.aget_state(config)
        print(f"  ✅ 状态恢复成功: {state.values}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 内存检查点测试失败: {e}")
        return False

async def test_without_checkpointer():
    """测试不使用检查点保存器的LangGraph"""
    print("\n🔧 测试无检查点保存器的LangGraph")
    
    try:
        from langgraph.graph import StateGraph, END
        from typing_extensions import TypedDict
        from openai import AsyncOpenAI
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("  ❌ 缺少API密钥")
            return False
        
        client = AsyncOpenAI(api_key=api_key)
        
        class SimpleState(TypedDict):
            user_message: str
            ai_response: str
        
        async def openai_node(state: SimpleState):
            try:
                response = await client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "user", "content": state["user_message"]}
                    ],
                    max_tokens=30
                )
                
                return {
                    "ai_response": response.choices[0].message.content
                }
                
            except Exception as e:
                return {
                    "ai_response": f"错误: {str(e)}"
                }
        
        # 创建无检查点的工作流
        workflow = StateGraph(SimpleState)
        workflow.add_node("chat", openai_node)
        workflow.set_entry_point("chat")
        workflow.add_edge("chat", END)
        
        # 编译（无检查点）
        app = workflow.compile()
        
        # 测试执行
        result = await app.ainvoke({
            "user_message": "简短回答：什么是人工智能？",
            "ai_response": ""
        })
        
        print(f"  ✅ 无检查点LangGraph测试成功!")
        print(f"     用户: {result['user_message']}")
        print(f"     AI: {result['ai_response']}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 无检查点测试失败: {e}")
        return False

async def main():
    """运行PostgreSQL连接测试"""
    
    print("🚀 PostgreSQL连接和LangGraph持久化测试")
    print("=" * 60)
    
    tests = [
        ("AsyncPG直接连接", test_async_postgres),
        ("SQLAlchemy异步连接", test_sqlalchemy_async),
        ("内存检查点保存器", test_memory_checkpointer),
        ("无检查点LangGraph", test_without_checkpointer)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        success = await test_func()
        results.append((test_name, success))
    
    print(f"\n{'='*60}")
    print("📊 测试结果")
    print("=" * 60)
    
    for test_name, success in results:
        status = "✅ 通过" if success else "❌ 失败"
        print(f"  {test_name}: {status}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    print(f"\n🎯 结果: {passed}/{total} 测试通过")
    
    # 分析结果
    if results[0][1] or results[1][1]:  # 如果数据库连接成功
        print("🎉 数据库连接正常！可以使用PostgreSQL持久化。")
    elif results[2][1]:  # 如果内存检查点成功
        print("⚠️ 数据库连接失败，但可以使用内存检查点作为后备方案。")
    elif results[3][1]:  # 如果无检查点成功
        print("⚠️ 持久化功能有问题，但基础LangGraph功能正常。")
    else:
        print("💥 多个组件都有问题。")
    
    return passed >= 2

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)