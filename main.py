#!/usr/bin/env python3
"""
Simplified RAG Code Agent - Main CLI Entry Point
A streamlined, intelligent code analysis agent with reflection loops
"""

import asyncio
import click
import json
import sys
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn

from core_agent import SimplifiedRAGAgent, StrategyType
from documentation import DocumentationOrchestrator, DocumentationType, DocumentationWorkflow


console = Console()


class InteractiveMode:
    """Interactive mode for continuous queries"""
    
    def __init__(self, agent: SimplifiedRAGAgent, repo_path: str):
        self.agent = agent
        self.repo_path = repo_path
        self.history = []
    
    async def run(self):
        """Run interactive mode"""
        console.print(Panel.fit(
            "[bold green]Simplified RAG Code Agent[/bold green]\n"
            f"Analyzing repository: [cyan]{self.repo_path}[/cyan]\n"
            "Type 'help' for commands, 'exit' to quit",
            title="Interactive Mode"
        ))
        
        # Show agent status
        status = self.agent.get_status()
        console.print(f"Model: [yellow]{status['model']}[/yellow] | "
                     f"Provider: [yellow]{status['provider']}[/yellow] | "
                     f"Reflection: [yellow]{'Enabled' if status['reflection_enabled'] else 'Disabled'}[/yellow]")
        
        while True:
            try:
                query = console.input("\n[bold cyan]❯[/bold cyan] ")
                
                if query.lower() in ['exit', 'quit', 'q']:
                    console.print("[green]Goodbye![/green]")
                    break
                elif query.lower() == 'help':
                    self._show_help()
                elif query.lower() == 'status':
                    self._show_status()
                elif query.lower() == 'history':
                    self._show_history()
                elif query.lower().startswith('strategy '):
                    self._handle_strategy_command(query)
                elif query.strip():
                    await self._process_query(query)
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Use 'exit' to quit[/yellow]")
            except EOFError:
                break
    
    async def _process_query(self, query: str):
        """Process a user query"""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            task = progress.add_task("Analyzing...", total=None)
            
            try:
                result = await self.agent.analyze_query(query, self.repo_path)
                
                # Add to history
                self.history.append({
                    'query': query,
                    'result': result,
                    'timestamp': result['timestamp']
                })
                
                # Display result
                self._display_result(result)
                
            except Exception as e:
                console.print(f"[red]Error: {str(e)}[/red]")
    
    def _display_result(self, result: dict):
        """Display analysis result"""
        # Main answer
        console.print(Panel(
            Markdown(result['answer']),
            title=f"Answer ({result['strategy_used']})",
            border_style="green"
        ))
        
        # Metadata table
        table = Table(show_header=False, box=None)
        table.add_column("Field", style="cyan")
        table.add_column("Value")
        
        table.add_row("Strategy", result['strategy_explanation'])
        table.add_row("Execution Time", f"{result['execution_time']:.2f}s")
        table.add_row("Success", "✅" if result['success'] else "❌")
        
        if result.get('steps_taken'):
            table.add_row("Steps Taken", str(len(result['steps_taken'])))
        
        if result.get('sources'):
            sources_text = "\n".join(result['sources'][:3])
            if len(result['sources']) > 3:
                sources_text += f"\n... and {len(result['sources']) - 3} more"
            table.add_row("Sources", sources_text)
        
        console.print(table)
    
    def _show_help(self):
        """Show help information"""
        help_text = """
        **Available Commands:**
        
        • `help` - Show this help
        • `status` - Show agent status
        • `history` - Show query history
        • `strategy <name>` - Force specific strategy for next queries
        • `exit/quit/q` - Exit interactive mode
        
        **Strategies:**
        • `graph_based` - For specific classes, functions
        • `vector_search` - General purpose retrieval
        • `comprehensive` - For architecture overviews
        • `auto` - Automatic selection (default)
        
        **Example Queries:**
        • "How does authentication work in this codebase?"
        • "Explain the UserController class"
        • "What is the overall system architecture?"
        • "Show me the main entry points"
        """
        
        console.print(Panel(Markdown(help_text), title="Help"))
    
    def _show_status(self):
        """Show agent status"""
        status = self.agent.get_status()
        
        table = Table(title="Agent Status")
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="yellow")
        
        for key, value in status.items():
            if isinstance(value, list):
                value = ", ".join(value)
            table.add_row(key.replace('_', ' ').title(), str(value))
        
        console.print(table)
    
    def _show_history(self):
        """Show query history"""
        if not self.history:
            console.print("[yellow]No queries in history[/yellow]")
            return
        
        table = Table(title="Query History")
        table.add_column("#", style="cyan")
        table.add_column("Query", style="white")
        table.add_column("Strategy", style="green")
        table.add_column("Success", style="yellow")
        
        for i, entry in enumerate(self.history[-10:], 1):  # Show last 10
            result = entry['result']
            table.add_row(
                str(i),
                entry['query'][:50] + "..." if len(entry['query']) > 50 else entry['query'],
                result['strategy_used'],
                "✅" if result['success'] else "❌"
            )
        
        console.print(table)
    
    def _handle_strategy_command(self, command: str):
        """Handle strategy selection command"""
        parts = command.split()
        if len(parts) != 2:
            console.print("[red]Usage: strategy <name>[/red]")
            return
        
        strategy_name = parts[1].lower()
        
        if strategy_name == 'auto':
            console.print("[green]Strategy set to automatic selection[/green]")
        elif strategy_name in [s.value for s in StrategyType]:
            console.print(f"[green]Strategy set to {strategy_name}[/green]")
        else:
            available = [s.value for s in StrategyType] + ['auto']
            console.print(f"[red]Unknown strategy. Available: {', '.join(available)}[/red]")


