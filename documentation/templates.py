"""
Documentation Templates and Formatters
Provides templates and formatting utilities for consistent documentation generation
"""

from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
from datetime import datetime


class DocumentationTemplate(ABC):
    """Base class for documentation templates"""
    
    @abstractmethod
    def render(self, content: Dict[str, Any]) -> str:
        """Render template with provided content"""
        pass


class READMETemplate(DocumentationTemplate):
    """Template for README.md files"""
    
    def render(self, content: Dict[str, Any]) -> str:
        """Render README template"""
        
        project_name = content.get('project_name', 'Project')
        description = content.get('description', 'A software project')
        features = content.get('features', [])
        installation = content.get('installation', 'pip install project')
        usage = content.get('usage', 'See documentation for usage examples')
        examples = content.get('examples', [])
        contributing = content.get('contributing', 'Contributions welcome! Please read our contributing guidelines.')
        license_info = content.get('license', 'MIT')
        
        template = f"""# {project_name}

{description}

## Features

{self._format_list(features) if features else "- Feature documentation coming soon"}

## Installation

```bash
{installation}
```

## Quick Start

{usage}

## Examples

{self._format_examples(examples) if examples else "Examples coming soon"}

## Configuration

{content.get('configuration', 'Configuration options will be documented here.')}

## Contributing

{contributing}

## License

This project is licensed under the {license_info} License.

## Support

{content.get('support', 'For support, please open an issue on the project repository.')}
"""
        
        return template.strip()
    
    def _format_list(self, items: List[str]) -> str:
        """Format list items as markdown bullets"""
        return '\n'.join(f"- {item}" for item in items)
    
    def _format_examples(self, examples: List[Dict[str, str]]) -> str:
        """Format code examples"""
        formatted = []
        for i, example in enumerate(examples, 1):
            title = example.get('title', f'Example {i}')
            code = example.get('code', '')
            description = example.get('description', '')
            
            formatted.append(f"### {title}")
            if description:
                formatted.append(f"{description}")
            formatted.append(f"```python\n{code}\n```")
            formatted.append("")
        
        return '\n'.join(formatted)


class APIDocumentationTemplate(DocumentationTemplate):
    """Template for API documentation"""
    
    def render(self, content: Dict[str, Any]) -> str:
        """Render API documentation template"""
        
        project_name = content.get('project_name', 'Project')
        overview = content.get('overview', 'API Reference')
        classes = content.get('classes', [])
        functions = content.get('functions', [])
        
        template = f"""# {project_name} API Reference

{overview}

## Table of Contents

{self._generate_toc(classes, functions)}

## Classes

{self._format_classes(classes) if classes else "No classes documented yet."}

## Functions

{self._format_functions(functions) if functions else "No functions documented yet."}

## Error Handling

{content.get('error_handling', 'Error handling documentation coming soon.')}

## Examples

{content.get('examples', 'Usage examples coming soon.')}
"""
        
        return template.strip()
    
    def _generate_toc(self, classes: List[Dict], functions: List[Dict]) -> str:
        """Generate table of contents"""
        toc_items = []
        
        if classes:
            toc_items.append("- [Classes](#classes)")
            for cls in classes:
                class_name = cls.get('name', 'Unknown')
                toc_items.append(f"  - [{class_name}](#{class_name.lower()})")
        
        if functions:
            toc_items.append("- [Functions](#functions)")
            for func in functions:
                func_name = func.get('name', 'Unknown')
                toc_items.append(f"  - [{func_name}](#{func_name.lower()})")
        
        return '\n'.join(toc_items)
    
    def _format_classes(self, classes: List[Dict]) -> str:
        """Format class documentation"""
        formatted = []
        
        for cls in classes:
            name = cls.get('name', 'Unknown')
            description = cls.get('description', 'No description available')
            methods = cls.get('methods', [])
            
            formatted.append(f"### {name}")
            formatted.append(f"{description}")
            formatted.append("")
            
            if methods:
                formatted.append("#### Methods")
                formatted.append("")
                for method in methods:
                    formatted.append(self._format_method(method))
                formatted.append("")
        
        return '\n'.join(formatted)
    
    def _format_functions(self, functions: List[Dict]) -> str:
        """Format function documentation"""
        formatted = []
        
        for func in functions:
            formatted.append(self._format_function(func))
            formatted.append("")
        
        return '\n'.join(formatted)
    
    def _format_function(self, func: Dict) -> str:
        """Format a single function"""
        name = func.get('name', 'unknown')
        signature = func.get('signature', f'{name}()')
        description = func.get('description', 'No description available')
        parameters = func.get('parameters', [])
        returns = func.get('returns', 'None')
        example = func.get('example', '')
        
        lines = [
            f"### {name}",
            "",
            f"```python\n{signature}\n```",
            "",
            description,
            ""
        ]
        
        if parameters:
            lines.append("**Parameters:**")
            lines.append("")
            for param in parameters:
                param_name = param.get('name', 'param')
                param_type = param.get('type', 'Any')
                param_desc = param.get('description', 'No description')
                lines.append(f"- `{param_name}` ({param_type}): {param_desc}")
            lines.append("")
        
        lines.extend([
            f"**Returns:** {returns}",
            ""
        ])
        
        if example:
            lines.extend([
                "**Example:**",
                "",
                f"```python\n{example}\n```",
                ""
            ])
        
        return '\n'.join(lines)
    
    def _format_method(self, method: Dict) -> str:
        """Format a class method"""
        return self._format_function(method)  # Same format as functions


