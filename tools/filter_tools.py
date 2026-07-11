import fnmatch
import os

# Directories to skip entirely — os.walk will not recurse into these
DEFAULT_IGNORE_DIRS: set = {
    # Version control
    ".git", ".svn", ".hg",
    # Python
    "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox",
    "venv", ".venv", "env", "site-packages",
    # Node.js / JS
    "node_modules", ".npm", ".yarn", ".pnpm", "bower_components",
    # Build outputs
    "build", "dist", ".next", ".nuxt", "out", "target", ".output",
    ".gradle", ".mvn",
    # IDE / tooling
    ".idea", ".vscode", ".vs",
    # Caches
    ".cache", ".sass-cache", ".parcel-cache", ".turbo",
    # Containers / cloud
    ".terraform",
}

# File name patterns to exclude from the inventory (fnmatch syntax)
DEFAULT_IGNORE_FILES: list = [
    ".env", ".env.*",            # Secret environment files
    "*.pyc", "*.pyo", "*.pyd",   # Python bytecode
    "*.class",                    # Java bytecode
    "*.o", "*.a", "*.so",        # C/C++ compiled objects
    "*.log",                      # Log files
    "*.tmp", "*.temp", "*.swp",  # Temporary files
    ".DS_Store", "Thumbs.db",    # OS metadata
    "*.lock",                     # Lockfiles
]


class FileFilter:
    """Controls which directories and files are visited during os.walk traversal.

    Usage in a scanner:
        ffilter = FileFilter(...)
        for dirpath, dirnames, filenames in os.walk(root):
            depth = ...
            ffilter.prune_dirnames(dirnames, depth)  # mutates in-place — stops recursion
            for fname in filenames:
                if ffilter.should_skip_file(fname):
                    continue
    """

    def __init__(
        self,
        extra_ignore_dirs: set | None = None,
        extra_ignore_files: list | None = None,
        max_depth: int | None = None,
    ):
        self.ignore_dirs  = DEFAULT_IGNORE_DIRS | (extra_ignore_dirs or set())
        self.ignore_files = DEFAULT_IGNORE_FILES + (extra_ignore_files or [])
        self.max_depth    = max_depth

    def should_skip_dir(self, dirname: str, depth: int) -> bool:
        if dirname in self.ignore_dirs:
            return True
        # Skip hidden directories (start with '.') except the root itself
        if dirname.startswith("."):
            return True
        if self.max_depth is not None and depth >= self.max_depth:
            return True
        return False

    def should_skip_file(self, filename: str) -> bool:
        for pattern in self.ignore_files:
            if fnmatch.fnmatch(filename, pattern):
                return True
        return False

    def prune_dirnames(self, dirnames: list, current_depth: int) -> int:
        """Mutate dirnames in-place so os.walk skips ignored subdirectories.

        Returns the number of directories pruned.
        Modifying dirnames[:] tells os.walk not to descend into removed entries.
        """
        before = len(dirnames)
        dirnames[:] = [d for d in dirnames if not self.should_skip_dir(d, current_depth)]
        return before - len(dirnames)

    @classmethod
    def from_config(cls, cfg: dict) -> "FileFilter":
        """Build a FileFilter from a CleanerConfig dict (as stored in state)."""
        return cls(
            extra_ignore_dirs=set(cfg.get("extra_ignore_dirs", [])),
            extra_ignore_files=cfg.get("extra_ignore_files", []),
            max_depth=cfg.get("max_scan_depth"),
        )
