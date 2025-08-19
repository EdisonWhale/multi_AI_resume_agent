"""State management system for frontend application.

Provides centralized state management with persistence, validation, and
change notifications. Designed for easy migration to Redux or Zustand.
"""

import time
import threading
from typing import Any, Dict, Optional, Callable, List, TypeVar, Generic
from dataclasses import dataclass, field
from copy import deepcopy
from enum import Enum

from .logging import get_logger
from .exceptions import StateError

logger = get_logger(__name__)

T = TypeVar('T')


class StateChangeType(Enum):
    """Types of state changes."""
    SET = "set"
    UPDATE = "update"
    DELETE = "delete"
    CLEAR = "clear"


@dataclass
class StateChange:
    """State change event."""
    
    change_type: StateChangeType
    path: str
    old_value: Any
    new_value: Any
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class StateListener:
    """State change listener."""
    
    def __init__(
        self,
        callback: Callable[[StateChange], None],
        path_filter: Optional[str] = None
    ) -> None:
        """Initialize state listener.
        
        Args:
            callback: Function to call on state changes
            path_filter: Only listen to changes at this path (prefix match)
        """
        self.callback = callback
        self.path_filter = path_filter
        self.created_at = time.time()
    
    def should_notify(self, change: StateChange) -> bool:
        """Check if listener should be notified of change.
        
        Args:
            change: State change event
            
        Returns:
            True if listener should be notified
        """
        if self.path_filter is None:
            return True
        return change.path.startswith(self.path_filter)
    
    def notify(self, change: StateChange) -> None:
        """Notify listener of state change.
        
        Args:
            change: State change event
        """
        try:
            self.callback(change)
        except Exception as e:
            logger.error(
                "Error in state listener callback",
                error=str(e),
                path=change.path
            )


