"""
Retrieval Strategies for Code Analysis
Auto-selects the best approach based on query characteristics
"""

import re
import os
import ast
import pickle
import networkx as nx
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from abc import ABC, abstractmethod

import chromadb
from chromadb.config import Settings


class StrategyType(Enum):
    GRAPH_BASED = "graph_based"
    VECTOR_SEARCH = "vector_search" 
    COMPREHENSIVE = "comprehensive"


@dataclass
class RetrievalResult:
    content: str
    source: str
    score: float
    strategy_used: StrategyType


class RetrievalStrategy(ABC):
    """Base class for retrieval strategies"""
    
    @abstractmethod
    async def retrieve(self, query: str, repo_path: str, top_k: int = 5) -> List[RetrievalResult]:
        pass
    
    @abstractmethod
    def is_suitable_for_query(self, query: str) -> float:
        """Return confidence score (0-1) for handling this query"""
        pass


class GraphBasedRetrieval(RetrievalStrategy):
    """Graph-based retrieval for specific code entities"""
    
    def __init__(self, cache_dir: str = ".cache"):
        self.cache_dir = cache_dir
        self.graph_cache = {}
    
    def is_suitable_for_query(self, query: str) -> float:
        """High confidence for specific entity queries"""
        entity_patterns = [
            r'\b(class|function|method|variable)\s+\w+',
            r'\w+Controller\b',
            r'\w+Service\b', 
            r'\w+Model\b',
            r'\w+Manager\b',
            r'how does \w+ work',
            r'explain \w+',
            r'show me \w+'
        ]
        
        query_lower = query.lower()
        score = 0.0
        
        for pattern in entity_patterns:
            if re.search(pattern, query_lower):
                score = max(score, 0.9)
        
        # Boost for specific code-related terms
        code_terms = ['implementation', 'definition', 'usage', 'calls', 'depends']
        for term in code_terms:
            if term in query_lower:
                score = max(score, 0.7)
        
        return score
    
    async def retrieve(self, query: str, repo_path: str, top_k: int = 5) -> List[RetrievalResult]:
        """Retrieve using code graph analysis"""
        graph = await self._build_or_load_graph(repo_path)
        
        # Extract entities from query
        entities = self._extract_entities_from_query(query)
        
        results = []
        for entity in entities:
            # Find matching nodes in graph
            matching_nodes = self._find_matching_nodes(graph, entity)
            
            for node in matching_nodes[:top_k]:
                if 'content' in graph.nodes[node]:
                    result = RetrievalResult(
                        content=graph.nodes[node]['content'],
                        source=graph.nodes[node].get('file_path', 'unknown'),
                        score=0.9,  # High confidence for exact matches
                        strategy_used=StrategyType.GRAPH_BASED
                    )
                    results.append(result)
        
        return results[:top_k]
    
    async def _build_or_load_graph(self, repo_path: str) -> nx.DiGraph:
        """Build or load cached code graph"""
        cache_file = os.path.join(self.cache_dir, f"graph_{hash(repo_path)}.pkl")
        
        if os.path.exists(cache_file):
            with open(cache_file, 'rb') as f:
                return pickle.load(f)
        
        graph = self._build_code_graph(repo_path)
        
        # Cache the graph
        os.makedirs(self.cache_dir, exist_ok=True)
        with open(cache_file, 'wb') as f:
            pickle.dump(graph, f)
        
        return graph
    
    def _build_code_graph(self, repo_path: str) -> nx.DiGraph:
        """Build graph from code repository"""
        graph = nx.DiGraph()
        
        for root, dirs, files in os.walk(repo_path):
            # Skip common ignore patterns
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__']]
            
            for file in files:
                if file.endswith(('.py', '.js', '.ts', '.java', '.cpp', '.c', '.h')):
                    file_path = os.path.join(root, file)
                    try:
                        self._analyze_file_for_graph(file_path, graph)
                    except Exception as e:
                        print(f"Error analyzing {file_path}: {e}")
        
        return graph
    
    def _analyze_file_for_graph(self, file_path: str, graph: nx.DiGraph):
        """Analyze a single file and add nodes/edges to graph"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        if file_path.endswith('.py'):
            self._analyze_python_file(file_path, content, graph)
        else:
            # Basic analysis for other languages
            self._analyze_generic_file(file_path, content, graph)
    
    def _analyze_python_file(self, file_path: str, content: str, graph: nx.DiGraph):
        """Analyze Python file using AST"""
        try:
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_id = f"class:{node.name}"
                    graph.add_node(class_id, 
                                 type='class',
                                 name=node.name,
                                 file_path=file_path,
                                 content=ast.get_source_segment(content, node) or f"class {node.name}")
                
                elif isinstance(node, ast.FunctionDef):
                    func_id = f"function:{node.name}"
                    graph.add_node(func_id,
                                 type='function', 
                                 name=node.name,
                                 file_path=file_path,
                                 content=ast.get_source_segment(content, node) or f"def {node.name}")
                
        except SyntaxError:
            # Fallback to regex-based analysis
            self._analyze_generic_file(file_path, content, graph)
    
    def _analyze_generic_file(self, file_path: str, content: str, graph: nx.DiGraph):
        """Generic analysis using regex patterns"""
        # Class patterns
        class_matches = re.findall(r'class\s+(\w+)', content)
        for class_name in class_matches:
            class_id = f"class:{class_name}"
            graph.add_node(class_id,
                         type='class',
                         name=class_name, 
                         file_path=file_path,
                         content=f"class {class_name}")
        
        # Function patterns (various languages)
        func_patterns = [
            r'function\s+(\w+)',  # JavaScript
            r'def\s+(\w+)',       # Python
            r'void\s+(\w+)\s*\(',  # C/C++/Java
            r'(\w+)\s*\([^)]*\)\s*{',  # Generic function pattern
        ]
        
        for pattern in func_patterns:
            func_matches = re.findall(pattern, content)
            for func_name in func_matches:
                func_id = f"function:{func_name}"
                graph.add_node(func_id,
                             type='function',
                             name=func_name,
                             file_path=file_path,
                             content=f"function {func_name}")
    
    def _extract_entities_from_query(self, query: str) -> List[str]:
        """Extract entity names from natural language query"""
        entities = []
        
        # Look for specific patterns
        patterns = [
            r'(?:class|Class)\s+(\w+)',
            r'(?:function|Function)\s+(\w+)', 
            r'(\w+Controller)',
            r'(\w+Service)',
            r'(\w+Model)',
            r'(\w+Manager)',
            r'explain\s+(\w+)',
            r'how\s+does\s+(\w+)\s+work',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            entities.extend(matches)
        
        # Also look for CamelCase words (likely class names)
        camel_case = re.findall(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)*\b', query)
        entities.extend(camel_case)
        
        return list(set(entities))  # Remove duplicates
    
    def _find_matching_nodes(self, graph: nx.DiGraph, entity: str) -> List[str]:
        """Find graph nodes matching an entity"""
        matches = []
        
        for node_id, data in graph.nodes(data=True):
            node_name = data.get('name', '')
            
            # Exact match
            if node_name.lower() == entity.lower():
                matches.append(node_id)
            # Partial match
            elif entity.lower() in node_name.lower() or node_name.lower() in entity.lower():
                matches.append(node_id)
        
        return matches


class VectorSearchRetrieval(RetrievalStrategy):
    """Vector-based retrieval for general queries"""
    
    def __init__(self, cache_dir: str = ".cache", embedding_model: str = "nomic-embed-text"):
        self.cache_dir = cache_dir
        self.embedding_model = embedding_model
        self.client = None
    
    def is_suitable_for_query(self, query: str) -> float:
        """Good baseline for most queries"""
        return 0.6  # Always viable as fallback
    
    async def retrieve(self, query: str, repo_path: str, top_k: int = 5) -> List[RetrievalResult]:
        """Retrieve using vector similarity search"""
        collection = await self._get_or_create_collection(repo_path)
        
        # Query the collection
        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        retrieval_results = []
        if results['documents'] and results['documents'][0]:
            for i, (doc, metadata, distance) in enumerate(zip(
                results['documents'][0],
                results['metadatas'][0], 
                results['distances'][0]
            )):
                result = RetrievalResult(
                    content=doc,
                    source=metadata.get('file_path', 'unknown'),
                    score=1.0 - distance,  # Convert distance to similarity score
                    strategy_used=StrategyType.VECTOR_SEARCH
                )
                retrieval_results.append(result)
        
        return retrieval_results
    
    async def _get_or_create_collection(self, repo_path: str):
        """Get or create vector collection for repository"""
        if self.client is None:
            self.client = chromadb.PersistentClient(
                path=os.path.join(self.cache_dir, "vector_store"),
                settings=Settings(anonymized_telemetry=False)
            )
        
        collection_name = f"repo_{hash(repo_path)}"
        
        try:
            collection = self.client.get_collection(collection_name)
            return collection
        except Exception:
            # Collection doesn't exist, create it
            collection = self.client.create_collection(collection_name)
            await self._index_repository(collection, repo_path)
            return collection
    
    async def _index_repository(self, collection, repo_path: str):
        """Index repository content into vector store"""
        documents = []
        metadatas = []
        ids = []
        
        for root, dirs, files in os.walk(repo_path):
            # Skip common ignore patterns
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__']]
            
            for file in files:
                if self._should_index_file(file):
                    file_path = os.path.join(root, file)
                    try:
                        content = self._read_file_content(file_path)
                        if content.strip():
                            documents.append(content)
                            metadatas.append({
                                'file_path': file_path,
                                'file_name': file
                            })
                            ids.append(f"doc_{len(documents)}")
                    except Exception as e:
                        print(f"Error indexing {file_path}: {e}")
        
        if documents:
            # Add documents in batches to avoid memory issues
            batch_size = 100
            for i in range(0, len(documents), batch_size):
                batch_docs = documents[i:i+batch_size]
                batch_metas = metadatas[i:i+batch_size] 
                batch_ids = ids[i:i+batch_size]
                
                collection.add(
                    documents=batch_docs,
                    metadatas=batch_metas,
                    ids=batch_ids
                )
    
    def _should_index_file(self, filename: str) -> bool:
        """Determine if file should be indexed"""
        code_extensions = {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.h', 
                          '.cs', '.go', '.rs', '.php', '.rb', '.kt', '.swift'}
        doc_extensions = {'.md', '.txt', '.rst', '.adoc'}
        
        file_ext = Path(filename).suffix.lower()
        return file_ext in code_extensions or file_ext in doc_extensions
    
    def _read_file_content(self, file_path: str) -> str:
        """Read and clean file content"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Basic cleanup
        content = content.strip()
        
        # For code files, you might want to add additional processing
        # like removing comments, extracting docstrings, etc.
        
        return content


