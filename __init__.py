"""
Simplified RAG Code Agent
A streamlined, intelligent code analysis agent with critique-reflection loops
"""

from .core_agent import SimplifiedRAGAgent
from .retrieval_strategies import StrategyType, StrategySelector
from .reflection_loop import ReflectionLoop, ExecutionOrchestrator
from .tools import CodeAnalyzer, RepositoryAnalyzer, QueryProcessor

__version__ = "1.0.0"
__author__ = "Simplified RAG Agent Team"

__all__ = [
    "SimplifiedRAGAgent",
    "StrategyType", 
    "StrategySelector",
    "ReflectionLoop",
    "ExecutionOrchestrator", 
    "CodeAnalyzer",
    "RepositoryAnalyzer",
    "QueryProcessor"
]