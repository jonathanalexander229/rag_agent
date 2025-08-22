"""
Documentation Orchestrator
Coordinates multiple specialized documentation agents using reflection loops
"""

import asyncio
import os
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from ..reflection_loop import ReflectionLoop, ExecutionOrchestrator, ReflectionState
from ..core_agent import SimplifiedRAGAgent
from .agents import (
    APIDocumentationAgent,
    READMEAgent,
    ArchitectureAgent,
    TutorialAgent,
    QualityAssessmentAgent
)


class DocumentationType(Enum):
    README = "readme"
    API_DOCS = "api_docs"
    ARCHITECTURE = "architecture"
    TUTORIAL = "tutorial"
    COMPREHENSIVE = "comprehensive"


@dataclass
class DocumentationTask:
    doc_type: DocumentationType
    priority: int
    dependencies: List[DocumentationType]
    output_path: str
    custom_instructions: Optional[str] = None


@dataclass
class DocumentationResult:
    doc_type: DocumentationType
    content: str
    quality_score: float
    suggestions: List[str]
    sources: List[str]
    success: bool


class DocumentationOrchestrator:
    """
    Orchestrates multiple documentation agents to create comprehensive project documentation
    Uses reflection loops for quality improvement and coordination
    """
    
    def __init__(self, rag_agent: SimplifiedRAGAgent, output_dir: str = "docs"):
        self.rag_agent = rag_agent
        self.output_dir = output_dir
        self.reflection_loop = rag_agent.reflection_loop
        self.orchestrator = ExecutionOrchestrator(self.reflection_loop, max_steps=8)
        
        # Initialize specialized agents
        self.agents = {
            DocumentationType.README: READMEAgent(rag_agent),
            DocumentationType.API_DOCS: APIDocumentationAgent(rag_agent),
            DocumentationType.ARCHITECTURE: ArchitectureAgent(rag_agent),
            DocumentationType.TUTORIAL: TutorialAgent(rag_agent),
        }
        
        self.quality_agent = QualityAssessmentAgent(rag_agent)
        
        # Task templates for different documentation types
        self.task_templates = {
            DocumentationType.README: self._create_readme_tasks,
            DocumentationType.API_DOCS: self._create_api_docs_tasks,
            DocumentationType.ARCHITECTURE: self._create_architecture_tasks,
            DocumentationType.TUTORIAL: self._create_tutorial_tasks,
            DocumentationType.COMPREHENSIVE: self._create_comprehensive_tasks
        }
    
    async def generate_documentation(self, 
                                   repo_path: str,
                                   doc_types: List[DocumentationType],
                                   custom_instructions: Optional[str] = None,
                                   quality_threshold: float = 0.7) -> Dict[DocumentationType, DocumentationResult]:
        """
        Generate documentation for specified types with quality assurance
        
        Args:
            repo_path: Path to repository to document
            doc_types: List of documentation types to generate
            custom_instructions: Additional instructions for generation
            quality_threshold: Minimum quality score (0-1)
            
        Returns:
            Dictionary mapping doc types to results
        """
        # Analyze repository first
        repo_context = await self.rag_agent._get_repository_context(repo_path)
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        
        results = {}
        
        # Process each documentation type
        for doc_type in doc_types:
            try:
                result = await self._generate_single_documentation(
                    doc_type, repo_path, repo_context, custom_instructions, quality_threshold
                )
                results[doc_type] = result
                
                # Save to file if successful
                if result.success:
                    await self._save_documentation(result)
                    
            except Exception as e:
                results[doc_type] = DocumentationResult(
                    doc_type=doc_type,
                    content="",
                    quality_score=0.0,
                    suggestions=[f"Generation failed: {str(e)}"],
                    sources=[],
                    success=False
                )
        
        return results
    
    async def _generate_single_documentation(self,
                                           doc_type: DocumentationType,
                                           repo_path: str,
                                           repo_context: Dict[str, Any],
                                           custom_instructions: Optional[str],
                                           quality_threshold: float) -> DocumentationResult:
        """Generate a single type of documentation with reflection loop"""
        
        # Get the appropriate agent
        if doc_type not in self.agents:
            raise ValueError(f"No agent available for documentation type: {doc_type}")
        
        agent = self.agents[doc_type]
        
        # Create task plan
        tasks = self.task_templates[doc_type](repo_path, repo_context, custom_instructions)
        
        # Execute with reflection loop
        goal = f"Generate high-quality {doc_type.value} documentation for the repository"
        
        async def execute_doc_step(instruction: str, context: List[str]) -> str:
            return await agent.execute_step(instruction, repo_path, context)
        
        success, information_gathered, steps_taken = await self.orchestrator.execute_with_reflection(
            goal=goal,
            plan=tasks,
            executor_func=execute_doc_step
        )
        
        # Generate final documentation from gathered information
        final_content = await agent.synthesize_documentation(
            information_gathered, repo_context, custom_instructions
        )
        
        # Quality assessment
        quality_score, suggestions = await self.quality_agent.assess_quality(
            final_content, doc_type, repo_context
        )
        
        # If quality is below threshold, attempt improvement
        if quality_score < quality_threshold:
            final_content = await self._improve_documentation(
                final_content, suggestions, agent, repo_context
            )
            # Re-assess quality
            quality_score, suggestions = await self.quality_agent.assess_quality(
                final_content, doc_type, repo_context
            )
        
        # Extract sources from steps
        sources = self._extract_sources_from_steps(steps_taken)
        
        return DocumentationResult(
            doc_type=doc_type,
            content=final_content,
            quality_score=quality_score,
            suggestions=suggestions,
            sources=sources,
            success=success and quality_score >= quality_threshold
        )
    
    async def _improve_documentation(self,
                                   content: str,
                                   suggestions: List[str],
                                   agent,
                                   repo_context: Dict[str, Any]) -> str:
        """Improve documentation based on quality assessment suggestions"""
        
        improvement_prompt = f"""
        Improve the following documentation based on these suggestions:
        
        Current Content:
        {content}
        
        Suggestions for Improvement:
        {chr(10).join(f"- {suggestion}" for suggestion in suggestions)}
        
        Repository Context:
        {repo_context.get('summary', 'No context available')}
        
        Please provide an improved version that addresses the suggestions while maintaining the original structure and intent.
        """
        
        return await agent.rag_agent.llm_client.generate_response(improvement_prompt)
    
    def _create_readme_tasks(self, repo_path: str, repo_context: Dict[str, Any], custom_instructions: Optional[str]) -> List[str]:
        """Create task plan for README generation"""
        tasks = [
            "Analyze the repository structure and identify main components",
            "Determine the project's purpose and core functionality",
            "Identify installation and setup requirements",
            "Find usage examples and main entry points",
            "Create sections for features, configuration, and contributing guidelines"
        ]
        
        if custom_instructions:
            tasks.append(f"Incorporate these specific requirements: {custom_instructions}")
        
        return tasks
    
    def _create_api_docs_tasks(self, repo_path: str, repo_context: Dict[str, Any], custom_instructions: Optional[str]) -> List[str]:
        """Create task plan for API documentation generation"""
        return [
            "Scan for public APIs, classes, and functions that need documentation",
            "Extract function signatures, parameters, and return types",
            "Identify code examples and usage patterns for each API",
            "Generate comprehensive API reference with examples",
            "Create categorized API documentation with navigation"
        ]
    
    def _create_architecture_tasks(self, repo_path: str, repo_context: Dict[str, Any], custom_instructions: Optional[str]) -> List[str]:
        """Create task plan for architecture documentation"""
        return [
            "Analyze the overall system architecture and component relationships",
            "Identify main modules, layers, and data flow patterns",
            "Document key design decisions and architectural patterns",
            "Create system diagrams and component interaction descriptions",
            "Explain deployment and scaling considerations"
        ]
    
    def _create_tutorial_tasks(self, repo_path: str, repo_context: Dict[str, Any], custom_instructions: Optional[str]) -> List[str]:
        """Create task plan for tutorial generation"""
        return [
            "Identify the main use cases and user journeys",
            "Create step-by-step getting started guide",
            "Develop progressive examples from basic to advanced",
            "Include troubleshooting and common issues sections",
            "Add best practices and tips for effective usage"
        ]
    
    def _create_comprehensive_tasks(self, repo_path: str, repo_context: Dict[str, Any], custom_instructions: Optional[str]) -> List[str]:
        """Create task plan for comprehensive documentation"""
        all_tasks = []
        all_tasks.extend(self._create_readme_tasks(repo_path, repo_context, custom_instructions))
        all_tasks.extend(self._create_api_docs_tasks(repo_path, repo_context, custom_instructions))
        all_tasks.extend(self._create_architecture_tasks(repo_path, repo_context, custom_instructions))
        all_tasks.extend(self._create_tutorial_tasks(repo_path, repo_context, custom_instructions))
        return all_tasks
    
    def _extract_sources_from_steps(self, steps) -> List[str]:
        """Extract source files mentioned in execution steps"""
        sources = set()
        for step in steps:
            # Simple pattern matching for file paths
            import re
            patterns = [
                r'([A-Za-z0-9_./\\-]+\.(?:py|js|ts|java|cpp|c|h|cs|go|rs|php|rb|md))',
                r'Source: ([^\n]+)',
                r'File: ([^\n]+)',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, step.output)
                sources.update(matches)
        
        return list(sources)
    
    async def _save_documentation(self, result: DocumentationResult):
        """Save documentation result to file"""
        filename_map = {
            DocumentationType.README: "README.md",
            DocumentationType.API_DOCS: "API_REFERENCE.md",
            DocumentationType.ARCHITECTURE: "ARCHITECTURE.md",
            DocumentationType.TUTORIAL: "TUTORIAL.md",
            DocumentationType.COMPREHENSIVE: "COMPREHENSIVE_DOCS.md"
        }
        
        filename = filename_map.get(result.doc_type, f"{result.doc_type.value}.md")
        file_path = os.path.join(self.output_dir, filename)
        
        # Add metadata header
        metadata = f"""<!--
Generated by Simplified RAG Agent
Type: {result.doc_type.value}
Quality Score: {result.quality_score:.2f}
Sources: {len(result.sources)} files
-->

"""
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(metadata + result.content)
    
    async def generate_documentation_report(self, results: Dict[DocumentationType, DocumentationResult]) -> str:
        """Generate a summary report of documentation generation"""
        
        report_lines = [
            "# Documentation Generation Report",
            "",
            f"Generated {len(results)} documentation types:",
            ""
        ]
        
        for doc_type, result in results.items():
            status = "✅ Success" if result.success else "❌ Failed"
            report_lines.extend([
                f"## {doc_type.value.title()}",
                f"- Status: {status}",
                f"- Quality Score: {result.quality_score:.2f}",
                f"- Sources Used: {len(result.sources)}",
                ""
            ])
            
            if result.suggestions:
                report_lines.append("### Suggestions:")
                for suggestion in result.suggestions:
                    report_lines.append(f"- {suggestion}")
                report_lines.append("")
        
        return "\n".join(report_lines)


class DocumentationWorkflow:
    """Predefined workflows for common documentation scenarios"""
    
    @staticmethod
    def get_standard_workflow() -> List[DocumentationType]:
        """Standard documentation workflow for most projects"""
        return [
            DocumentationType.README,
            DocumentationType.API_DOCS,
            DocumentationType.ARCHITECTURE
        ]
    
    @staticmethod
    def get_open_source_workflow() -> List[DocumentationType]:
        """Comprehensive workflow for open source projects"""
        return [
            DocumentationType.README,
            DocumentationType.TUTORIAL,
            DocumentationType.API_DOCS,
            DocumentationType.ARCHITECTURE
        ]
    
    @staticmethod
    def get_library_workflow() -> List[DocumentationType]:
        """Workflow optimized for libraries and frameworks"""
        return [
            DocumentationType.README,
            DocumentationType.API_DOCS,
            DocumentationType.TUTORIAL
        ]
    
    @staticmethod
    def get_enterprise_workflow() -> List[DocumentationType]:
        """Workflow for enterprise applications"""
        return [
            DocumentationType.ARCHITECTURE,
            DocumentationType.API_DOCS,
            DocumentationType.README
        ]