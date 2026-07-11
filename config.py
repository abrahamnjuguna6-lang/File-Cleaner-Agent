import dataclasses
import json
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CleanerConfig:
    # Scanning
    max_scan_depth: Optional[int] = None       # None = unlimited depth
    hash_size_limit_mb: int = 500              # skip hashing files larger than this
    extra_ignore_dirs: list = field(default_factory=list)
    extra_ignore_files: list = field(default_factory=list)

    # Analysis thresholds
    large_file_threshold_mb: int = 100         # flag files larger than this
    stale_file_days: int = 365                 # flag files not modified in this many days

    # LLM behaviour
    max_plan_items_per_section: int = 5        # items sent to LLM per category
    llm_model: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
    llm_max_tokens: int = 16384

    # Execution
    default_dry_run: bool = True

    @classmethod
    def from_file(cls, path: str = "cleaner.json") -> "CleanerConfig":
        """Load from a JSON config file if present, otherwise use defaults."""
        if not os.path.exists(path):
            return cls()
        with open(path) as f:
            data = json.load(f)
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    def save(self, path: str = "cleaner.json") -> None:
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