@click.group()
def main():
    """Simplified RAG Code Agent - Intelligent code analysis with reflection loops"""
    pass


@main.command()
@click.argument('query', required=False)
@click.option('--repo', '-r', default='.', help='Repository path to analyze')
@click.option('--strategy', '-s', type=click.Choice(['auto'] + [s.value for s in StrategyType]), 
              default='auto', help='Retrieval strategy to use')
@click.option('--config', '-c', default='config.yaml', help='Configuration file path')
@click.option('--interactive', '-i', is_flag=True, help='Start interactive mode')
@click.option('--no-reflection', is_flag=True, help='Disable reflection loop')
@click.option('--output', '-o', type=click.Choice(['text', 'json']), default='text', 
              help='Output format')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def analyze(query: Optional[str], repo: str, strategy: str, config: str, 
           interactive: bool, no_reflection: bool, output: str, verbose: bool):
    """
    Simplified RAG Code Agent - Intelligent code analysis with reflection loops
    
    QUERY: Natural language question about the code (optional if using --interactive)
    """
    
    async def run_async():
        try:
            # Initialize agent
            if verbose:
                console.print(f"[dim]Loading configuration from {config}...[/dim]")
            
            agent = SimplifiedRAGAgent(config_path=config)
            
            if verbose:
                status = agent.get_status()
                console.print(f"[dim]Using model: {status['model']} ({status['provider']})[/dim]")
            
            # Validate repository path
            repo_path = Path(repo).resolve()
            if not repo_path.exists():
                console.print(f"[red]Error: Repository path '{repo}' does not exist[/red]")
                sys.exit(1)
            
            if interactive:
                # Interactive mode
                interactive_session = InteractiveMode(agent, str(repo_path))
                await interactive_session.run()
            
            elif query:
                # Single query mode
                strategy_type = None if strategy == 'auto' else StrategyType(strategy)
                enable_reflection = not no_reflection
                
                if verbose:
                    console.print(f"[dim]Analyzing query with {strategy} strategy...[/dim]")
                
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=console,
                    transient=True
                ) as progress:
                    task = progress.add_task("Processing query...", total=None)
                    
                    result = await agent.analyze_query(
                        query, 
                        str(repo_path), 
                        strategy_override=strategy_type,
                        enable_reflection=enable_reflection
                    )
                
                # Output result
                if output == 'json':
                    console.print(json.dumps(result, indent=2))
                else:
                    console.print(Panel(
                        Markdown(result['answer']),
                        title=f"Answer ({result['strategy_used']})",
                        border_style="green"
                    ))
                    
                    if verbose:
                        console.print(f"\n[dim]Strategy: {result['strategy_explanation']}[/dim]")
                        console.print(f"[dim]Execution time: {result['execution_time']:.2f}s[/dim]")
                        console.print(f"[dim]Steps taken: {len(result.get('steps_taken', []))}[/dim]")
                        if result.get('sources'):
                            console.print(f"[dim]Sources: {len(result['sources'])}[/dim]")
            
            else:
                # No query provided and not interactive
                console.print("[yellow]No query provided. Use --interactive for interactive mode or provide a query.[/yellow]")
                console.print("Example: python main.py \"How does authentication work?\" --repo /path/to/repo")
                sys.exit(1)
        
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted by user[/yellow]")
        except Exception as e:
            if verbose:
                import traceback
                console.print(f"[red]Error: {traceback.format_exc()}[/red]")
            else:
                console.print(f"[red]Error: {str(e)}[/red]")
            sys.exit(1)
    
    # Run the async function
    asyncio.run(run_async())


