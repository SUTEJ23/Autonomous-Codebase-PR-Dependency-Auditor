from pathlib import Path
from src.graph_engine import DependencyGraph
from src.parsers import ParserFactory

IGNORE_DIRS = {"venv", ".venv", "__pycache__", ".git", "node_modules", ".idea", ".vscode"}


def build_project_graph(repo_path: str) -> DependencyGraph:
    """Scan repository, parse supported files via Factory, and construct DependencyGraph."""
    root = Path(repo_path).resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Invalid repository directory: {repo_path}")

    graph = DependencyGraph()

    for path in root.rglob("*"):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.is_file():
            parser = ParserFactory.get_parser(path)
            if parser:
                node = parser.parse(path, root)
                graph.add_node(node)

    graph.build_edges()
    return graph
