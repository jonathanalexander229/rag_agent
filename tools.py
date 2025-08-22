"""
Code Analysis Tools and Utilities
"""

import os
import ast
import re
import json
from typing import List, Dict, Any, Optional, Set
from pathlib import Path
from dataclasses import dataclass


@dataclass
class CodeEntity:
    name: str
    type: str  # 'class', 'function', 'method', 'variable'
    file_path: str
    line_number: int
    content: str
    docstring: Optional[str] = None


@dataclass
class FileAnalysis:
    file_path: str
    language: str
    entities: List[CodeEntity]
    imports: List[str]
    complexity_score: float
    lines_of_code: int


class CodeAnalyzer:
    """Analyzes code structure and extracts entities"""
    
    def __init__(self):
        self.language_extensions = {
            '.py': 'python',
            '.js': 'javascript', 
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.h': 'c',
            '.cs': 'csharp',
            '.go': 'go',
            '.rs': 'rust',
            '.php': 'php',
            '.rb': 'ruby'
        }
    
    def analyze_file(self, file_path: str) -> Optional[FileAnalysis]:
        """Analyze a single code file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            file_ext = Path(file_path).suffix.lower()
            language = self.language_extensions.get(file_ext, 'unknown')
            
            if language == 'python':
                return self._analyze_python_file(file_path, content)
            else:
                return self._analyze_generic_file(file_path, content, language)
                
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return None
    
    def _analyze_python_file(self, file_path: str, content: str) -> FileAnalysis:
        """Analyze Python file using AST"""
        entities = []
        imports = []
        
        try:
            tree = ast.parse(content)
            lines = content.split('\n')
            
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports.extend(self._extract_import_names(node))
                
                elif isinstance(node, ast.ClassDef):
                    entity = CodeEntity(
                        name=node.name,
                        type='class',
                        file_path=file_path,
                        line_number=node.lineno,
                        content=self._get_node_content(content, node),
                        docstring=ast.get_docstring(node)
                    )
                    entities.append(entity)
                
                elif isinstance(node, ast.FunctionDef):
                    # Determine if it's a method or function
                    entity_type = 'method' if self._is_method(node, tree) else 'function'
                    
                    entity = CodeEntity(
                        name=node.name,
                        type=entity_type,
                        file_path=file_path,
                        line_number=node.lineno,
                        content=self._get_node_content(content, node),
                        docstring=ast.get_docstring(node)
                    )
                    entities.append(entity)
        
        except SyntaxError:
            # Fallback to regex-based analysis
            return self._analyze_generic_file(file_path, content, 'python')
        
        return FileAnalysis(
            file_path=file_path,
            language='python',
            entities=entities,
            imports=imports,
            complexity_score=self._calculate_complexity(content),
            lines_of_code=len([line for line in content.split('\n') if line.strip()])
        )
    
    def _analyze_generic_file(self, file_path: str, content: str, language: str) -> FileAnalysis:
        """Generic analysis using regex patterns"""
        entities = []
        imports = []
        lines = content.split('\n')
        
        # Language-specific patterns
        patterns = self._get_language_patterns(language)
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            
            # Check for imports
            for import_pattern in patterns.get('imports', []):
                if re.match(import_pattern, line):
                    imports.append(line)
            
            # Check for classes
            for class_pattern in patterns.get('classes', []):
                match = re.search(class_pattern, line)
                if match:
                    class_name = match.group(1)
                    entity = CodeEntity(
                        name=class_name,
                        type='class',
                        file_path=file_path,
                        line_number=line_num,
                        content=line
                    )
                    entities.append(entity)
            
            # Check for functions
            for func_pattern in patterns.get('functions', []):
                match = re.search(func_pattern, line)
                if match:
                    func_name = match.group(1)
                    entity = CodeEntity(
                        name=func_name,
                        type='function',
                        file_path=file_path,
                        line_number=line_num,
                        content=line
                    )
                    entities.append(entity)
        
        return FileAnalysis(
            file_path=file_path,
            language=language,
            entities=entities,
            imports=imports,
            complexity_score=self._calculate_complexity(content),
            lines_of_code=len([line for line in lines if line.strip()])
        )
    
    def _get_language_patterns(self, language: str) -> Dict[str, List[str]]:
        """Get regex patterns for different languages"""
        patterns = {
            'javascript': {
                'imports': [r'^import\s+.*', r'^const\s+.*=\s+require\('],
                'classes': [r'class\s+(\w+)'],
                'functions': [r'function\s+(\w+)', r'(\w+)\s*:\s*function', r'(\w+)\s*=\s*\(.*\)\s*=>']
            },
            'typescript': {
                'imports': [r'^import\s+.*', r'^const\s+.*=\s+require\('],
                'classes': [r'class\s+(\w+)', r'interface\s+(\w+)'],
                'functions': [r'function\s+(\w+)', r'(\w+)\s*\([^)]*\)\s*:', r'(\w+)\s*=\s*\(.*\)\s*=>']
            },
            'java': {
                'imports': [r'^import\s+.*'],
                'classes': [r'class\s+(\w+)', r'interface\s+(\w+)', r'enum\s+(\w+)'],
                'functions': [r'(?:public|private|protected)?\s*(?:static)?\s*\w+\s+(\w+)\s*\(']
            },
            'cpp': {
                'imports': [r'^#include\s+.*'],
                'classes': [r'class\s+(\w+)', r'struct\s+(\w+)'],
                'functions': [r'\w+\s+(\w+)\s*\([^)]*\)\s*{']
            },
            'go': {
                'imports': [r'^import\s+.*'],
                'classes': [r'type\s+(\w+)\s+struct'],
                'functions': [r'func\s+(\w+)\s*\(', r'func\s+\([^)]*\)\s+(\w+)\s*\(']
            }
        }
        
        return patterns.get(language, {
            'imports': [],
            'classes': [r'class\s+(\w+)'],
            'functions': [r'function\s+(\w+)', r'def\s+(\w+)']
        })
    
    def _extract_import_names(self, node) -> List[str]:
        """Extract import names from AST node"""
        imports = []
        
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ''
            for alias in node.names:
                imports.append(f"{module}.{alias.name}" if module else alias.name)
        
        return imports
    
    def _get_node_content(self, content: str, node) -> str:
        """Extract source code for an AST node"""
        try:
            return ast.get_source_segment(content, node) or f"# {node.__class__.__name__}"
        except:
            return f"# {node.__class__.__name__} at line {getattr(node, 'lineno', 0)}"
    
    def _is_method(self, func_node, tree) -> bool:
        """Check if a function is a method (inside a class)"""
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if func_node in ast.walk(node):
                    return True
        return False
    
    def _calculate_complexity(self, content: str) -> float:
        """Calculate a simple complexity score"""
        lines = content.split('\n')
        complexity_indicators = [
            'if ', 'elif ', 'else:', 'for ', 'while ', 'try:', 'except:', 
            'switch', 'case', '&&', '||', '?', ':'
        ]
        
        complexity = 0
        for line in lines:
            line_lower = line.lower()
            for indicator in complexity_indicators:
                complexity += line_lower.count(indicator)
        
        # Normalize by lines of code
        loc = len([line for line in lines if line.strip()])
        return complexity / max(loc, 1)


class RepositoryAnalyzer:
    """Analyzes entire repository structure"""
    
    def __init__(self):
        self.code_analyzer = CodeAnalyzer()
        self.ignore_patterns = {
            'directories': {'.git', '.vscode', '__pycache__', 'node_modules', '.pytest_cache'},
            'files': {'.gitignore', '.env', '.pyc'}
        }
    
    def analyze_repository(self, repo_path: str) -> Dict[str, Any]:
        """Analyze entire repository and return summary"""
        analysis = {
            'repo_path': repo_path,
            'total_files': 0,
            'code_files': 0,
            'languages': {},
            'entities': {
                'classes': [],
                'functions': [],
                'methods': []
            },
            'file_analyses': [],
            'imports_graph': {},
            'complexity_stats': {
                'average': 0.0,
                'max': 0.0,
                'total_loc': 0
            }
        }
        
        complexity_scores = []
        total_loc = 0
        
        for root, dirs, files in os.walk(repo_path):
            # Filter out ignored directories
            dirs[:] = [d for d in dirs if d not in self.ignore_patterns['directories']]
            
            for file in files:
                if any(pattern in file for pattern in self.ignore_patterns['files']):
                    continue
                
                analysis['total_files'] += 1
                file_path = os.path.join(root, file)
                
                file_analysis = self.code_analyzer.analyze_file(file_path)
                if file_analysis:
                    analysis['code_files'] += 1
                    analysis['file_analyses'].append(file_analysis)
                    
                    # Update language statistics
                    lang = file_analysis.language
                    if lang not in analysis['languages']:
                        analysis['languages'][lang] = {'files': 0, 'loc': 0}
                    analysis['languages'][lang]['files'] += 1
                    analysis['languages'][lang]['loc'] += file_analysis.lines_of_code
                    
                    # Collect entities
                    for entity in file_analysis.entities:
                        if entity.type in analysis['entities']:
                            analysis['entities'][entity.type].append({
                                'name': entity.name,
                                'file': entity.file_path,
                                'line': entity.line_number
                            })
                    
                    # Update complexity stats
                    complexity_scores.append(file_analysis.complexity_score)
                    total_loc += file_analysis.lines_of_code
                    
                    # Build imports graph
                    if file_analysis.imports:
                        analysis['imports_graph'][file_path] = file_analysis.imports
        
        # Calculate complexity statistics
        if complexity_scores:
            analysis['complexity_stats']['average'] = sum(complexity_scores) / len(complexity_scores)
            analysis['complexity_stats']['max'] = max(complexity_scores)
        analysis['complexity_stats']['total_loc'] = total_loc
        
        return analysis
    
    def find_entry_points(self, repo_path: str) -> List[str]:
        """Find likely entry points for the application"""
        entry_candidates = [
            'main.py', 'app.py', 'server.py', 'run.py',
            'index.js', 'main.js', 'server.js', 'app.js',
            'Main.java', 'Application.java',
            'main.cpp', 'main.c'
        ]
        
        entry_points = []
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file in entry_candidates:
                    entry_points.append(os.path.join(root, file))
        
        return entry_points
    
    def get_architecture_summary(self, analysis: Dict[str, Any]) -> str:
        """Generate a high-level architecture summary"""
        summary_parts = []
        
        # Repository overview
        summary_parts.append(f"Repository: {analysis['repo_path']}")
        summary_parts.append(f"Total files: {analysis['total_files']}")
        summary_parts.append(f"Code files: {analysis['code_files']}")
        
        # Language breakdown
        if analysis['languages']:
            summary_parts.append("\nLanguages:")
            for lang, stats in analysis['languages'].items():
                summary_parts.append(f"  {lang}: {stats['files']} files, {stats['loc']} LOC")
        
        # Entity summary
        entity_counts = {k: len(v) for k, v in analysis['entities'].items()}
        if any(entity_counts.values()):
            summary_parts.append(f"\nCode entities:")
            for entity_type, count in entity_counts.items():
                if count > 0:
                    summary_parts.append(f"  {entity_type}: {count}")
        
        # Complexity
        complexity = analysis['complexity_stats']
        summary_parts.append(f"\nComplexity: avg={complexity['average']:.2f}, max={complexity['max']:.2f}")
        summary_parts.append(f"Total lines of code: {complexity['total_loc']}")
        
        return '\n'.join(summary_parts)


class QueryProcessor:
    """Processes and analyzes user queries"""
    
    def __init__(self):
        self.entity_patterns = [
            r'\b(?:class|Class)\s+(\w+)',
            r'\b(?:function|Function)\s+(\w+)',
            r'\b(?:method|Method)\s+(\w+)',
            r'(\w+Controller)\b',
            r'(\w+Service)\b',
            r'(\w+Manager)\b',
            r'(\w+Model)\b'
        ]
    
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query to understand user intent"""
        analysis = {
            'query': query,
            'intent': self._classify_intent(query),
            'entities': self._extract_entities(query),
            'scope': self._determine_scope(query),
            'complexity': self._estimate_complexity(query)
        }
        
        return analysis
    
    def _classify_intent(self, query: str) -> str:
        """Classify the type of query"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['how', 'explain', 'describe']):
            return 'explanation'
        elif any(word in query_lower for word in ['list', 'show', 'find', 'get']):
            return 'retrieval'
        elif any(word in query_lower for word in ['architecture', 'structure', 'design']):
            return 'architectural'
        elif any(word in query_lower for word in ['implement', 'create', 'add']):
            return 'implementation'
        else:
            return 'general'
    
    def _extract_entities(self, query: str) -> List[str]:
        """Extract entity references from query"""
        entities = []
        
        for pattern in self.entity_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            entities.extend(matches)
        
        # Also look for CamelCase words
        camel_case = re.findall(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)*\b', query)
        entities.extend(camel_case)
        
        return list(set(entities))
    
    def _determine_scope(self, query: str) -> str:
        """Determine the scope of the query"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['entire', 'whole', 'all', 'complete']):
            return 'global'
        elif any(word in query_lower for word in ['specific', 'this', 'that']):
            return 'specific'
        else:
            return 'moderate'
    
    def _estimate_complexity(self, query: str) -> str:
        """Estimate complexity of answering the query"""
        query_lower = query.lower()
        
        complexity_indicators = {
            'high': ['architecture', 'design', 'system', 'complete', 'comprehensive'],
            'medium': ['explain', 'how', 'implement', 'analysis'],
            'low': ['what', 'where', 'list', 'show', 'find']
        }
        
        for level, indicators in complexity_indicators.items():
            if any(indicator in query_lower for indicator in indicators):
                return level
        
        return 'medium'