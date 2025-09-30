"""Trace recording utilities for MultiAgent-Flow."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import json


class TraceRecorder:
    """Records execution traces for agents."""
    
    def __init__(self, agent_name: str, trace_id: Optional[str] = None):
        """Initialize trace recorder.
        
        Args:
            agent_name: Name of the agent being traced
            trace_id: Optional trace ID, generates one if not provided
        """
        self.agent_name = agent_name
        self.trace_id = trace_id or str(uuid.uuid4())
        self.start_time = datetime.now()
        self.end_time: Optional[datetime] = None
        self.input_data: Optional[Any] = None
        self.output_data: Optional[Any] = None
        self.steps: List[Dict[str, Any]] = []
        self.errors: List[str] = []
        self.success = False
        self.metadata: Dict[str, Any] = {}
    
    def log_input(self, input_data: Any) -> None:
        """Log input data.
        
        Args:
            input_data: Input data to log
        """
        self.input_data = input_data
        self._add_step("input", {"data": input_data})
    
    def log_output(self, output_data: Any) -> None:
        """Log output data.
        
        Args:
            output_data: Output data to log
        """
        self.output_data = output_data
        self._add_step("output", {"data": output_data})
    
    def log_step(self, step_name: str, data: Any) -> None:
        """Log an execution step.
        
        Args:
            step_name: Name of the step
            data: Step data
        """
        self._add_step(step_name, data)
    
    def log_error(self, error: str) -> None:
        """Log an error.
        
        Args:
            error: Error message
        """
        self.errors.append(error)
        self._add_step("error", {"message": error})
    
    def set_success(self, success: bool) -> None:
        """Set execution success status.
        
        Args:
            success: Whether execution was successful
        """
        self.success = success
        if success:
            self.end_time = datetime.now()
    
    def add_metadata(self, key: str, value: Any) -> None:
        """Add metadata to the trace.
        
        Args:
            key: Metadata key
            value: Metadata value
        """
        self.metadata[key] = value
    
    def _add_step(self, step_type: str, data: Any) -> None:
        """Add a step to the trace.
        
        Args:
            step_type: Type of step
            data: Step data
        """
        step = {
            "type": step_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        self.steps.append(step)
    
    def get_duration(self) -> Optional[float]:
        """Get execution duration in seconds.
        
        Returns:
            Duration in seconds, or None if not completed
        """
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert trace to dictionary.
        
        Returns:
            Dictionary representation of the trace
        """
        return {
            "trace_id": self.trace_id,
            "agent_name": self.agent_name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": self.get_duration(),
            "success": self.success,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "steps": self.steps,
            "errors": self.errors,
            "metadata": self.metadata
        }
    
    def to_json(self) -> str:
        """Convert trace to JSON string.
        
        Returns:
            JSON representation of the trace
        """
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)