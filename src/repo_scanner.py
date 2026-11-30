import shutil
import subprocess
import tempfile
from pathlib import Path
from src.graph_engine import DependencyGraph
from src.parsers import ParserFactory

IGNORE_DIRS = {
    "venv", ".venv", "__pycache__", ".git", "node_modules",
    ".idea", ".vscode", "dist", "build", ".next", "coverage"
}


def _clone_github_repo(repo_url: str) -> Path:
    """Clone a public GitHub repository into a temporary directory."""
    temp_dir = Path(tempfile.mkdtemp(prefix="auditor_repo_"))
    clean_url = repo_url.strip().rstrip("/")
    if not clean_url.endswith(".git"):
        clean_url += ".git"

    result = subprocess.run(
        ["git", "clone", "--depth", "1", clean_url, str(temp_dir)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise RuntimeError(f"GitHub clone failed: {result.stderr.strip()}")

    return temp_dir


def build_project_graph(repo_input: str) -> DependencyGraph:
    """
    Scan a local repository path OR a public GitHub repository URL,
    parse supported files via Factory, and construct DependencyGraph.
    """
    temp_dir = None
    try:
        if repo_input.strip().startswith(("http://", "https://")):
            temp_dir = _clone_github_repo(repo_input)
            root = temp_dir
        else:
            root = Path(repo_input).resolve()
            if not root.exists() or not root.is_dir():
                raise ValueError(f"Invalid repository directory: {repo_input}")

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
    finally:
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
