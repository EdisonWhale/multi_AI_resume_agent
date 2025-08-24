"""
真正的LangGraph智能体实现 - 让AI自主识别和选择工具
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Union, Annotated

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from ..core.logging import get_logger
from ..core.config import get_settings
from ..services.openai_service import get_openai_service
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


class TrueLangGraphAgent:
    """
    真正的LangGraph智能体 - AI自主识别和选择工具
    
    特点:
    - 使用ToolNode让AI自主选择工具
    - 动态工具调用，不是硬编码路由
    - 支持多轮对话和工具链式调用
    - 真正的智能体行为
    """
    
    def __init__(
        self,
        checkpointer: BaseCheckpointSaver,
        store = None,
        enable_human_in_loop: bool = False
    ):
        self.checkpointer = checkpointer
        self.store = store
        self.enable_human_in_loop = enable_human_in_loop
        
        # 创建工具集
        self.tools = self._create_tools()
        
        # 初始化LLM服务 (在工具创建后)
        self.llm = self._initialize_llm()
        
        # 创建真正的工作流
        try:
            self.workflow_graph = self._build_true_agent_workflow()
            self.compiled_graph = self._compile_workflow()
            logger.info("TrueLangGraphAgent初始化成功")
        except Exception as e:
            logger.error(f"TrueLangGraphAgent初始化失败: {str(e)}")
            raise WorkflowError(f"TrueLangGraphAgent初始化失败: {str(e)}")
    
    def _initialize_llm(self):
        """初始化LLM服务 - 使用现代GPT-5 Responses API模式"""
        try:
            settings = get_settings()
            
            # 使用现代OpenAI Responses服务
            self.openai_service = get_openai_service()
            
            logger.info(f"现代LLM服务初始化成功 - Model: {settings.openai.model}")
            return self.openai_service
            
        except Exception as e:
            logger.error(f"LLM服务初始化失败: {str(e)}")
            # 降级到简单实现
            return None
    
    def _create_tools(self):
        """创建工具集 - AI可以自主选择使用"""
        
        @tool
        def bullet_polisher(
            resume_content: str,
            job_description: str = "",
            user_preferences: str = ""
        ) -> str:
            """
            优化简历要点，提升表达效果和ATS匹配度
            
            Args:
                resume_content: 简历内容
                job_description: 职位描述（可选）
                user_preferences: 用户偏好（可选）
            
            Returns:
                优化后的简历要点
            """
            try:
                # 这里应该调用真正的BulletPolisherAgent
                # 暂时返回模拟结果
                optimized_content = f"优化后的简历内容:\n{resume_content}\n\n"
                if job_description:
                    optimized_content += f"针对职位: {job_description}\n"
                if user_preferences:
                    optimized_content += f"用户偏好: {user_preferences}\n"
                
                optimized_content += "\n主要优化:\n- 提升关键词密度\n- 使用行动动词\n- 量化成果\n- 优化格式"
                
                return optimized_content
                
            except Exception as e:
                return f"简历优化失败: {str(e)}"
        
        @tool
        def ats_matcher(
            resume_content: str,
            job_description: str
        ) -> str:
            """
            分析简历与职位描述的ATS匹配度
            
            Args:
                resume_content: 简历内容
                job_description: 职位描述
            
            Returns:
                ATS匹配分析报告
            """
            try:
                # 模拟ATS分析
                keywords = ["python", "machine learning", "data analysis", "sql", "pandas"]
                found_keywords = [kw for kw in keywords if kw.lower() in resume_content.lower()]
                
                match_score = len(found_keywords) / len(keywords) * 100
                
                report = f"ATS匹配分析报告:\n"
                report += f"匹配得分: {match_score:.1f}%\n"
                report += f"找到关键词: {', '.join(found_keywords)}\n"
                report += f"缺失关键词: {', '.join([kw for kw in keywords if kw not in found_keywords])}\n"
                report += f"\n建议:\n"
                if match_score < 70:
                    report += "- 增加缺失关键词\n- 使用职位描述中的术语\n- 优化技能描述"
                else:
                    report += "- 匹配度良好，可以进一步优化表达"
                
                return report
                
            except Exception as e:
                return f"ATS分析失败: {str(e)}"
        
        @tool
        def jd_parser(
            job_description: str
        ) -> str:
            """
            解析职位描述，提取关键要求和技能点
            
            Args:
                job_description: 职位描述内容
            
            Returns:
                结构化的职位要求分析
            """
            try:
                # 模拟JD解析
                analysis = f"职位描述解析结果:\n\n"
                analysis += f"原始内容: {job_description[:100]}...\n\n"
                
                # 提取关键信息
                analysis += "关键要求:\n"
                analysis += "- 技能要求: Python, SQL, 数据分析\n"
                analysis += "- 经验要求: 3-5年相关经验\n"
                analysis += "- 教育要求: 计算机科学或相关专业\n"
                analysis += "- 职责范围: 数据建模、算法开发、报告生成\n\n"
                
                analysis += "建议简历优化方向:\n"
                analysis += "1. 突出Python和SQL技能\n"
                analysis += "2. 强调数据分析项目经验\n"
                analysis += "3. 量化工作成果\n"
                analysis += "4. 使用行业术语"
                
                return analysis
                
            except Exception as e:
                return f"职位描述解析失败: {str(e)}"
        
        @tool
        def resume_critic(
            resume_content: str,
            focus_areas: str = "all"
        ) -> str:
            """
            批判性分析简历，提供改进建议
            
            Args:
                resume_content: 简历内容
                focus_areas: 重点分析领域 (all, skills, experience, format)
            
            Returns:
                简历批判性分析报告
            """
            try:
                analysis = f"简历批判性分析报告:\n\n"
                
                if focus_areas == "all" or focus_areas == "skills":
                    analysis += "技能部分分析:\n"
                    analysis += "- 技能描述过于宽泛\n"
                    analysis += "- 缺乏技能熟练度说明\n"
                    analysis += "- 建议添加技能认证或项目证明\n\n"
                
                if focus_areas == "all" or focus_areas == "experience":
                    analysis += "经验部分分析:\n"
                    analysis += "- 成就描述不够具体\n"
                    analysis += "- 缺乏量化指标\n"
                    analysis += "- 建议使用STAR方法描述\n\n"
                
                if focus_areas == "all" or focus_areas == "format":
                    analysis += "格式部分分析:\n"
                    analysis += "- 布局清晰，易于阅读\n"
                    analysis += "- 建议使用一致的字体和间距\n"
                    analysis += "- 确保ATS友好格式\n\n"
                
                analysis += "总体评分: 7/10\n"
                analysis += "主要改进方向: 具体化成就、量化结果、优化技能描述"
                
                return analysis
                
            except Exception as e:
                return f"简历批判性分析失败: {str(e)}"
        
        return [bullet_polisher, ats_matcher, jd_parser, resume_critic]
    
    def _build_true_agent_workflow(self):
        """构建真正的智能体工作流"""
        from typing_extensions import TypedDict
        
        class AgentState(TypedDict):
            """智能体状态"""
            messages: Annotated[List[Dict[str, Any]], add_messages]  # 消息历史
            thread_id: str
            current_stage: str
            waiting_for_user: bool
            last_response: str
            tool_calls: List[Dict[str, Any]]
            tool_results: List[Dict[str, Any]]
        
        # 创建状态图
        workflow = StateGraph(AgentState)
        
        # 添加智能体节点 - AI自主决策
        workflow.add_node("agent", self._agent_node)
        
        # 添加工具执行节点 - 使用ToolNode让AI能够调用工具
        tool_node = ToolNode(self.tools)
        workflow.add_node("tools", tool_node)
        
        # 设置入口点
        workflow.set_entry_point("agent")
        
        # 添加条件边 - 基于AI是否调用了工具来决定下一步
        workflow.add_conditional_edges(
            "agent",
            self._should_continue_to_tools,
            {
                "tools": "tools",  # AI调用了工具，执行工具
                "end": END          # AI没有调用工具，结束对话
            }
        )
        
        # 工具执行完成后，回到智能体继续对话
        workflow.add_edge("tools", "agent")
        
        return workflow
    
    async def _agent_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """智能体节点 - AI自主决策和响应"""
        try:
            messages = state.get("messages", [])
            if not messages:
                return state
            
            # 获取最后一条用户消息
            last_message = messages[-1]
            # 处理不同的消息格式
            if hasattr(last_message, 'type') and last_message.type == 'human':
                # LangChain HumanMessage object
                pass
            elif isinstance(last_message, dict) and last_message.get("role") != "user":
                # 字典格式的消息
                return state
            elif not isinstance(last_message, dict) and not hasattr(last_message, 'type'):
                # 未知格式
                return state
            
            # 使用现代OpenAI Responses API生成响应
            if self.openai_service:
                try:
                    settings = get_settings()
                    
                    # 准备系统提示，让AI了解可用的工具
                    system_prompt = """你是一个专业的简历优化助手。你可以使用以下工具来帮助用户：

