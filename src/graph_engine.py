from collections import deque, defaultdict
from typing import Dict, List, Set
from src.models import CodeNode


class DependencyGraph:
    """
    DSA Core Engine:
    Directed Edge (A -> B) means 'B depends on A' (if A changes, B is impacted).
    """

    def __init__(self):
        self.nodes: Dict[str, CodeNode] = {}
        self.adj: Dict[str, List[str]] = defaultdict(list)       # A -> [files importing A]
        self.in_degree: Dict[str, int] = defaultdict(int)

    def add_node(self, node: CodeNode):
        self.nodes[node.file_path] = node
        self.in_degree.setdefault(node.file_path, 0)

    def build_edges(self):
        """Resolve imports across Python, C++, and JS/TS files to build directed edges."""
        module_to_file = {n.module_name: n.file_path for n in self.nodes.values()}
        filename_to_file = {n.file_path.split("/")[-1]: n.file_path for n in self.nodes.values()}

        for consumer_path, node in self.nodes.items():
            for imp in node.imports:
                clean_imp = (
                    imp.rsplit(".", 1)
                    if imp.endswith((".js", ".jsx", ".ts", ".tsx"))
                    else imp
                )
                provider_path = (
                    module_to_file.get(imp)
                    or module_to_file.get(clean_imp)
                    or module_to_file.get(f"{clean_imp}/index")
                    or filename_to_file.get(imp)
                )

                if provider_path and provider_path != consumer_path:
                    if consumer_path not in self.adj[provider_path]:
                        self.adj[provider_path].append(consumer_path)
                        self.in_degree[consumer_path] += 1

    def get_blast_radius_bfs(self, changed_file: str) -> List[str]:
        """
        BFS Traversal: Find all direct & transitive dependent files impacted
        when `changed_file` is modified.
        """
        if changed_file not in self.nodes:
            return []

        visited: Set[str] = {changed_file}
        queue = deque([changed_file])
        impacted: List[str] = []

        while queue:
            curr = queue.popleft()
            for neighbor in self.adj.get(curr, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    impacted.append(neighbor)
                    queue.append(neighbor)

        return impacted

    def detect_cycles_dfs(self) -> List[List[str]]:
        """
        DFS + Recursion Stack (3-Color Marking):
        Detects circular dependencies in the codebase.
        """
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {f: WHITE for f in self.nodes}
        cycles: List[List[str]] = []

        def dfs(u: str, path: List[str]):
            color[u] = GRAY
            for v in self.adj.get(u, []):
                if color[v] == GRAY:
                    idx = path.index(v)
                    cycles.append(path[idx:] + [v])
                elif color[v] == WHITE:
                    dfs(v, path + [v])
            color[u] = BLACK

        for file_path in self.nodes:
            if color[file_path] == WHITE:
                dfs(file_path, [file_path])

        return cycles

    def topological_order(self, subset_files: List[str]) -> List[str]:
        """
        Kahn's Algorithm (Topological Sort):
        Orders impacted files from base dependencies to top consumers
        so LLM reads context in logical execution order.
        """
        subset = set(subset_files)
        local_in_deg = {f: 0 for f in subset}

        for u in subset:
            for v in self.adj.get(u, []):
                if v in subset:
                    local_in_deg[v] += 1

        q = deque([f for f, deg in local_in_deg.items() if deg == 0])
        ordered = []

        while q:
            curr = q.popleft()
            ordered.append(curr)
            for nxt in self.adj.get(curr, []):
                if nxt in subset:
                    local_in_deg[nxt] -= 1
                    if local_in_deg[nxt] == 0:
                        q.append(nxt)

        # Fallback if a cycle prevented full topological ordering
        for f in subset_files:
            if f not in ordered:
                ordered.append(f)

        return ordered
