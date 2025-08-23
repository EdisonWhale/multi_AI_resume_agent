"""Resume AI Agents package - Modern GPT-5 Implementation."""

# Import base classes
from .base_agent import BaseAgent

# Import modern GPT-5 agents only
from .modern_ats_agent import ModernATSAgent
from .modern_rewrite_agent import ModernRewriteAgent  
from .modern_parsing_agent import ModernParsingAgent
from .modern_hr_agent import ModernHRAgent

__all__ = [
    # Base classes
    "BaseAgent",
    
    # Modern agents (GPT-5 implementation)
    "ModernATSAgent",
    "ModernRewriteAgent", 
    "ModernParsingAgent",
    "ModernHRAgent",
]