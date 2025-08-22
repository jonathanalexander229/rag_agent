# Simplified RAG Code Agent

A streamlined, intelligent code analysis agent that uses critique-reflection loops for self-improving responses. Inspired by IBM Granite's approach, this agent automatically selects the best retrieval strategy and iteratively improves its analysis through reflection.

## Key Features

- **Single Adaptive Agent** - Automatically selects the best strategy (graph, vector, or comprehensive)
- **Self-Improving** - Uses critique-reflection loops to catch and fix mistakes
- **Documentation Generation** - AI-powered documentation creation with quality assessment
- **Simple Configuration** - Minimal setup required
- **Fast & Accurate** - Combines speed of targeted retrieval with thoroughness of reflection

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Pull local model
ollama pull granite3.2:8b

# Analyze a repository
python main.py analyze "How does authentication work?" --repo /path/to/repo

# Interactive mode
python main.py analyze --interactive --repo /path/to/repo

# Generate documentation
python main.py generate-docs --repo /path/to/repo

# Check agent status
python main.py status --repo /path/to/repo
```

## How It Works

1. **Auto-Strategy Selection** - Analyzes your question to pick the best approach
2. **Execute** - Performs retrieval and initial analysis
3. **Critique** - Evaluates if the step succeeded
4. **Reflect** - Plans next step based on results and failures
5. **Repeat** - Continues until goal is achieved or max iterations reached

## Architecture

```
simplified_rag_agent/
├── core_agent.py           # Main adaptive agent
├── reflection_loop.py      # Critique-reflect mechanism  
├── retrieval_strategies.py # Auto-selected strategies
├── tools.py               # Code analysis utilities
├── config.yaml            # Simple configuration
└── main.py                # CLI entry point
```

## Strategy Auto-Selection

- **Graph-based**: For specific classes, functions, methods
- **Vector search**: For general questions and quick analysis  
- **Comprehensive**: For architecture overviews and complex analysis

The agent automatically detects which approach works best for your question.

## Documentation Generation

The system includes a powerful documentation orchestration engine that can automatically generate comprehensive documentation:

### Documentation Types

- **README** - Project overview, installation, and usage
- **API Documentation** - Comprehensive API reference with examples
- **Architecture** - System design and component relationships  
- **Tutorial** - Step-by-step guides and best practices

### Workflows

- **Standard** - README + API docs + Architecture (default)
- **Open Source** - README + Tutorial + API docs + Architecture  
- **Library** - README + API docs + Tutorial
- **Enterprise** - Architecture + API docs + README

### Usage Examples

```bash
# Generate standard documentation
python main.py generate-docs --repo /path/to/repo

# Generate specific types
python main.py generate-docs --types readme --types api_docs --repo /path/to/repo

# Use predefined workflow
python main.py generate-docs --workflow open-source --repo /path/to/repo

# Custom output directory and quality threshold
python main.py generate-docs --repo /path/to/repo --output-dir my-docs --quality-threshold 0.8

# Add custom instructions
python main.py generate-docs --repo /path/to/repo --instructions "Focus on microservices architecture"
```

### Quality Assurance

The documentation system includes:
- **Quality Assessment** - Automated scoring and improvement suggestions
- **Reflection Loops** - Self-improving documentation generation
- **Template System** - Consistent formatting and structure
- **Multi-format Output** - Markdown and HTML support