class ComprehensiveRetrieval(RetrievalStrategy):
    """Comprehensive analysis that processes multiple files"""
    
    def __init__(self):
        pass
    
    def is_suitable_for_query(self, query: str) -> float:
        """High confidence for architectural and broad queries"""
        broad_terms = [
            'architecture', 'overview', 'system', 'design', 'structure',
            'how does', 'explain the', 'complete', 'comprehensive',
            'all', 'entire', 'full'
        ]
        
        query_lower = query.lower()
        score = 0.0
        
        for term in broad_terms:
            if term in query_lower:
                score = max(score, 0.8)
        
        return score
    
    async def retrieve(self, query: str, repo_path: str, top_k: int = 5) -> List[RetrievalResult]:
        """Comprehensive retrieval analyzing multiple aspects"""
        results = []
        
        # Get high-level overview files first
        overview_files = self._find_overview_files(repo_path)
        
        for file_path in overview_files[:top_k]:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                result = RetrievalResult(
                    content=content[:2000],  # Limit content size
                    source=file_path,
                    score=0.8,
                    strategy_used=StrategyType.COMPREHENSIVE
                )
                results.append(result)
                
            except Exception as e:
                print(f"Error reading {file_path}: {e}")
        
        return results
    
    def _find_overview_files(self, repo_path: str) -> List[str]:
        """Find files that likely contain architectural information"""
        overview_files = []
        important_files = [
            'README.md', 'readme.md', 'README.txt',
            'ARCHITECTURE.md', 'architecture.md',
            'DESIGN.md', 'design.md',
            'main.py', 'index.js', 'app.py', 'server.js',
            'config.py', 'settings.py', 'config.js'
        ]
        
        for root, dirs, files in os.walk(repo_path):
            # Prioritize root level files
            for file in files:
                if file in important_files:
                    overview_files.append(os.path.join(root, file))
        
        return overview_files