class ArchitectureTemplate(DocumentationTemplate):
    """Template for architecture documentation"""
    
    def render(self, content: Dict[str, Any]) -> str:
        """Render architecture documentation template"""
        
        project_name = content.get('project_name', 'Project')
        overview = content.get('overview', 'System architecture overview')
        components = content.get('components', [])
        data_flow = content.get('data_flow', 'Data flow documentation coming soon')
        decisions = content.get('design_decisions', [])
        
        template = f"""# {project_name} Architecture

{overview}

## System Overview

{content.get('system_overview', 'High-level system description coming soon.')}

## Components

{self._format_components(components) if components else "Component documentation coming soon."}

## Data Flow

{data_flow}

## Design Decisions

{self._format_design_decisions(decisions) if decisions else "Design decisions documentation coming soon."}

## Directory Structure

{self._format_directory_structure(content.get('directory_structure', {}))}

## Dependencies

{content.get('dependencies', 'Dependency documentation coming soon.')}

## Deployment

{content.get('deployment', 'Deployment documentation coming soon.')}

## Performance Considerations

{content.get('performance', 'Performance considerations coming soon.')}

## Security

{content.get('security', 'Security considerations coming soon.')}
"""
        
        return template.strip()
    
    def _format_components(self, components: List[Dict]) -> str:
        """Format component descriptions"""
        formatted = []
        
        for component in components:
            name = component.get('name', 'Unknown Component')
            description = component.get('description', 'No description available')
            responsibilities = component.get('responsibilities', [])
            interfaces = component.get('interfaces', [])
            
            formatted.append(f"### {name}")
            formatted.append(f"{description}")
            formatted.append("")
            
            if responsibilities:
                formatted.append("**Responsibilities:**")
                for resp in responsibilities:
                    formatted.append(f"- {resp}")
                formatted.append("")
            
            if interfaces:
                formatted.append("**Interfaces:**")
                for interface in interfaces:
                    formatted.append(f"- {interface}")
                formatted.append("")
        
        return '\n'.join(formatted)
    
    def _format_design_decisions(self, decisions: List[Dict]) -> str:
        """Format design decisions"""
        formatted = []
        
        for decision in decisions:
            title = decision.get('title', 'Design Decision')
            context = decision.get('context', 'No context provided')
            decision_text = decision.get('decision', 'No decision documented')
            consequences = decision.get('consequences', [])
            
            formatted.extend([
                f"### {title}",
                "",
                f"**Context:** {context}",
                "",
                f"**Decision:** {decision_text}",
                ""
            ])
            
            if consequences:
                formatted.append("**Consequences:**")
                for consequence in consequences:
                    formatted.append(f"- {consequence}")
                formatted.append("")
        
        return '\n'.join(formatted)
    
    def _format_directory_structure(self, structure: Dict) -> str:
        """Format directory structure"""
        if not structure:
            return "Directory structure documentation coming soon."
        
        formatted = ["```"]
        formatted.extend(self._build_tree(structure))
        formatted.append("```")
        
        return '\n'.join(formatted)
    
    def _build_tree(self, structure: Dict, prefix: str = "") -> List[str]:
        """Build directory tree representation"""
        lines = []
        items = list(structure.items())
        
        for i, (name, content) in enumerate(items):
            is_last = i == len(items) - 1
            current_prefix = "└── " if is_last else "├── "
            lines.append(f"{prefix}{current_prefix}{name}")
            
            if isinstance(content, dict):
                extension_prefix = "    " if is_last else "│   "
                lines.extend(self._build_tree(content, prefix + extension_prefix))
        
        return lines


