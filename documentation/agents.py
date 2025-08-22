"""
Specialized Documentation Agents
Each agent focuses on generating specific types of documentation
"""

import re
import ast
from typing import List, Dict, Any, Optional, Tuple
from abc import ABC, abstractmethod
from pathlib import Path

from ..core_agent import SimplifiedRAGAgent


class BaseDocumentationAgent(ABC):
    """Base class for specialized documentation agents"""
    
    def __init__(self, rag_agent: SimplifiedRAGAgent):
        self.rag_agent = rag_agent
    
    @abstractmethod
    async def execute_step(self, instruction: str, repo_path: str, context: List[str]) -> str:
        """Execute a single documentation generation step"""
        pass
    
    @abstractmethod
    async def synthesize_documentation(self, information: List[str], 
                                     repo_context: Dict[str, Any],
                                     custom_instructions: Optional[str] = None) -> str:
        """Synthesize final documentation from gathered information"""
        pass


class READMEAgent(BaseDocumentationAgent):
    """Specialized agent for generating README documentation"""
    
    async def execute_step(self, instruction: str, repo_path: str, context: List[str]) -> str:
        """Execute README generation step"""
        
        # Use the RAG agent to analyze the repository for README-specific information
        readme_focused_query = f"""
        For README documentation: {instruction}
        
        Focus on:
        - Project purpose and value proposition
        - Installation and setup instructions
        - Basic usage examples
        - Key features and capabilities
        - Getting started information
        
        Repository path: {repo_path}
        """
        
        result = await self.rag_agent.analyze_query(
            readme_focused_query, 
            repo_path,
            enable_reflection=False  # Single step execution
        )
        
        return result['answer']
    
    async def synthesize_documentation(self, information: List[str], 
                                     repo_context: Dict[str, Any],
                                     custom_instructions: Optional[str] = None) -> str:
        """Synthesize comprehensive README documentation"""
        
        project_name = Path(repo_context.get('repo_path', 'Project')).name
        
        synthesis_prompt = f"""
        Create a comprehensive README.md file for the project "{project_name}" based on the following analysis:
        
        Repository Analysis:
        {repo_context.get('summary', 'No analysis available')}
        
        Detailed Information Gathered:
        {chr(10).join(f"Section {i+1}: {info}" for i, info in enumerate(information))}
        
        {f"Additional Requirements: {custom_instructions}" if custom_instructions else ""}
        
        Create a README with these sections:
        1. # Project Title and Description
        2. ## Features (key capabilities)
        3. ## Installation (setup instructions)
        4. ## Quick Start (basic usage)
        5. ## Usage Examples (code examples)
        6. ## Configuration (if applicable)
        7. ## Contributing (development setup)
        8. ## License
        
        Use clear, engaging language and include code examples where appropriate.
        Make it welcoming for new users and contributors.
        """
        
        return await self.rag_agent.llm_client.generate_response(synthesis_prompt)


class APIDocumentationAgent(BaseDocumentationAgent):
    """Specialized agent for generating API documentation"""
    
    async def execute_step(self, instruction: str, repo_path: str, context: List[str]) -> str:
        """Execute API documentation generation step"""
        
        api_focused_query = f"""
        For API documentation: {instruction}
        
        Focus on:
        - Public classes, methods, and functions
        - Function signatures and parameters
        - Return types and possible exceptions
        - Usage examples for each API
        - Parameter validation and constraints
        
        Look for:
        - Docstrings and inline documentation
        - Type hints and annotations
        - Test files for usage examples
        - Configuration parameters
        
        Repository path: {repo_path}
        """
        
        result = await self.rag_agent.analyze_query(
            api_focused_query,
            repo_path,
            enable_reflection=False
        )
        
        return result['answer']
    
    async def synthesize_documentation(self, information: List[str], 
                                     repo_context: Dict[str, Any],
                                     custom_instructions: Optional[str] = None) -> str:
        """Synthesize comprehensive API documentation"""
        
        synthesis_prompt = f"""
        Create comprehensive API reference documentation based on this analysis:
        
        Repository Analysis:
        {repo_context.get('summary', 'No analysis available')}
        
        API Information Gathered:
        {chr(10).join(f"API Section {i+1}: {info}" for i, info in enumerate(information))}
        
        {f"Additional Requirements: {custom_instructions}" if custom_instructions else ""}
        
        Create API documentation with:
        1. # API Reference Overview
        2. ## Core Classes (main classes with methods)
        3. ## Functions (standalone functions)
        4. ## Configuration (parameters and settings)
        5. ## Examples (code examples for each major API)
        6. ## Error Handling (exceptions and error codes)
        
        For each API element include:
        - Clear description of purpose
        - Parameters with types and descriptions
        - Return values with types
        - Usage examples
        - Notes about error conditions
        
        Use consistent formatting and clear examples.
        """
        
        return await self.rag_agent.llm_client.generate_response(synthesis_prompt)