class StateStore(Generic[T]):
    """Thread-safe state store with change notifications."""
    
    def __init__(self, initial_state: Optional[T] = None) -> None:
        """Initialize state store.
        
        Args:
            initial_state: Initial state value
        """
        self._state: T = initial_state or {}
        self._listeners: List[StateListener] = []
        self._lock = threading.RLock()
        self._history: List[StateChange] = []
        self._max_history = 100
        
        logger.debug("State store initialized")
    
    def get_state(self) -> T:
        """Get current state (deep copy).
        
        Returns:
            Current state
        """
        with self._lock:
            return deepcopy(self._state)
    
    def get_value(self, path: str, default: Any = None) -> Any:
        """Get value at path.
        
        Args:
            path: Dot-separated path (e.g., "user.profile.name")
            default: Default value if path not found
            
        Returns:
            Value at path or default
        """
        with self._lock:
            current = self._state
            
            try:
                for key in path.split('.'):
                    if isinstance(current, dict):
                        current = current[key]
                    else:
                        return default
                return deepcopy(current)
            except (KeyError, TypeError):
                return default
    
    def set_value(self, path: str, value: Any, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Set value at path.
        
        Args:
            path: Dot-separated path
            value: Value to set
            metadata: Additional metadata for change event
        """
        with self._lock:
            old_value = self.get_value(path)
            
            # Navigate to parent and set value
            current = self._state
            keys = path.split('.')
            
            # Ensure nested structure exists
            for key in keys[:-1]:
                if not isinstance(current, dict):
                    raise StateError(f"Cannot set nested value on non-dict: {path}")
                
                if key not in current:
                    current[key] = {}
                current = current[key]
            
            # Set final value
            if not isinstance(current, dict):
                raise StateError(f"Cannot set value on non-dict: {path}")
            
            current[keys[-1]] = value
            
            # Notify listeners
            change = StateChange(
                change_type=StateChangeType.SET,
                path=path,
                old_value=old_value,
                new_value=deepcopy(value),
                metadata=metadata or {}
            )
            
            self._add_to_history(change)
            self._notify_listeners(change)
            
            logger.debug("State value set", path=path)
    
    def update_value(self, path: str, updates: Dict[str, Any], metadata: Optional[Dict[str, Any]] = None) -> None:
        """Update object at path.
        
        Args:
            path: Dot-separated path
            updates: Dictionary of updates to apply
            metadata: Additional metadata for change event
        """
        with self._lock:
            current_value = self.get_value(path, {})
            
            if not isinstance(current_value, dict):
                raise StateError(f"Cannot update non-dict value at path: {path}")
            
            old_value = deepcopy(current_value)
            current_value.update(updates)
            
            # Set the updated value
            self.set_value(path, current_value, metadata)
            
            # Create update change event
            change = StateChange(
                change_type=StateChangeType.UPDATE,
                path=path,
                old_value=old_value,
                new_value=deepcopy(current_value),
                metadata=metadata or {}
            )
            
            self._add_to_history(change)
            self._notify_listeners(change)
            
            logger.debug("State value updated", path=path, updates=list(updates.keys()))
    
    def delete_value(self, path: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Delete value at path.
        
        Args:
            path: Dot-separated path
            metadata: Additional metadata for change event
            
        Returns:
            True if value was deleted
        """
        with self._lock:
            old_value = self.get_value(path)
            
            if old_value is None:
                return False
            
            # Navigate to parent and delete key
            current = self._state
            keys = path.split('.')
            
            try:
                for key in keys[:-1]:
                    current = current[key]
                
                if keys[-1] in current:
                    del current[keys[-1]]
                    
                    # Notify listeners
                    change = StateChange(
                        change_type=StateChangeType.DELETE,
                        path=path,
                        old_value=old_value,
                        new_value=None,
                        metadata=metadata or {}
                    )
                    
                    self._add_to_history(change)
                    self._notify_listeners(change)
                    
                    logger.debug("State value deleted", path=path)
                    return True
                
            except (KeyError, TypeError):
                pass
            
            return False
    
    def clear_state(self, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Clear all state.
        
        Args:
            metadata: Additional metadata for change event
        """
        with self._lock:
            old_state = deepcopy(self._state)
            self._state = {} if isinstance(self._state, dict) else type(self._state)()
            
            change = StateChange(
                change_type=StateChangeType.CLEAR,
                path="",
                old_value=old_state,
                new_value=deepcopy(self._state),
                metadata=metadata or {}
            )
            
            self._add_to_history(change)
            self._notify_listeners(change)
            
            logger.debug("State cleared")
    
    def add_listener(
        self,
        callback: Callable[[StateChange], None],
        path_filter: Optional[str] = None
    ) -> StateListener:
        """Add state change listener.
        
        Args:
            callback: Function to call on state changes
            path_filter: Only listen to changes at this path
            
        Returns:
            Listener instance
        """
        with self._lock:
            listener = StateListener(callback, path_filter)
            self._listeners.append(listener)
            
            logger.debug(
                "State listener added",
                path_filter=path_filter,
                total_listeners=len(self._listeners)
            )
            
            return listener
    
    def remove_listener(self, listener: StateListener) -> bool:
        """Remove state change listener.
        
        Args:
            listener: Listener to remove
            
        Returns:
            True if listener was removed
        """
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)
                logger.debug("State listener removed")
                return True
            return False
    
    def get_history(self, limit: Optional[int] = None) -> List[StateChange]:
        """Get state change history.
        
        Args:
            limit: Maximum number of changes to return
            
        Returns:
            List of state changes
        """
        with self._lock:
            history = self._history[:]
            if limit is not None:
                history = history[-limit:]
            return history
    
    def _add_to_history(self, change: StateChange) -> None:
        """Add change to history.
        
        Args:
            change: State change to add
        """
        self._history.append(change)
        
        # Trim history if too long
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]
    
    def _notify_listeners(self, change: StateChange) -> None:
        """Notify all relevant listeners of state change.
        
        Args:
            change: State change event
        """
        for listener in self._listeners[:]:  # Copy to avoid modification during iteration
            if listener.should_notify(change):
                listener.notify(change)


class StateManager:
    """Global state management system."""
    
    def __init__(self) -> None:
        """Initialize state manager."""
        self._stores: Dict[str, StateStore] = {}
        self._lock = threading.RLock()
        
        # Initialize default stores
        self._init_default_stores()
        
        logger.info("State manager initialized")
    
    def _init_default_stores(self) -> None:
        """Initialize default state stores."""
        self.create_store("app", {
            "current_page": "upload",
            "loading": False,
            "error": None,
            "user": None
        })
        
        self.create_store("workflow", {
            "current_workflow_id": None,
            "workflows": {},
            "active_uploads": {}
        })
        
        self.create_store("ui", {
            "sidebar_expanded": True,
            "theme": "light",
            "auto_refresh": True,
            "notifications": []
        })
    
    def create_store(self, name: str, initial_state: Any = None) -> StateStore:
        """Create new state store.
        
        Args:
            name: Store name
            initial_state: Initial state value
            
        Returns:
            Created state store
        """
        with self._lock:
            if name in self._stores:
                logger.warning("State store already exists", store=name)
                return self._stores[name]
            
            store = StateStore(initial_state)
            self._stores[name] = store
            
            logger.debug("State store created", store=name)
            return store
    
    def get_store(self, name: str) -> StateStore:
        """Get state store by name.
        
        Args:
            name: Store name
            
        Returns:
            State store
            
        Raises:
            StateError: If store doesn't exist
        """
        with self._lock:
            if name not in self._stores:
                raise StateError(f"State store '{name}' does not exist")
            return self._stores[name]
    
    def get_value(self, store_name: str, path: str, default: Any = None) -> Any:
        """Get value from store.
        
        Args:
            store_name: Store name
            path: Value path
            default: Default value
            
        Returns:
            Value at path or default
        """
        try:
            store = self.get_store(store_name)
            return store.get_value(path, default)
        except StateError:
            return default
    
    def set_value(
        self,
        store_name: str,
        path: str,
        value: Any,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Set value in store.
        
        Args:
            store_name: Store name
            path: Value path
            value: Value to set
            metadata: Additional metadata
        """
        store = self.get_store(store_name)
        store.set_value(path, value, metadata)
    
    def update_value(
        self,
        store_name: str,
        path: str,
        updates: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Update value in store.
        
        Args:
            store_name: Store name
            path: Value path
            updates: Updates to apply
            metadata: Additional metadata
        """
        store = self.get_store(store_name)
        store.update_value(path, updates, metadata)
    
    def add_listener(
        self,
        store_name: str,
        callback: Callable[[StateChange], None],
        path_filter: Optional[str] = None
    ) -> StateListener:
        """Add listener to store.
        
        Args:
            store_name: Store name
            callback: Listener callback
            path_filter: Path filter
            
        Returns:
            State listener
        """
        store = self.get_store(store_name)
        return store.add_listener(callback, path_filter)
    
    def get_all_states(self) -> Dict[str, Any]:
        """Get all state store contents.
        
        Returns:
            Dictionary of store name -> state
        """
        with self._lock:
            return {
                name: store.get_state()
                for name, store in self._stores.items()
            }


# Global state manager instance
state_manager = StateManager()