@main.command()
@click.option('--repo', '-r', default='.', help='Repository path to document')
@click.option('--config', '-c', default='config.yaml', help='Configuration file path')
@click.option('--output-dir', '-o', default='docs', help='Output directory for documentation')
@click.option('--types', '-t', multiple=True, 
              type=click.Choice([dt.value for dt in DocumentationType]),
              help='Documentation types to generate (can specify multiple)')
@click.option('--workflow', '-w', 
              type=click.Choice(['standard', 'open-source', 'library', 'enterprise']),
              help='Predefined documentation workflow')
@click.option('--quality-threshold', '-q', default=0.7, type=float,
              help='Minimum quality score (0.0-1.0)')
@click.option('--instructions', '-i', help='Custom instructions for documentation generation')
@click.option('--format', '-f', type=click.Choice(['markdown', 'html', 'both']), 
              default='markdown', help='Output format')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def generate_docs(repo: str, config: str, output_dir: str, types: tuple, 
                 workflow: Optional[str], quality_threshold: float,
                 instructions: Optional[str], format: str, verbose: bool):
    """
    Generate comprehensive documentation for a repository
    
    Examples:
    # Generate standard documentation
    python main.py generate-docs --repo /path/to/repo
    
    # Generate specific types
    python main.py generate-docs --types readme --types api_docs --repo /path/to/repo
    
    # Use predefined workflow
    python main.py generate-docs --workflow open-source --repo /path/to/repo
    """
    
    async def run_doc_generation():
        try:
            # Initialize agents
            if verbose:
                console.print(f"[dim]Loading configuration from {config}...[/dim]")
            
            rag_agent = SimplifiedRAGAgent(config_path=config)
            doc_orchestrator = DocumentationOrchestrator(rag_agent, output_dir)
            
            # Validate repository path
            repo_path = Path(repo).resolve()
            if not repo_path.exists():
                console.print(f"[red]Error: Repository path '{repo}' does not exist[/red]")
                sys.exit(1)
            
            # Determine documentation types to generate
            if workflow:
                doc_types = getattr(DocumentationWorkflow, f'get_{workflow.replace("-", "_")}_workflow')()
                if verbose:
                    console.print(f"[dim]Using {workflow} workflow: {[dt.value for dt in doc_types]}[/dim]")
            elif types:
                doc_types = [DocumentationType(t) for t in types]
            else:
                doc_types = DocumentationWorkflow.get_standard_workflow()
                if verbose:
                    console.print("[dim]Using standard workflow (README, API docs, Architecture)[/dim]")
            
            # Generate documentation
            console.print(Panel.fit(
                f"[bold green]Generating Documentation[/bold green]\n"
                f"Repository: [cyan]{repo_path}[/cyan]\n"
                f"Types: [yellow]{', '.join(dt.value for dt in doc_types)}[/yellow]\n"
                f"Output: [cyan]{output_dir}[/cyan]",
                title="Documentation Generation"
            ))
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=False
            ) as progress:
                task = progress.add_task("Generating documentation...", total=None)
                
                results = await doc_orchestrator.generate_documentation(
                    str(repo_path),
                    doc_types,
                    custom_instructions=instructions,
                    quality_threshold=quality_threshold
                )
            
            # Display results
            table = Table(title="Documentation Generation Results")
            table.add_column("Type", style="cyan")
            table.add_column("Status", style="green")
            table.add_column("Quality", style="yellow")
            table.add_column("Suggestions", style="dim")
            
            success_count = 0
            for doc_type, result in results.items():
                status = "✅ Success" if result.success else "❌ Failed"
                quality = f"{result.quality_score:.2f}" if result.quality_score else "N/A"
                suggestions = f"{len(result.suggestions)} suggestions" if result.suggestions else "None"
                
                table.add_row(doc_type.value, status, quality, suggestions)
                
                if result.success:
                    success_count += 1
                
                # Show suggestions if verbose
                if verbose and result.suggestions:
                    console.print(f"\n[yellow]Suggestions for {doc_type.value}:[/yellow]")
                    for suggestion in result.suggestions:
                        console.print(f"  • {suggestion}")
            
            console.print(table)
            
            # Generate report
            report = await doc_orchestrator.generate_documentation_report(results)
            report_path = Path(output_dir) / "generation_report.md"
            with open(report_path, 'w') as f:
                f.write(report)
            
            console.print(f"\n[green]Documentation generated successfully![/green]")
            console.print(f"[dim]Generated {success_count}/{len(results)} documentation types[/dim]")
            console.print(f"[dim]Output directory: {output_dir}[/dim]")
            console.print(f"[dim]Report saved to: {report_path}[/dim]")
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Documentation generation interrupted[/yellow]")
        except Exception as e:
            if verbose:
                import traceback
                console.print(f"[red]Error: {traceback.format_exc()}[/red]")
            else:
                console.print(f"[red]Error generating documentation: {str(e)}[/red]")
            sys.exit(1)
    
    asyncio.run(run_doc_generation())


