import ast
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
from src.models import CodeNode


class BaseLanguageParser(ABC):
    """Abstract Strategy class for language-specific code parsers."""

    @abstractmethod
    def parse(self, file_path: Path, root_dir: Path) -> CodeNode:
        pass


class PythonASTParser(BaseLanguageParser):
    """Concrete Strategy: Parses Python files using built-in AST (0 LLM tokens)."""

    def parse(self, file_path: Path, root_dir: Path) -> CodeNode:
        rel_path = file_path.relative_to(root_dir).as_posix()
        module_name = rel_path.replace("/", ".").removesuffix(".py")
        content = file_path.read_text(encoding="utf-8", errors="ignore")

        functions, classes, imports = [], [], set()

        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module)
        except SyntaxError:
            pass

        return CodeNode(
            file_path=rel_path,
            module_name=module_name,
            functions=functions,
            classes=classes,
            imports=imports,
            content=content,
        )


class CppRegexParser(BaseLanguageParser):
    """Concrete Strategy: Parses C/C++ headers and source files."""

    def parse(self, file_path: Path, root_dir: Path) -> CodeNode:
        rel_path = file_path.relative_to(root_dir).as_posix()
        content = file_path.read_text(encoding="utf-8", errors="ignore")

        includes = set(re.findall(r'#include\s+"([^"]+)"', content))
        classes = re.findall(r'\bclass\s+(\w+)', content)
        functions = re.findall(r'\b[\w:<>\*]+\s+(\w+)\s*\([^;]*\)\s*\{', content)

        return CodeNode(
            file_path=rel_path,
            module_name=rel_path,
            functions=functions,
            classes=classes,
            imports=includes,
            content=content,
        )


class JSRegexParser(BaseLanguageParser):
    """Concrete Strategy: Parses JavaScript/TypeScript/React files."""

    def parse(self, file_path: Path, root_dir: Path) -> CodeNode:
        rel_path = file_path.relative_to(root_dir).as_posix()
        content = file_path.read_text(encoding="utf-8", errors="ignore")

        es_imports = re.findall(r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]', content)
        side_imports = re.findall(r'import\s+[\'"]([^\'"]+)[\'"]', content)
        cjs_imports = re.findall(r'require\(\s*[\'"]([^\'"]+)[\'"]\s*\)', content)

        imports = set()
        for imp in es_imports + side_imports + cjs_imports:
            if imp.startswith("."):
                resolved = (file_path.parent / imp).resolve()
                try:
                    rel_imp = resolved.relative_to(root_dir.resolve()).as_posix()
                    imports.add(rel_imp)
                except ValueError:
                    imports.add(imp.split("/")[-1])

        functions = re.findall(r'\bfunction\s+(\w+)\s*\(', content)
        arrow_funcs = re.findall(r'\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>', content)
        classes = re.findall(r'\bclass\s+(\w+)', content)

        module_no_ext = rel_path.rsplit(".", 1)[0]

        return CodeNode(
            file_path=rel_path,
            module_name=module_no_ext,
            functions=functions + arrow_funcs,
            classes=classes,
            imports=imports,
            content=content,
        )


class ParserFactory:
    """Factory Pattern: Returns appropriate parser based on file extension."""

    _parsers = {
        ".py": PythonASTParser(),
        ".cpp": CppRegexParser(),
        ".cc": CppRegexParser(),
        ".h": CppRegexParser(),
        ".js": JSRegexParser(),
        ".jsx": JSRegexParser(),
        ".ts": JSRegexParser(),
        ".tsx": JSRegexParser(),
    }

    @classmethod
    def get_parser(cls, file_path: Path) -> Optional[BaseLanguageParser]:
        return cls._parsers.get(file_path.suffix.lower())