class TutorialTemplate(DocumentationTemplate):
    """Template for tutorial documentation"""
    
    def render(self, content: Dict[str, Any]) -> str:
        """Render tutorial template"""
        
        project_name = content.get('project_name', 'Project')
        overview = content.get('overview', 'Tutorial overview')
        prerequisites = content.get('prerequisites', [])
        steps = content.get('steps', [])
        
        template = f"""# {project_name} Tutorial

{overview}

## Prerequisites

{self._format_prerequisites(prerequisites) if prerequisites else "No specific prerequisites."}

## Getting Started

{self._format_tutorial_steps(steps) if steps else "Tutorial steps coming soon."}

## Common Use Cases

{content.get('use_cases', 'Common use cases coming soon.')}

## Troubleshooting

{content.get('troubleshooting', 'Troubleshooting guide coming soon.')}

## Best Practices

{content.get('best_practices', 'Best practices coming soon.')}

## Next Steps

{content.get('next_steps', 'Advanced topics and next steps coming soon.')}
"""
        
        return template.strip()
    
    def _format_prerequisites(self, prerequisites: List[str]) -> str:
        """Format prerequisites list"""
        return '\n'.join(f"- {prereq}" for prereq in prerequisites)
    
    def _format_tutorial_steps(self, steps: List[Dict]) -> str:
        """Format tutorial steps"""
        formatted = []
        
        for i, step in enumerate(steps, 1):
            title = step.get('title', f'Step {i}')
            description = step.get('description', 'No description')
            code = step.get('code', '')
            notes = step.get('notes', '')
            
            formatted.append(f"### Step {i}: {title}")
            formatted.append(f"{description}")
            formatted.append("")
            
            if code:
                formatted.append("```python")
                formatted.append(code)
                formatted.append("```")
                formatted.append("")
            
            if notes:
                formatted.append(f"**Note:** {notes}")
                formatted.append("")
        
        return '\n'.join(formatted)


class DocumentationTemplates:
    """Registry of documentation templates"""
    
    def __init__(self):
        self.templates = {
            'readme': READMETemplate(),
            'api_docs': APIDocumentationTemplate(),
            'architecture': ArchitectureTemplate(),
            'tutorial': TutorialTemplate()
        }
    
    def get_template(self, template_type: str) -> DocumentationTemplate:
        """Get template by type"""
        if template_type not in self.templates:
            raise ValueError(f"Unknown template type: {template_type}")
        return self.templates[template_type]
    
    def render(self, template_type: str, content: Dict[str, Any]) -> str:
        """Render template with content"""
        template = self.get_template(template_type)
        return template.render(content)


class MarkdownFormatter:
    """Utilities for formatting markdown content"""
    
    @staticmethod
    def add_metadata(content: str, metadata: Dict[str, Any]) -> str:
        """Add metadata header to markdown content"""
        meta_lines = [
            "---",
            f"title: {metadata.get('title', 'Documentation')}",
            f"description: {metadata.get('description', 'Generated documentation')}",
            f"date: {metadata.get('date', datetime.now().isoformat())}",
            f"generator: {metadata.get('generator', 'Simplified RAG Agent')}",
            "---",
            ""
        ]
        
        return '\n'.join(meta_lines) + content
    
    @staticmethod
    def add_table_of_contents(content: str) -> str:
        """Generate and add table of contents"""
        import re
        
        # Find all headers
        headers = re.findall(r'^(#{1,6})\s+(.+)$', content, re.MULTILINE)
        
        if not headers:
            return content
        
        toc_lines = ["## Table of Contents", ""]
        
        for level_hash, title in headers:
            level = len(level_hash)
            indent = "  " * (level - 1)
            anchor = title.lower().replace(' ', '-').replace('[^a-z0-9-]', '')
            toc_lines.append(f"{indent}- [{title}](#{anchor})")
        
        toc_lines.append("")
        
        # Insert TOC after first header
        lines = content.split('\n')
        insert_index = 0
        
        for i, line in enumerate(lines):
            if line.startswith('#'):
                insert_index = i + 1
                break
        
        lines.insert(insert_index, '\n'.join(toc_lines))
        return '\n'.join(lines)
    
    @staticmethod
    def format_code_blocks(content: str, language: str = "python") -> str:
        """Ensure code blocks have proper language tags"""
        import re
        
        # Find code blocks without language specification
        pattern = r'```\n((?:(?!```)[\s\S])*)\n```'
        
        def replace_code_block(match):
            code_content = match.group(1)
            return f'```{language}\n{code_content}\n```'
        
        return re.sub(pattern, replace_code_block, content)


class HTMLFormatter:
    """Utilities for converting markdown to HTML"""
    
    @staticmethod
    def markdown_to_html(markdown_content: str) -> str:
        """Convert markdown to HTML (basic implementation)"""
        try:
            import markdown
            return markdown.markdown(markdown_content, extensions=['codehilite', 'toc'])
        except ImportError:
            # Fallback basic HTML conversion
            return HTMLFormatter._basic_markdown_to_html(markdown_content)
    
    @staticmethod
    def _basic_markdown_to_html(content: str) -> str:
        """Basic markdown to HTML conversion"""
        import re
        
        html = content
        
        # Headers
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        
        # Code blocks
        html = re.sub(r'```(\w+)?\n(.*?)\n```', r'<pre><code class="\1">\2</code></pre>', 
                     html, flags=re.DOTALL)
        
        # Inline code
        html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)
        
        # Bold and italic
        html = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', html)
        
        # Lists
        html = re.sub(r'^- (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
        
        # Paragraphs
        paragraphs = html.split('\n\n')
        html_paragraphs = []
        for p in paragraphs:
            if not p.strip():
                continue
            if p.startswith('<'):
                html_paragraphs.append(p)
            else:
                html_paragraphs.append(f'<p>{p}</p>')
        
        return '\n'.join(html_paragraphs)