class ArchitectureAgent(BaseDocumentationAgent):
    """Specialized agent for generating architecture documentation"""
    
    async def execute_step(self, instruction: str, repo_path: str, context: List[str]) -> str:
        """Execute architecture documentation generation step"""
        
        architecture_focused_query = f"""
        For architecture documentation: {instruction}
        
        Focus on:
        - System design and component relationships
        - Directory structure and organization
        - Data flow and processing patterns
        - Key design decisions and rationale
        - Dependencies and external integrations
        - Scalability and performance considerations
        
        Analyze:
        - Module organization and separation of concerns
        - Communication patterns between components
        - Database schemas and data models
        - Configuration and deployment aspects
        
        Repository path: {repo_path}
        """
        
        result = await self.rag_agent.analyze_query(
            architecture_focused_query,
            repo_path,
            enable_reflection=False
        )
        
        return result['answer']
    
    async def synthesize_documentation(self, information: List[str], 
                                     repo_context: Dict[str, Any],
                                     custom_instructions: Optional[str] = None) -> str:
        """Synthesize comprehensive architecture documentation"""
        
        synthesis_prompt = f"""
        Create comprehensive architecture documentation based on this analysis:
        
        Repository Analysis:
        {repo_context.get('summary', 'No analysis available')}
        
        Architecture Information Gathered:
        {chr(10).join(f"Architecture Section {i+1}: {info}" for i, info in enumerate(information))}
        
        {f"Additional Requirements: {custom_instructions}" if custom_instructions else ""}
        
        Create architecture documentation with:
        1. # System Architecture Overview
        2. ## High-Level Design (main components and their roles)
        3. ## Directory Structure (organization and modules)
        4. ## Data Flow (how information moves through the system)
        5. ## Key Design Decisions (important architectural choices)
        6. ## Dependencies (external libraries and services)
        7. ## Deployment Architecture (how the system is deployed)
        8. ## Performance Considerations (scalability and optimization)
        
        Include:
        - Clear component diagrams (in text/ASCII format)
        - Explanation of design patterns used
        - Database and data storage strategies
        - Security considerations
        - Future scalability plans
        
        Make it accessible to both technical and non-technical stakeholders.
        """
        
        return await self.rag_agent.llm_client.generate_response(synthesis_prompt)


class TutorialAgent(BaseDocumentationAgent):
    """Specialized agent for generating tutorial and how-to documentation"""
    
    async def execute_step(self, instruction: str, repo_path: str, context: List[str]) -> str:
        """Execute tutorial generation step"""
        
        tutorial_focused_query = f"""
        For tutorial documentation: {instruction}
        
        Focus on:
        - Step-by-step learning progression
        - Practical examples and use cases
        - Common workflows and user journeys
        - Troubleshooting common issues
        - Best practices and tips
        
        Look for:
        - Example scripts and demo code
        - Test cases that show usage patterns
        - Configuration examples
        - Sample data or inputs
        
        Repository path: {repo_path}
        """
        
        result = await self.rag_agent.analyze_query(
            tutorial_focused_query,
            repo_path,
            enable_reflection=False
        )
        
        return result['answer']
    
    async def synthesize_documentation(self, information: List[str], 
                                     repo_context: Dict[str, Any],
                                     custom_instructions: Optional[str] = None) -> str:
        """Synthesize comprehensive tutorial documentation"""
        
        synthesis_prompt = f"""
        Create comprehensive tutorial documentation based on this analysis:
        
        Repository Analysis:
        {repo_context.get('summary', 'No analysis available')}
        
        Tutorial Information Gathered:
        {chr(10).join(f"Tutorial Section {i+1}: {info}" for i, info in enumerate(information))}
        
        {f"Additional Requirements: {custom_instructions}" if custom_instructions else ""}
        
        Create tutorial documentation with:
        1. # Getting Started Tutorial
        2. ## Prerequisites (what users need)
        3. ## Basic Tutorial (step-by-step first use)
        4. ## Common Use Cases (practical examples)
        5. ## Advanced Examples (complex scenarios)
        6. ## Troubleshooting (common issues and solutions)
        7. ## Best Practices (tips and recommendations)
        8. ## Next Steps (what to learn next)
        
        For each tutorial section:
        - Clear step-by-step instructions
        - Code examples with expected outputs
        - Explanations of what each step does
        - Common mistakes to avoid
        - Links to relevant API documentation
        
        Make it beginner-friendly but comprehensive.
        """
        
        return await self.rag_agent.llm_client.generate_response(synthesis_prompt)