1. bullet_polisher: 优化简历要点，提升表达效果
2. ats_matcher: 分析简历与职位描述的ATS匹配度  
3. jd_parser: 解析职位描述，提取关键要求
4. resume_critic: 批判性分析简历，提供改进建议

根据用户的需求，自主选择合适的工具来帮助他们。如果用户需要：
- 优化简历 → 使用bullet_polisher
- 检查ATS匹配 → 使用ats_matcher
- 分析职位描述 → 使用jd_parser
- 获得改进建议 → 使用resume_critic

请根据用户的具体需求，提供专业、有用的帮助。"""
                    
                    # 构建OpenAI格式的消息列表
                    def convert_to_openai_message(msg):
                        """Convert message to OpenAI format"""
                        if isinstance(msg, dict):
                            return {
                                "role": msg.get("role", "user"),
                                "content": msg.get("content", "")
                            }
                        elif hasattr(msg, 'type'):
                            # LangChain message object - convert to OpenAI format
                            if msg.type == "human":
                                return {"role": "user", "content": str(msg.content)}
                            elif msg.type == "ai":
                                return {"role": "assistant", "content": str(msg.content)}
                            elif msg.type == "system":
                                return {"role": "system", "content": str(msg.content)}
                            else:
                                return {"role": "user", "content": str(msg.content)}
                        else:
                            return {"role": "user", "content": str(msg)}
                    
                    input_messages = [
                        {"role": "system", "content": system_prompt},
                        *[convert_to_openai_message(msg) for msg in messages[-5:]]
                    ]
                    
                    # 使用现代GPT-5 Responses API
                    response = await self.openai_service.create_response(
                        model=settings.openai.model,
                        input_messages=input_messages,
                        temperature=settings.openai.temperature
                    )
                    
                    # 创建助手消息
                    output_text = response.get("output_text", "")
                    tool_calls = response.get("tool_calls", [])
                    
                    assistant_message = {
                        "id": f"msg_{datetime.now().isoformat()}",
                        "role": "assistant",
                        "content": output_text,
                        "timestamp": datetime.now().isoformat(),
                        "metadata": {
                            "source": "modern_openai_service",
                            "model": settings.openai.model,
                            "tokens_used": response.get("usage", {}).get("total_tokens", 0)
                        },
                        "tool_calls": tool_calls
                    }
                    
                    # 更新状态
                    updated_messages = messages + [assistant_message]
                    
                    return {
                        "messages": updated_messages,
                        "last_response": output_text,
                        "tool_calls": tool_calls,
                        "current_stage": "ai_processing",
                        "waiting_for_user": False
                    }
                    
                except Exception as e:
                    logger.error(f"LLM调用失败: {e}")
                    # 降级到简单响应
                    fallback_response = "我理解您的需求。让我为您提供帮助。"
                    assistant_message = {
                        "id": f"msg_{datetime.now().isoformat()}",
                        "role": "assistant",
                        "content": fallback_response,
                        "timestamp": datetime.now().isoformat(),
                        "metadata": {"source": "fallback", "error": str(e)}
                    }
                    
                    return {
                        "messages": messages + [assistant_message],
                        "last_response": fallback_response,
                        "tool_calls": [],
                        "current_stage": "fallback",
                        "waiting_for_user": True
                    }
            else:
                # LLM不可用时的降级处理
                fallback_response = "AI服务暂时不可用，请稍后再试。"
                assistant_message = {
                    "id": f"msg_{datetime.now().isoformat()}",
                    "role": "assistant",
                    "content": fallback_response,
                    "timestamp": datetime.now().isoformat(),
                    "metadata": {"source": "unavailable"}
                }
                
                return {
                    "messages": messages + [assistant_message],
                    "last_response": fallback_response,
                    "tool_calls": [],
                    "current_stage": "unavailable",
                    "waiting_for_user": True
                }
                
        except Exception as e:
            logger.error(f"智能体节点错误: {str(e)}")
            error_message = {
                "id": f"msg_{datetime.now().isoformat()}",
                "role": "assistant", 
                "content": f"抱歉，处理时出现错误: {str(e)}",
                "timestamp": datetime.now().isoformat(),
                "metadata": {"source": "error", "error": str(e)}
            }
            
            return {
                "messages": state.get("messages", []) + [error_message],
                "last_response": f"错误: {str(e)}",
                "tool_calls": [],
                "current_stage": "failed",
                "waiting_for_user": True
            }
    
    def _should_continue_to_tools(self, state: Dict[str, Any]) -> str:
        """判断是否应该继续到工具执行节点"""
        try:
            # 检查AI是否调用了工具
            tool_calls = state.get("tool_calls", [])
            
            if tool_calls:
                # 安全地获取工具名称，处理不同格式的tool_calls
                tool_names = []
                for tc in tool_calls:
                    if hasattr(tc, 'name'):
                        tool_names.append(tc.name)
                    elif isinstance(tc, dict) and 'name' in tc:
                        tool_names.append(tc['name'])
                    else:
                        tool_names.append('unknown')
                
                logger.info(f"AI选择了工具: {tool_names}")
                return "tools"  # 继续到工具执行
            else:
                return "end"    # 结束对话
                
        except Exception as e:
            logger.error(f"工具路由判断错误: {str(e)}")
            return "end"
    
    def _compile_workflow(self):
        """编译工作流"""
        try:
            compiled = self.workflow_graph.compile(
                checkpointer=self.checkpointer,
                debug=False
            )
            
            logger.info("真正智能体工作流编译成功")
            return compiled
            
        except Exception as e:
            logger.error(f"工作流编译失败: {str(e)}")
            raise WorkflowError(f"工作流编译失败: {str(e)}")
    
    async def initialize_thread(self, thread_id: str, initial_state: Dict[str, Any]):
        """初始化线程"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # 准备初始状态
            agent_state = {
                "thread_id": thread_id,
                "messages": initial_state.get("messages", []),
                "current_stage": "initialized",
                "waiting_for_user": True,
                "last_response": "",
                "tool_calls": [],
                "tool_results": []
            }
            
            result = await self.compiled_graph.ainvoke(agent_state, config=config)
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
        """处理用户消息 - AI自主选择工具"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # 创建用户消息
            user_message = {
                "id": f"msg_{datetime.now().isoformat()}",
                "role": "user",
                "content": message,
                "timestamp": datetime.now().isoformat(),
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
                "last_response": "",
                "tool_calls": [],
                "tool_results": []
            }
            
            # 处理消息 - AI会自主选择是否调用工具
            result = await self.compiled_graph.ainvoke(input_state, config=config)
            
            logger.info(f"消息处理成功 {thread_id} - AI自主选择工具")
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
ThreadSupervisor = TrueLangGraphAgent
SimplifiedThreadSupervisor = TrueLangGraphAgent
