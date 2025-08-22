"""
简化版ThreadSupervisor - 基于测试结果的修复版本
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Union

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.runnables import RunnableConfig

from ..core.logging import get_logger
from ..schemas.threads import (
    ThreadState,
    ThreadStage,
    MessageRole,
    WorkerType,
    CommandType,
    create_user_message,
    create_assistant_message,
    create_supervisor_message
)
from ..core.exceptions import WorkflowError

logger = get_logger(__name__)


class SimplifiedThreadSupervisor:
    """
    简化版ThreadSupervisor - 基于OpenAI+LangGraph测试成功的版本
    
    移除了复杂的状态管理，专注于基础对话功能
    """
    
    def __init__(
        self,
        checkpointer: BaseCheckpointSaver,
        store = None,
        enable_human_in_loop: bool = False  # 暂时关闭HITL
    ):
        self.checkpointer = checkpointer
        self.store = store
        self.enable_human_in_loop = enable_human_in_loop
        
        # 创建简化的工作流
        try:
            self.workflow_graph = self._build_simple_workflow()
            self.compiled_graph = self._compile_workflow()
            logger.info("SimplifiedThreadSupervisor初始化成功")
        except Exception as e:
            logger.error(f"ThreadSupervisor初始化失败: {str(e)}")
            raise WorkflowError(f"ThreadSupervisor初始化失败: {str(e)}")
    
    def _build_simple_workflow(self):
        """构建简化的工作流"""
        from typing_extensions import TypedDict
        
        class SimpleState(TypedDict):
            thread_id: str
            messages: List[Dict[str, Any]]
            current_stage: str
            waiting_for_user: bool
            last_response: str
        
        def chat_node(state: SimpleState):
            """简单的聊天节点"""
            try:
                # 获取最后一条用户消息
                messages = state.get("messages", [])
                if not messages:
                    return state
                
                last_message = messages[-1]
                if last_message.get("role") != "user":
                    return state
                
                # 调用OpenAI
                import os
                
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    response = "抱歉，AI服务暂时不可用。"
                else:
                    try:
                        client = AsyncOpenAI(api_key=api_key)
                        
                        # 准备消息历史
                        openai_messages = []
                        for msg in messages[-5:]:  # 只取最近5条消息
                            if msg.get("role") in ["user", "assistant"]:
                                openai_messages.append({
                                    "role": msg["role"],
                                    "content": msg["content"]
                                })
                        
                        # 如果没有消息历史，添加系统消息
                        if not openai_messages:
                            openai_messages = [
                                {"role": "user", "content": last_message["content"]}
                            ]
                        
                        # 简化的同步调用（使用OpenAI同步客户端）
                        from openai import OpenAI
                        sync_client = OpenAI(api_key=api_key)
                        
                        openai_response = sync_client.chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=openai_messages,
                            max_tokens=200,
                            temperature=0.1
                        )
                        
                        response = openai_response.choices[0].message.content
                        
                    except Exception as e:
                        logger.error(f"OpenAI调用失败: {e}")
                        response = f"抱歉，处理您的请求时出现了问题: {str(e)}"
                
                # 创建助手回复
                assistant_message = {
                    "id": f"msg_{datetime.utcnow().isoformat()}",
                    "role": "assistant",
                    "content": response,
                    "timestamp": datetime.utcnow().isoformat(),
                    "metadata": {"source": "simplified_supervisor"}
                }
                
                # 更新状态
                updated_messages = messages + [assistant_message]
                
                return {
                    "messages": updated_messages,
                    "last_response": response,
                    "current_stage": "waiting_for_resume",
                    "waiting_for_user": True
                }
                
            except Exception as e:
                logger.error(f"聊天节点错误: {str(e)}")
                error_message = {
                    "id": f"msg_{datetime.utcnow().isoformat()}",
                    "role": "assistant",
                    "content": f"抱歉，处理时出现错误: {str(e)}",
                    "timestamp": datetime.utcnow().isoformat(),
                    "metadata": {"source": "error", "error": str(e)}
                }
                
                return {
                    "messages": state.get("messages", []) + [error_message],
                    "last_response": f"错误: {str(e)}",
                    "current_stage": "failed",
                    "waiting_for_user": True
                }
        
        # 构建工作流图
        workflow = StateGraph(SimpleState)
        workflow.add_node("chat", chat_node)
        workflow.set_entry_point("chat")
        workflow.add_edge("chat", END)
        
        return workflow
    
    def _compile_workflow(self):
        """编译工作流"""
        try:
            compiled = self.workflow_graph.compile(
                checkpointer=self.checkpointer,
                debug=False
            )
            
            logger.info("简化工作流编译成功")
            return compiled
            
        except Exception as e:
            logger.error(f"工作流编译失败: {str(e)}")
            raise WorkflowError(f"工作流编译失败: {str(e)}")
    
    async def initialize_thread(self, thread_id: str, initial_state: Dict[str, Any]):
        """初始化线程"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # 简化的初始状态
            simple_state = {
                "thread_id": thread_id,
                "messages": initial_state.get("messages", []),
                "current_stage": "initialized",
                "waiting_for_user": True,
                "last_response": ""
            }
            
            result = await self.compiled_graph.ainvoke(simple_state, config=config)
            logger.info(f"线程 {thread_id} 初始化成功")
            return result
            
        except Exception as e:
            logger.error(f"线程初始化失败 {thread_id}: {str(e)}")
            raise WorkflowError(f"线程初始化失败: {str(e)}")
    
    async def process_message(
        self,
        thread_id: str,
        message: str,
        attachments: List[Any] = None,
        command_hint = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """处理用户消息"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # 创建用户消息
            user_message = {
                "id": f"msg_{datetime.utcnow().isoformat()}",
                "role": "user",
                "content": message,
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": metadata or {},
                "attachments": attachments or []
            }
            
            # 获取当前状态
            try:
                current_state = await self.compiled_graph.aget_state(config)
                existing_messages = current_state.values.get("messages", [])
            except:
                existing_messages = []
            
            # 准备输入状态
            input_state = {
                "thread_id": thread_id,
                "messages": existing_messages + [user_message],
                "current_stage": "processing",
                "waiting_for_user": False,
                "last_response": ""
            }
            
            # 处理消息
            result = await self.compiled_graph.ainvoke(input_state, config=config)
            
            logger.info(f"消息处理成功 {thread_id}")
            return result
            
        except Exception as e:
            logger.error(f"消息处理失败 {thread_id}: {str(e)}")
            raise WorkflowError(f"消息处理失败: {str(e)}")
    
    async def get_thread_state(self, thread_id: str):
        """获取线程状态"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            state = await self.compiled_graph.aget_state(config)
            return state.values
            
        except Exception as e:
            logger.error(f"获取线程状态失败 {thread_id}: {str(e)}")
            raise WorkflowError(f"获取线程状态失败: {str(e)}")


# 为了兼容性，创建别名
ThreadSupervisor = SimplifiedThreadSupervisor
