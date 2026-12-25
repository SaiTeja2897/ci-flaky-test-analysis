"""
Parsers package for CI Flaky Test Analysis.
Provides factory dispatch for parsing diverse CI log formats and data structures.
"""
from typing import List, Dict, Any
from .base_parser import BaseCIParser
from .github_actions_parser import GitHubActionsParser
from .gitlab_ci_parser import GitLabCIParser
from .generic_parser import GenericDataParser

PARSERS: List[BaseCIParser] = [
    GenericDataParser(),
    GitHubActionsParser(),
    GitLabCIParser()
]

def parse_ci_data(filename: str, content: str, default_repo: str = "Unknown/Repository") -> List[Dict[str, Any]]:
    """
    Selects the most appropriate parser based on file extension and content heuristics.
    Falls back to GenericDataParser.
    """
    # Prefer specific parsers for .log / .txt or content matches
    for parser in [GitHubActionsParser(), GitLabCIParser(), GenericDataParser()]:
        if parser.can_parse(filename, content):
            records = parser.parse(content, default_repo)
            if records:
                return records

    # Fallback to Generic
    generic = GenericDataParser()
    return generic.parse(content, default_repo)