@main.command()
@click.option('--repo', '-r', default='.', help='Repository path to analyze')
@click.option('--config', '-c', default='config.yaml', help='Configuration file path')
def status(repo: str, config: str):
    """Show agent status and repository analysis"""
    
    async def show_status():
        try:
            # Initialize agent
            agent = SimplifiedRAGAgent(config_path=config)
            
            # Show agent status
            agent_status = agent.get_status()
            
            status_table = Table(title="Agent Status")
            status_table.add_column("Setting", style="cyan")
            status_table.add_column("Value", style="yellow")
            
            for key, value in agent_status.items():
                if isinstance(value, list):
                    value = ", ".join(value)
                status_table.add_row(key.replace('_', ' ').title(), str(value))
            
            console.print(status_table)
            
            # Analyze repository if provided
            if repo and repo != '.':
                repo_path = Path(repo).resolve()
                if repo_path.exists():
                    console.print(f"\n[bold]Repository Analysis: {repo_path}[/bold]")
                    
                    with Progress(
                        SpinnerColumn(),
                        TextColumn("[progress.description]{task.description}"),
                        console=console,
                        transient=True
                    ) as progress:
                        task = progress.add_task("Analyzing repository...", total=None)
                        repo_context = await agent._get_repository_context(str(repo_path))
                    
                    console.print(Panel(
                        repo_context.get('summary', 'No analysis available'),
                        title="Repository Summary",
                        border_style="blue"
                    ))
                else:
                    console.print(f"[red]Repository path does not exist: {repo}[/red]")
        
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
    
    asyncio.run(show_status())


if __name__ == '__main__':
    main()