"""
Core Adaptive Agent with Auto-Strategy Selection and Reflection Loop
Main orchestrator that combines all components for intelligent code analysis
"""

import asyncio
import yaml
import json
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime

from reflection_loop import ReflectionLoop, ExecutionOrchestrator, ReflectionState, ExecutionStep
from retrieval_strategies import StrategySelector, StrategyType, RetrievalResult
from tools import CodeAnalyzer, RepositoryAnalyzer, QueryProcessor


@dataclass
class LLMConfig:
    provider: str
    model: str
    temperature: float
    max_tokens: int
    base_url: str


class LLMClient:
    """LLM client that works with different providers"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self._client = None
    
    async def generate_response(self, prompt: str, system_prompt: str = None) -> str:
        """Generate response using configured LLM"""
        if self.config.provider == "ollama":
            return await self._ollama_generate(prompt, system_prompt)
        else:
            raise NotImplementedError(f"Provider {self.config.provider} not implemented")
    
    async def _ollama_generate(self, prompt: str, system_prompt: str = None) -> str:
        """Generate response using Ollama"""
        try:
            import ollama
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = await ollama.AsyncClient(host=self.config.base_url).chat(
                model=self.config.model,
                messages=messages,
                options={
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens
                }
            )
            
            return response['message']['content']
            
        except ImportError:
            raise ImportError("ollama package required for Ollama provider. Install with: pip install ollama")
        except Exception as e:
            return f"Error generating response: {str(e)}"


class SimplifiedRAGAgent:
    """Main agent that orchestrates intelligent code analysis with reflection"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config = self._load_config(config_path)
        self.llm_client = self._setup_llm_client()
        self.strategy_selector = StrategySelector(self.config.get('storage', {}).get('cache_dir', '.cache'))
        self.reflection_loop = ReflectionLoop(self.llm_client)
        self.orchestrator = ExecutionOrchestrator(
            self.reflection_loop, 
            max_steps=self.config.get('agent', {}).get('max_reflection_steps', 6)
        )
        self.repository_analyzer = RepositoryAnalyzer()
        self.query_processor = QueryProcessor()
        
        # Cache for repository analysis
        self._repo_cache = {}
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"Config file {config_path} not found, using defaults")
            return self._get_default_config()
        except Exception as e:
            print(f"Error loading config: {e}, using defaults")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'llm': {
                'provider': 'ollama',
                'model': 'granite3.2:8b',
                'temperature': 0.1,
                'max_tokens': 4000,
                'base_url': 'http://localhost:11434'
            },
            'agent': {
                'max_reflection_steps': 6,
                'auto_strategy': True,
                'enable_critique_loop': True
            },
            'retrieval': {
                'top_k': 5,
                'similarity_threshold': 0.7
            },
            'storage': {
                'cache_dir': '.cache'
            }
        }
    
    def _setup_llm_client(self) -> LLMClient:
        """Setup LLM client from configuration"""
        llm_config = self.config.get('llm', {})
        config = LLMConfig(
            provider=llm_config.get('provider', 'ollama'),
            model=llm_config.get('model', 'granite3.2:8b'),
            temperature=llm_config.get('temperature', 0.1),
            max_tokens=llm_config.get('max_tokens', 4000),
            base_url=llm_config.get('base_url', 'http://localhost:11434')
        )
        return LLMClient(config)
    
    async def analyze_query(self, query: str, repo_path: str, 
                          strategy_override: Optional[StrategyType] = None,
                          enable_reflection: Optional[bool] = None) -> Dict[str, Any]:
        """
        Main entry point for code analysis with reflection
        
        Args:
            query: Natural language question about the code
            repo_path: Path to repository to analyze
            strategy_override: Force specific strategy (optional)
            enable_reflection: Enable/disable reflection loop (optional)
            
        Returns:
            Analysis result with answer, strategy used, steps taken, etc.
        """
        start_time = datetime.now()
        
        # Analyze the query
        query_analysis = self.query_processor.analyze_query(query)
        
        # Get repository context (cached)
        repo_context = await self._get_repository_context(repo_path)
        
        # Determine strategy
        if strategy_override:
            selected_strategy = strategy_override
            strategy_explanation = f"Using manually selected strategy: {strategy_override.value}"
        else:
            selected_strategy = self.strategy_selector.select_strategy(query)
            strategy_explanation = self.strategy_selector.get_strategy_explanation(query)
        
        # Check if reflection is enabled
        use_reflection = enable_reflection if enable_reflection is not None else \
                        self.config.get('agent', {}).get('enable_critique_loop', True)
        
        if use_reflection:
            # Use reflection loop for self-improving execution
            result = await self._execute_with_reflection(
                query, repo_path, selected_strategy, query_analysis, repo_context
            )
        else:
            # Simple single-shot execution
            result = await self._execute_simple(
                query, repo_path, selected_strategy, query_analysis, repo_context
            )
        
        # Compile final result
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        
        return {
            'query': query,
            'answer': result.get('answer', 'No answer generated'),
            'strategy_used': selected_strategy.value,
            'strategy_explanation': strategy_explanation,
            'query_analysis': query_analysis,
            'repository_summary': repo_context.get('summary', ''),
            'sources': result.get('sources', []),
            'reflection_enabled': use_reflection,
            'steps_taken': result.get('steps_taken', []),
            'success': result.get('success', False),
            'execution_time': execution_time,
            'timestamp': start_time.isoformat()
        }
    
    async def _execute_with_reflection(self, query: str, repo_path: str, 
                                     strategy: StrategyType, query_analysis: Dict[str, Any],
                                     repo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute query with reflection loop"""
        
        # Create execution plan
        plan = await self._create_execution_plan(query, strategy, query_analysis, repo_context)
        
        # Define execution function
        async def execute_step(instruction: str, context: List[str]) -> str:
            return await self._execute_single_step(instruction, repo_path, strategy, context)
        
        # Execute with reflection
        success, information_gathered, steps_taken = await self.orchestrator.execute_with_reflection(
            goal=query,
            plan=plan,
            executor_func=execute_step
        )
        
        # Generate final answer from gathered information
        final_answer = await self._synthesize_final_answer(
            query, information_gathered, strategy, repo_context
        )
        
        return {
            'answer': final_answer,
            'success': success,
            'steps_taken': [
                {
                    'instruction': step.instruction,
                    'output': step.output,
                    'success': step.success,
                    'timestamp': step.timestamp
                }
                for step in steps_taken
            ],
            'sources': self._extract_sources_from_steps(steps_taken)
        }
    
    async def _execute_simple(self, query: str, repo_path: str, 
                            strategy: StrategyType, query_analysis: Dict[str, Any],
                            repo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Simple single-shot execution without reflection"""
        
        # Retrieve relevant information
        retrieval_results = await self.strategy_selector.retrieve(
            query, repo_path, strategy, 
            top_k=self.config.get('retrieval', {}).get('top_k', 5)
        )
        
        # Generate answer
        answer = await self._generate_answer_from_retrieval(
            query, retrieval_results, repo_context
        )
        
        return {
            'answer': answer,
            'success': True,
            'steps_taken': [{
                'instruction': f"Retrieve information using {strategy.value} strategy",
                'output': f"Retrieved {len(retrieval_results)} relevant documents",
                'success': True,
                'timestamp': datetime.now().isoformat()
            }],
            'sources': [result.source for result in retrieval_results]
        }
    
    async def _create_execution_plan(self, query: str, strategy: StrategyType,
                                   query_analysis: Dict[str, Any], 
                                   repo_context: Dict[str, Any]) -> List[str]:
        """Create execution plan for the query"""
        
        plan_prompt = f"""
        Create a step-by-step plan to answer this query about a code repository:
        
        Query: {query}
        Strategy: {strategy.value}
        Query Intent: {query_analysis['intent']}
        Query Scope: {query_analysis['scope']}
        Repository Summary: {repo_context.get('summary', 'No summary available')}
        
        Create a plan with 2-4 specific, actionable steps. Each step should be a single clear instruction.
        Focus on the most important information needed to answer the query.
        
        Return only a JSON list of steps, like:
        ["Step 1 description", "Step 2 description", ...]
        """
        
        response = await self.llm_client.generate_response(plan_prompt)
        
        try:
            # Try to parse JSON response
            plan = json.loads(response)
            if isinstance(plan, list):
                return plan
        except:
            pass
        
        # Fallback to line-based parsing
        lines = response.strip().split('\n')
        plan = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and len(line) > 10:
                # Remove quotes and list formatting
                line = line.strip('"[](),. ')
                if line:
                    plan.append(line)
        
        return plan if plan else [f"Analyze the repository to answer: {query}"]
    
    async def _execute_single_step(self, instruction: str, repo_path: str, 
                                 strategy: StrategyType, context: List[str]) -> str:
        """Execute a single step of the plan"""
        
        # Use the instruction as a query for retrieval
        retrieval_results = await self.strategy_selector.retrieve(
            instruction, repo_path, strategy,
            top_k=self.config.get('retrieval', {}).get('top_k', 5)
        )
        
        if not retrieval_results:
            return f"No relevant information found for: {instruction}"
        
        # Generate response based on retrieved information
        context_str = "\n".join(context) if context else "No previous context"
        
        response_prompt = f"""
        Based on the following retrieved information, answer this instruction:
        
        Instruction: {instruction}
        Previous Context: {context_str}
        
        Retrieved Information:
        {self._format_retrieval_results(retrieval_results)}
        
        Provide a clear, specific answer focusing on the instruction. Include relevant code examples or details.
        """
        
        response = await self.llm_client.generate_response(response_prompt)
        return response
    
    async def _synthesize_final_answer(self, query: str, information_gathered: List[str],
                                     strategy: StrategyType, repo_context: Dict[str, Any]) -> str:
        """Synthesize final answer from all gathered information"""
        
        if not information_gathered:
            return "I was unable to gather sufficient information to answer your query."
        
        synthesis_prompt = f"""
        Based on all the information gathered, provide a comprehensive answer to this query:
        
        Original Query: {query}
        Strategy Used: {strategy.value}
        Repository Context: {repo_context.get('summary', 'No summary available')}
        
        Gathered Information:
        {chr(10).join(f"Step {i+1}: {info}" for i, info in enumerate(information_gathered))}
        
        Synthesize this information into a clear, comprehensive answer that directly addresses the original query.
        Include specific details, code examples, and file references where relevant.
        """
        
        return await self.llm_client.generate_response(synthesis_prompt)
    
    async def _generate_answer_from_retrieval(self, query: str, 
                                            retrieval_results: List[RetrievalResult],
                                            repo_context: Dict[str, Any]) -> str:
        """Generate answer from retrieval results"""
        
        if not retrieval_results:
            return "No relevant information found in the repository for your query."
        
        answer_prompt = f"""
        Answer this query about a code repository:
        
        Query: {query}
        Repository Context: {repo_context.get('summary', 'No summary available')}
        
        Retrieved Information:
        {self._format_retrieval_results(retrieval_results)}
        
        Provide a clear, comprehensive answer that directly addresses the query.
        Include specific details and file references where relevant.
        """
        
        return await self.llm_client.generate_response(answer_prompt)
    
    def _format_retrieval_results(self, results: List[RetrievalResult]) -> str:
        """Format retrieval results for prompt inclusion"""
        formatted = []
        for i, result in enumerate(results, 1):
            formatted.append(f"Source {i} ({result.source}):\n{result.content[:1000]}...")
        return "\n\n".join(formatted)
    
    def _extract_sources_from_steps(self, steps: List[ExecutionStep]) -> List[str]:
        """Extract unique sources from execution steps"""
        sources = set()
        for step in steps:
            # Simple heuristic to extract file paths from step outputs
            import re
            file_patterns = [
                r'([A-Za-z0-9_./\\-]+\.(?:py|js|ts|java|cpp|c|h|cs|go|rs|php|rb))',
                r'Source \d+ \(([^)]+)\)',
            ]
            
            for pattern in file_patterns:
                matches = re.findall(pattern, step.output)
                sources.update(matches)
        
        return list(sources)
    
    async def _get_repository_context(self, repo_path: str) -> Dict[str, Any]:
        """Get or compute repository context (cached)"""
        if repo_path in self._repo_cache:
            return self._repo_cache[repo_path]
        
        try:
            # Analyze repository structure
            repo_analysis = self.repository_analyzer.analyze_repository(repo_path)
            summary = self.repository_analyzer.get_architecture_summary(repo_analysis)
            
            context = {
                'analysis': repo_analysis,
                'summary': summary,
                'entry_points': self.repository_analyzer.find_entry_points(repo_path)
            }
            
            # Cache the result
            self._repo_cache[repo_path] = context
            return context
            
        except Exception as e:
            print(f"Error analyzing repository: {e}")
            return {
                'analysis': {},
                'summary': f"Error analyzing repository: {str(e)}",
                'entry_points': []
            }
    
    def get_supported_strategies(self) -> List[str]:
        """Get list of supported retrieval strategies"""
        return [strategy.value for strategy in StrategyType]
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status and configuration"""
        return {
            'model': self.config.get('llm', {}).get('model', 'unknown'),
            'provider': self.config.get('llm', {}).get('provider', 'unknown'),
            'strategies': self.get_supported_strategies(),
            'reflection_enabled': self.config.get('agent', {}).get('enable_critique_loop', True),
            'max_reflection_steps': self.config.get('agent', {}).get('max_reflection_steps', 6),
            'cache_dir': self.config.get('storage', {}).get('cache_dir', '.cache')
        }