class QualityAssessmentAgent:
    """Agent for assessing documentation quality and providing improvement suggestions"""
    
    def __init__(self, rag_agent: SimplifiedRAGAgent):
        self.rag_agent = rag_agent
        
        # Quality criteria for different document types
        self.quality_criteria = {
            'readme': [
                'Has clear project description',
                'Includes installation instructions', 
                'Provides usage examples',
                'Lists key features',
                'Includes contributing guidelines'
            ],
            'api_docs': [
                'Documents all public APIs',
                'Includes parameter descriptions',
                'Shows return types',
                'Provides usage examples',
                'Covers error handling'
            ],
            'architecture': [
                'Explains system design',
                'Shows component relationships',
                'Documents design decisions',
                'Includes deployment info',
                'Covers scalability aspects'
            ],
            'tutorial': [
                'Has step-by-step instructions',
                'Includes practical examples',
                'Covers common use cases',
                'Provides troubleshooting',
                'Shows best practices'
            ]
        }
    
    async def assess_quality(self, content: str, doc_type, repo_context: Dict[str, Any]) -> Tuple[float, List[str]]:
        """
        Assess documentation quality and provide suggestions
        
        Returns:
            (quality_score, suggestions)
        """
        
        doc_type_str = doc_type.value if hasattr(doc_type, 'value') else str(doc_type)
        criteria = self.quality_criteria.get(doc_type_str, [])
        
        assessment_prompt = f"""
        Assess the quality of this {doc_type_str} documentation:
        
        Content to Assess:
        {content}
        
        Repository Context:
        {repo_context.get('summary', 'No context available')}
        
        Quality Criteria for {doc_type_str}:
        {chr(10).join(f"- {criterion}" for criterion in criteria)}
        
        Please evaluate:
        1. Completeness (covers all necessary topics)
        2. Clarity (easy to understand and follow)
        3. Accuracy (technically correct information)
        4. Usefulness (helps users achieve their goals)
        5. Structure (well-organized and navigable)
        
        Provide:
        1. Overall quality score (0.0 to 1.0)
        2. List of specific suggestions for improvement
        
        Format your response as:
        QUALITY_SCORE: [0.0-1.0]
        
        SUGGESTIONS:
        - [Specific suggestion 1]
        - [Specific suggestion 2]
        ...
        """
        
        response = await self.rag_agent.llm_client.generate_response(assessment_prompt)
        
        # Parse the response
        quality_score = 0.7  # Default score
        suggestions = []
        
        try:
            lines = response.split('\n')
            for line in lines:
                if line.startswith('QUALITY_SCORE:'):
                    score_text = line.split(':', 1)[1].strip()
                    quality_score = float(score_text)
                elif line.startswith('- ') and 'SUGGESTIONS:' in response[:response.find(line)]:
                    suggestions.append(line[2:].strip())
        except Exception as e:
            # Fallback parsing
            suggestions = [f"Quality assessment parsing error: {str(e)}"]
        
        # Basic heuristics if parsing fails
        if not suggestions:
            suggestions = self._heuristic_assessment(content, doc_type_str)
        
        return quality_score, suggestions
    
    def _heuristic_assessment(self, content: str, doc_type: str) -> List[str]:
        """Fallback heuristic assessment when LLM parsing fails"""
        suggestions = []
        
        # Basic length check
        if len(content) < 500:
            suggestions.append("Documentation is quite short - consider adding more detail")
        
        # Check for code examples
        if '```' not in content and doc_type in ['readme', 'tutorial', 'api_docs']:
            suggestions.append("Add code examples to illustrate usage")
        
        # Check for sections
        if '#' not in content:
            suggestions.append("Add section headers to improve organization")
        
        # Check for specific content based on type
        if doc_type == 'readme':
            if 'install' not in content.lower():
                suggestions.append("Add installation instructions")
            if 'usage' not in content.lower():
                suggestions.append("Add usage examples")
        
        elif doc_type == 'api_docs':
            if 'parameter' not in content.lower():
                suggestions.append("Document function parameters")
            if 'return' not in content.lower():
                suggestions.append("Document return values")
        
        elif doc_type == 'architecture':
            if 'component' not in content.lower():
                suggestions.append("Describe system components")
            if 'design' not in content.lower():
                suggestions.append("Explain design decisions")
        
        return suggestions if suggestions else ["Documentation looks good overall"]