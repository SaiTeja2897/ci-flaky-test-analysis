"""
Base Parser Interface for CI Log and Data Parsers.
Defines contract for parsing raw logs or structured records into normalized dictionaries.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseCIParser(ABC):
    """Abstract base parser for CI/CD log and artifact ingestion."""

    @abstractmethod
    def can_parse(self, filename: str, content: str) -> bool:
        """Determines if this parser is suitable for the given content or filename."""
        pass

    @abstractmethod
    def parse(self, content: str, default_repo: str = "Unknown/Repository") -> List[Dict[str, Any]]:
        """Parses content into a standardized list of test execution records."""
        pass