class StrategySelector:
    """Automatically selects the best retrieval strategy for a given query"""
    
    def __init__(self, cache_dir: str = ".cache"):
        self.strategies = {
            StrategyType.GRAPH_BASED: GraphBasedRetrieval(cache_dir),
            StrategyType.VECTOR_SEARCH: VectorSearchRetrieval(cache_dir),
            StrategyType.COMPREHENSIVE: ComprehensiveRetrieval()
        }
    
    def select_strategy(self, query: str) -> StrategyType:
        """Select the best strategy for the given query"""
        scores = {}
        
        for strategy_type, strategy in self.strategies.items():
            scores[strategy_type] = strategy.is_suitable_for_query(query)
        
        # Return strategy with highest confidence score
        best_strategy = max(scores, key=scores.get)
        
        # Fallback to vector search if all scores are low
        if scores[best_strategy] < 0.3:
            return StrategyType.VECTOR_SEARCH
        
        return best_strategy
    
    async def retrieve(self, query: str, repo_path: str, 
                      strategy_type: Optional[StrategyType] = None,
                      top_k: int = 5) -> List[RetrievalResult]:
        """Retrieve using selected or auto-selected strategy"""
        if strategy_type is None:
            strategy_type = self.select_strategy(query)
        
        strategy = self.strategies[strategy_type]
        return await strategy.retrieve(query, repo_path, top_k)
    
    def get_strategy_explanation(self, query: str) -> str:
        """Get explanation of why a strategy was selected"""
        selected = self.select_strategy(query)
        
        explanations = {
            StrategyType.GRAPH_BASED: "Selected graph-based retrieval for specific code entity query",
            StrategyType.VECTOR_SEARCH: "Selected vector search for general code analysis", 
            StrategyType.COMPREHENSIVE: "Selected comprehensive analysis for architectural overview"
        }
        
        return explanations.get(selected, "Using vector search as fallback strategy")