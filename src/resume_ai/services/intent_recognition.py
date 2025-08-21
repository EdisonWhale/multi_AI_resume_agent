"""Intent recognition service for analyzing user messages in conversations."""

import re
import asyncio
from typing import Dict, List, Optional, Tuple
from datetime import datetime

from ..core.logging import get_logger
from ..schemas.conversation import (
    ConversationState,
    ConversationStage,
    UserIntent,
    ConversationMessage
)

logger = get_logger(__name__)


class IntentRecognitionService:
    """
    Service for analyzing user messages and determining user intent.
    
    Uses a combination of rule-based patterns, keyword matching, and context
    analysis to accurately identify what the user wants to do.
    """
    
    def __init__(self):
        """Initialize the intent recognition service."""
        
        # Intent patterns with confidence weights
        self.intent_patterns = {
            UserIntent.APPROVE_CHANGES: [
                (r"(?i)\b(同意|批准|应用|确认|好的|是的|yes|approve|apply|ok)\b", 0.8),
                (r"(?i)\b(全部应用|全部同意|都可以|没问题)\b", 0.9),
                (r"(?i)\b(继续|下一步|proceed|continue)\b", 0.7),
                (r"(?i)^(✅|👍|好|行|可以)$", 0.9),
            ],
            
            UserIntent.REJECT_CHANGES: [
                (r"(?i)\b(拒绝|不同意|取消|不要|no|reject|cancel|decline)\b", 0.8),
                (r"(?i)\b(不行|不可以|不好|不合适)\b", 0.8),
                (r"(?i)\b(重新|再来|restart|redo)\b", 0.7),
                (r"(?i)^(❌|👎|不|否)$", 0.9),
            ],
            
            UserIntent.REQUEST_MODIFICATIONS: [
                (r"(?i)\b(修改|调整|改变|优化|完善|improve|modify|adjust|change)\b", 0.8),
                (r"(?i)\b(部分|选择性|selective|partial)\b", 0.7),
                (r"(?i)\b(但是|不过|however|but)\b", 0.6),
                (r"(?i)\b(建议|希望|想要|能否|可以|suggest|recommend|want|could)\b", 0.7),
            ],
            
            UserIntent.ASK_QUESTION: [
                (r"(?i)\b(什么|怎么|为什么|如何|what|how|why|when|where)\b", 0.8),
                (r"(?i)\b(解释|说明|告诉我|explain|tell me|describe)\b", 0.8),
                (r"(?i).*\?", 0.7),
                (r"(?i)\b(帮助|help|assistance)\b", 0.7),
            ],
            
            UserIntent.UPLOAD_FILE: [
                (r"(?i)\b(上传|文件|简历|resume|upload|file)\b", 0.8),
                (r"(?i)\b(pdf|docx|doc|txt)\b", 0.7),
                (r"(?i)\b(这是我的|这是|here is|attached)\b", 0.7),
            ],
            
            UserIntent.GET_STATUS: [
                (r"(?i)\b(状态|进度|怎么样|如何|progress|status|how)\b", 0.8),
                (r"(?i)\b(到哪了|完成了吗|结束了吗|done|finished|completed)\b", 0.8),
                (r"(?i)\b(当前|现在|目前|current|now)\b", 0.6),
            ],
            
            UserIntent.PAUSE_WORKFLOW: [
                (r"(?i)\b(暂停|停止|等等|wait|pause|stop|hold)\b", 0.8),
                (r"(?i)\b(先不|稍等|later|postpone)\b", 0.7),
            ],
            
            UserIntent.RESTART_WORKFLOW: [
                (r"(?i)\b(重新开始|重新来|restart|begin again|start over)\b", 0.9),
                (r"(?i)\b(从头|重来|reset)\b", 0.8),
            ],
            
            UserIntent.CONTINUE_WORKFLOW: [
                (r"(?i)\b(继续|下一步|下个|next|continue|proceed)\b", 0.8),
                (r"(?i)\b(好了|完成|ready|done|finished)\b", 0.7),
                (r"(?i)\b(开始|start|begin)\b", 0.6),
            ],
        }
        
        # Context-based intent modifiers
        self.stage_context_weights = {
            ConversationStage.INITIALIZATION: {
                UserIntent.UPLOAD_FILE: 1.2,
                UserIntent.START_ANALYSIS: 1.1,
                UserIntent.ASK_QUESTION: 1.1,
            },
            ConversationStage.FILE_UPLOAD: {
                UserIntent.UPLOAD_FILE: 1.3,
                UserIntent.CONTINUE_WORKFLOW: 1.2,
            },
            ConversationStage.USER_APPROVAL: {
                UserIntent.APPROVE_CHANGES: 1.3,
                UserIntent.REJECT_CHANGES: 1.3,
                UserIntent.REQUEST_MODIFICATIONS: 1.2,
            },
            ConversationStage.COMPLETED: {
                UserIntent.RESTART_WORKFLOW: 1.2,
                UserIntent.GET_STATUS: 1.1,
            },
        }
        
        logger.info("Intent recognition service initialized")
    
    async def analyze_intent(
        self,
        message: str,
        conversation_context: ConversationState,
        conversation_stage: ConversationStage
    ) -> UserIntent:
        """
        Analyze user message and determine intent based on content and context.
        
        Args:
            message: User message content
            conversation_context: Current conversation state
            conversation_stage: Current stage of the conversation
            
        Returns:
            Detected user intent
        """
        
        try:
            # Normalize message
            normalized_message = self._normalize_message(message)
            
            # Calculate base intent scores
            intent_scores = await self._calculate_base_scores(normalized_message)
            
            # Apply contextual adjustments
            adjusted_scores = self._apply_context_adjustments(
                intent_scores, conversation_stage, conversation_context
            )
            
            # Apply conversation history analysis
            history_adjusted_scores = await self._analyze_conversation_history(
                adjusted_scores, conversation_context
            )
            
            # Select best intent
            best_intent = self._select_best_intent(history_adjusted_scores)
            
            logger.info(f"Intent detected: {best_intent.value} (message: '{message[:50]}...')")
            
            return best_intent
            
        except Exception as e:
            logger.error(f"Intent analysis failed: {str(e)}")
            return UserIntent.UNKNOWN
    
    def _normalize_message(self, message: str) -> str:
        """Normalize user message for analysis."""
        
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', message.strip())
        
        # Convert common emoji/symbols to text
        emoji_mapping = {
            '✅': '同意',
            '❌': '拒绝',
            '👍': '好的',
            '👎': '不好',
            '🔄': '重新',
            '⏸️': '暂停',
            '▶️': '继续',
            '❓': '问题',
            '❗': '重要',
        }
        
        for emoji, text in emoji_mapping.items():
            normalized = normalized.replace(emoji, f' {text} ')
        
        return normalized
    
    async def _calculate_base_scores(self, message: str) -> Dict[UserIntent, float]:
        """Calculate base intent scores using pattern matching."""
        
        scores = {}
        
        for intent, patterns in self.intent_patterns.items():
            max_score = 0.0
            
            for pattern, weight in patterns:
                matches = re.findall(pattern, message)
                if matches:
                    # Multiple matches increase confidence
                    match_score = weight * (1 + (len(matches) - 1) * 0.1)
                    max_score = max(max_score, match_score)
            
            scores[intent] = max_score
        
        return scores
    
    def _apply_context_adjustments(
        self,
        base_scores: Dict[UserIntent, float],
        stage: ConversationStage,
        context: ConversationState
    ) -> Dict[UserIntent, float]:
        """Apply contextual adjustments to intent scores."""
        
        adjusted_scores = base_scores.copy()
        
        # Apply stage-specific weights
        if stage in self.stage_context_weights:
            stage_weights = self.stage_context_weights[stage]
            for intent, multiplier in stage_weights.items():
                if intent in adjusted_scores:
                    adjusted_scores[intent] *= multiplier
        
        # Special context adjustments
        
        # If waiting for user input, boost relevant intents
        if context.get("waiting_for_user"):
            expected_input = context.get("expected_user_input", "")
            
            if expected_input == "approval_decision":
                adjusted_scores[UserIntent.APPROVE_CHANGES] *= 1.3
                adjusted_scores[UserIntent.REJECT_CHANGES] *= 1.3
                adjusted_scores[UserIntent.REQUEST_MODIFICATIONS] *= 1.2
            
            elif expected_input == "file_upload":
                adjusted_scores[UserIntent.UPLOAD_FILE] *= 1.5
                adjusted_scores[UserIntent.CONTINUE_WORKFLOW] *= 1.2
        
        # If there are pending approvals, boost approval-related intents
        if context.get("pending_approvals"):
            adjusted_scores[UserIntent.APPROVE_CHANGES] *= 1.2
            adjusted_scores[UserIntent.REJECT_CHANGES] *= 1.2
            adjusted_scores[UserIntent.REQUEST_MODIFICATIONS] *= 1.1
        
        # If there are errors, boost help and restart intents
        if context.get("error_messages"):
            adjusted_scores[UserIntent.ASK_QUESTION] *= 1.2
            adjusted_scores[UserIntent.RESTART_WORKFLOW] *= 1.1
        
        return adjusted_scores
    
    async def _analyze_conversation_history(
        self,
        scores: Dict[UserIntent, float],
        context: ConversationState
    ) -> Dict[UserIntent, float]:
        """Analyze conversation history for additional context."""
        
        adjusted_scores = scores.copy()
        
        messages = context.get("messages", [])
        if not messages:
            return adjusted_scores
        
        # Analyze recent messages (last 5)
        recent_messages = messages[-5:]
        
        # Count message types
        user_questions = sum(1 for msg in recent_messages 
                           if msg.role == "user" and "?" in msg.content)
        assistant_requests = sum(1 for msg in recent_messages 
                               if msg.role == "assistant" and msg.requires_user_input)
        
        # If user has been asking questions, boost question intent
        if user_questions > 1:
            adjusted_scores[UserIntent.ASK_QUESTION] *= 1.2
        
        # If assistant has been requesting input, boost relevant intents
        if assistant_requests > 0:
            last_assistant_msg = None
            for msg in reversed(recent_messages):
                if msg.role == "assistant" and msg.requires_user_input:
                    last_assistant_msg = msg
                    break
            
            if last_assistant_msg:
                expected_type = last_assistant_msg.expected_input_type
                
                if expected_type == "approval_decision":
                    adjusted_scores[UserIntent.APPROVE_CHANGES] *= 1.3
                    adjusted_scores[UserIntent.REJECT_CHANGES] *= 1.3
                elif expected_type == "file_upload":
                    adjusted_scores[UserIntent.UPLOAD_FILE] *= 1.4
        
        # Look for conversation patterns
        if len(messages) > 3:
            # If user has been consistently approving, boost approval
            recent_user_msgs = [msg for msg in recent_messages if msg.role == "user"]
            if len(recent_user_msgs) >= 2:
                approval_pattern = all(
                    any(keyword in msg.content.lower() 
                        for keyword in ["好", "是", "可以", "同意", "yes", "ok"])
                    for msg in recent_user_msgs[-2:]
                )
                
                if approval_pattern:
                    adjusted_scores[UserIntent.APPROVE_CHANGES] *= 1.1
        
        return adjusted_scores
    
    def _select_best_intent(self, scores: Dict[UserIntent, float]) -> UserIntent:
        """Select the intent with the highest score."""
        
        if not scores:
            return UserIntent.UNKNOWN
        
        # Filter out intents with very low scores
        filtered_scores = {intent: score for intent, score in scores.items() 
                          if score >= 0.3}
        
        if not filtered_scores:
            return UserIntent.UNKNOWN
        
        # Get the highest scoring intent
        best_intent = max(filtered_scores.items(), key=lambda x: x[1])
        
        # Require minimum confidence threshold
        if best_intent[1] < 0.5:
            return UserIntent.UNKNOWN
        
        return best_intent[0]
    
    async def get_intent_confidence(
        self,
        message: str,
        conversation_context: ConversationState,
        conversation_stage: ConversationStage
    ) -> Dict[UserIntent, float]:
        """
        Get confidence scores for all intents.
        
        Useful for debugging and understanding intent detection.
        """
        
        try:
            normalized_message = self._normalize_message(message)
            base_scores = await self._calculate_base_scores(normalized_message)
            adjusted_scores = self._apply_context_adjustments(
                base_scores, conversation_stage, conversation_context
            )
            final_scores = await self._analyze_conversation_history(
                adjusted_scores, conversation_context
            )
            
            return final_scores
            
        except Exception as e:
            logger.error(f"Intent confidence calculation failed: {str(e)}")
            return {}
    
    def extract_entities(self, message: str, intent: UserIntent) -> Dict[str, any]:
        """
        Extract relevant entities from user message based on detected intent.
        
        Args:
            message: User message content
            intent: Detected user intent
            
        Returns:
            Dictionary of extracted entities
        """
        
        entities = {}
        
        try:
            if intent == UserIntent.REQUEST_MODIFICATIONS:
                # Extract what the user wants to modify
                modification_patterns = [
                    r"(?i)\b(修改|调整|改变)\s*([^\s，。！？]+)",
                    r"(?i)\b(希望|想要)\s*([^\s，。！？]+)",
                    r"(?i)\b(建议)\s*([^\s，。！？]+)"
                ]
                
                modifications = []
                for pattern in modification_patterns:
                    matches = re.findall(pattern, message)
                    modifications.extend([match[1] for match in matches])
                
                entities["requested_modifications"] = modifications
            
            elif intent == UserIntent.ASK_QUESTION:
                # Extract question topics
                question_keywords = re.findall(
                    r"(?i)\b(什么是|如何|为什么|怎么样|什么时候|哪里|谁|what|how|why|when|where|who)\s*([^\s？?]+)",
                    message
                )
                
                entities["question_topics"] = [match[1] for match in question_keywords]
            
            elif intent == UserIntent.UPLOAD_FILE:
                # Extract file-related information
                file_types = re.findall(r"(?i)\b(pdf|docx|doc|txt|png|jpg|jpeg)\b", message)
                entities["mentioned_file_types"] = list(set(file_types))
            
            elif intent in [UserIntent.APPROVE_CHANGES, UserIntent.REJECT_CHANGES]:
                # Extract specific items mentioned
                specific_items = re.findall(
                    r"(?i)\b(第\d+项|项目\d+|建议\d+|patch\s*\d+|item\s*\d+)",
                    message
                )
                entities["specific_items"] = specific_items
            
            return entities
            
        except Exception as e:
            logger.error(f"Entity extraction failed: {str(e)}")
            return {}
    
    async def suggest_responses(
        self,
        intent: UserIntent,
        entities: Dict[str, any],
        conversation_context: ConversationState
    ) -> List[str]:
        """
        Suggest appropriate responses based on detected intent and entities.
        
        Args:
            intent: Detected user intent
            entities: Extracted entities from user message
            conversation_context: Current conversation context
            
        Returns:
            List of suggested response templates
        """
        
        suggestions = []
        
        try:
            if intent == UserIntent.APPROVE_CHANGES:
                suggestions = [
                    "✅ 好的，我将应用所有建议的修改。",
                    "✅ 已确认，开始应用您批准的更改...",
                    "✅ 收到确认，正在更新您的简历..."
                ]
            
            elif intent == UserIntent.REJECT_CHANGES:
                suggestions = [
                    "❌ 已取消修改建议。请告诉我您希望如何调整。",
                    "❌ 明白了，我们可以重新制定方案。",
                    "❌ 好的，让我们尝试其他优化方向。"
                ]
            
            elif intent == UserIntent.REQUEST_MODIFICATIONS:
                modifications = entities.get("requested_modifications", [])
                if modifications:
                    suggestions = [
                        f"🔧 我来调整关于 {', '.join(modifications)} 的建议。",
                        f"🔧 明白您对 {', '.join(modifications)} 的要求，让我重新优化。"
                    ]
                else:
                    suggestions = [
                        "🔧 请告诉我您希望如何修改这些建议。",
                        "🔧 我来根据您的要求调整优化方案。"
                    ]
            
            elif intent == UserIntent.ASK_QUESTION:
                suggestions = [
                    "❓ 我很乐意为您解答问题。",
                    "❓ 让我为您详细说明。",
                    "❓ 这是一个很好的问题，我来解释一下。"
                ]
            
            elif intent == UserIntent.UPLOAD_FILE:
                suggestions = [
                    "📄 请上传您的简历文件，我来帮您分析。",
                    "📄 收到，请选择要分析的文件。",
                    "📄 准备好了，等待您的简历文件。"
                ]
            
            elif intent == UserIntent.GET_STATUS:
                stage = conversation_context["conversation_stage"]
                progress = conversation_context.get("progress_percentage", 0)
                suggestions = [
                    f"📊 当前进度：{progress:.1f}%，正在进行{stage.value}阶段。",
                    f"📊 工作流状态：{stage.value}，已完成 {progress:.1f}%。"
                ]
            
            elif intent == UserIntent.CONTINUE_WORKFLOW:
                suggestions = [
                    "▶️ 好的，我们继续下一步。",
                    "▶️ 明白，让我们继续优化流程。",
                    "▶️ 收到，继续执行工作流程。"
                ]
            
            elif intent == UserIntent.PAUSE_WORKFLOW:
                suggestions = [
                    "⏸️ 工作流已暂停，您随时可以继续。",
                    "⏸️ 已暂停，需要时请告诉我继续。",
                    "⏸️ 好的，已暂停当前操作。"
                ]
            
            elif intent == UserIntent.RESTART_WORKFLOW:
                suggestions = [
                    "🔄 明白，让我们重新开始整个流程。",
                    "🔄 好的，我来重新初始化工作流程。",
                    "🔄 收到，重新开始简历优化流程。"
                ]
            
            else:
                suggestions = [
                    "🤔 我需要更多信息来帮助您。",
                    "🤔 请告诉我您希望我如何帮助您。"
                ]
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Response suggestion failed: {str(e)}")
            return ["我来帮助您解决问题。"]
    
    def get_intent_explanation(self, intent: UserIntent) -> str:
        """Get human-readable explanation of an intent."""
        
        explanations = {
            UserIntent.UPLOAD_FILE: "用户想要上传简历文件",
            UserIntent.START_ANALYSIS: "用户想要开始分析流程",
            UserIntent.APPROVE_CHANGES: "用户批准建议的修改",
            UserIntent.REJECT_CHANGES: "用户拒绝建议的修改",
            UserIntent.REQUEST_MODIFICATIONS: "用户要求调整修改建议",
            UserIntent.ASK_QUESTION: "用户询问相关问题",
            UserIntent.CONTINUE_WORKFLOW: "用户想要继续工作流程",
            UserIntent.PAUSE_WORKFLOW: "用户想要暂停工作流程",
            UserIntent.RESTART_WORKFLOW: "用户想要重新开始",
            UserIntent.GET_STATUS: "用户询问当前状态",
            UserIntent.UNKNOWN: "无法确定用户意图"
        }
        
        return explanations.get(intent, "未知意图")