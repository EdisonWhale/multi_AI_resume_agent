"""Session management utilities for Streamlit application."""

import time
import uuid
from typing import Any, Dict, Optional
import streamlit as st

from core.logging import get_logger
from core.state import state_manager
from config.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()


class SessionManager:
    """Manage Streamlit session state and user sessions."""
    
    def __init__(self) -> None:
        """Initialize session manager."""
        self.session_timeout = settings.security.session_timeout_minutes * 60
    
    def initialize_session(self) -> None:
        """Initialize session state if not already done."""
        
        if 'session_initialized' not in st.session_state:
            # Generate session ID
            session_id = str(uuid.uuid4())
            st.session_state.session_id = session_id
            st.session_state.session_start_time = time.time()
            st.session_state.last_activity_time = time.time()
            st.session_state.session_initialized = True
            
            logger.info("New session initialized", session_id=session_id)
        
        # Update last activity
        st.session_state.last_activity_time = time.time()
        
        # Check session timeout
        self._check_session_timeout()
    
    def _check_session_timeout(self) -> None:
        """Check if session has timed out."""
        
        current_time = time.time()
        last_activity = st.session_state.get('last_activity_time', current_time)
        
        if current_time - last_activity > self.session_timeout:
            logger.info("Session timed out", session_id=self.get_session_id())
            self.clear_session()
            st.warning("会话已超时，请重新开始。")
            st.rerun()
    
    def get_session_id(self) -> Optional[str]:
        """Get current session ID.
        
        Returns:
            Session ID or None if not initialized
        """
        return st.session_state.get('session_id')
    
    def get_session_duration(self) -> float:
        """Get session duration in seconds.
        
        Returns:
            Session duration in seconds
        """
        start_time = st.session_state.get('session_start_time', time.time())
        return time.time() - start_time
    
    def set_session_data(self, key: str, value: Any) -> None:
        """Set session data.
        
        Args:
            key: Data key
            value: Data value
        """
        st.session_state[f"session_data_{key}"] = value
        logger.debug("Session data set", key=key, session_id=self.get_session_id())
    
    def get_session_data(self, key: str, default: Any = None) -> Any:
        """Get session data.
        
        Args:
            key: Data key
            default: Default value if key not found
            
        Returns:
            Session data value
        """
        return st.session_state.get(f"session_data_{key}", default)
    
    def clear_session_data(self, key: str) -> None:
        """Clear specific session data.
        
        Args:
            key: Data key to clear
        """
        session_key = f"session_data_{key}"
        if session_key in st.session_state:
            del st.session_state[session_key]
            logger.debug("Session data cleared", key=key, session_id=self.get_session_id())
    
    def clear_session(self) -> None:
        """Clear entire session."""
        session_id = self.get_session_id()
        
        # Clear session state
        keys_to_clear = [key for key in st.session_state.keys()]
        for key in keys_to_clear:
            del st.session_state[key]
        
        # Clear state manager
        state_manager.clear_state()
        
        logger.info("Session cleared", session_id=session_id)
    
    def get_session_info(self) -> Dict[str, Any]:
        """Get session information.
        
        Returns:
            Session information dictionary
        """
        return {
            "session_id": self.get_session_id(),
            "start_time": st.session_state.get('session_start_time'),
            "duration_seconds": self.get_session_duration(),
            "last_activity": st.session_state.get('last_activity_time'),
            "initialized": st.session_state.get('session_initialized', False)
        }