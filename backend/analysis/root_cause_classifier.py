"""
Rule-Based Root-Cause Classification Engine.
Analyzes test failure traces and messages against empirical heuristic patterns.
Produces probable category, confidence assessment, and matched evidence without claiming false certainty.
"""
import re
from typing import List, Dict, Tuple, Any

# Root cause taxonomy and associated regex patterns
PATTERNS = {
    "Concurrency": [
        r"\brace\b",
        r"\bparallel\b",
        r"\bconcurrent\b",
        r"\bdeadlock\b",
        r"\bthread\b",
        r"\block\b",
        r"\bmutex\b",
        r"\brwlock\b",
        r"\bcontention\b",
        r"\bsynchronization\b",
        r"\blockwaittimeout\b"
    ],
    "Network": [
        r"\bconnection\s+refused\b",
        r"\bconnection\s+reset\b",
        r"\bconnection\s+timed?\s*out\b",
        r"\bsocket\s+timeout\b",
        r"\bhttp\s+5\d{2}\b",
        r"\bgateway\s+timeout\b",
        r"\bdns\b",
        r"\bname\s+resolution\b",
        r"\behostunreach\b",
        r"\beconnrefused\b",
        r"\beconnreset\b",
        r"\bnetwork\b"
    ],
    "Timing / Async Wait": [
        r"\basync\b",
        r"\bawait\b",
        r"\bsleep\b",
        r"\bnot\s+ready\b",
        r"\beventually\b",
        r"\bwait(?:for)?\b",
        r"\bpoll(?:ing)?\b",
        r"\bcondition\s+not\s+met\b",
        r"\belement\s+not\s+visible\b",
        r"\bpromise\b"
    ],
    "Order Dependency": [
        r"\border\s+dependen\w+\b",
        r"\bstate\s*pollution\b",
        r"\bpreceding\s+test\b",
        r"\bshared\s+state\b",
        r"\bcache\s+teardown\b",
        r"\btest\s+order\b",
        r"\bdirty\s+database\b",
        r"\bunclean\s+fixture\b"
    ],
    "Environment": [
        r"\benvironment\s+variable\b",
        r"\bmissing\s+env\b",
        r"\bconfiguration\s+error\b",
        r"\bversion\s+mismatch\b",
        r"\bdependency\s+missing\b",
        r"\barchitecture\s+mismatch\b",
        r"\bci_env\b",
        r"\bos\s+platform\b"
    ],
    "Randomness": [
        r"\brandom\b",
        r"\bseed\b",
        r"\brandomized\b",
        r"\bnondeterministic\b",
        r"\bhash\s+collision\b",
        r"\bflaky\s+fuzz\b"
    ],
    "Resource / Infrastructure": [
        r"\bout\s+of\s+memory\b",
        r"\boom\b",
        r"\bdisk\s+full\b",
        r"\bquota\s+exceeded\b",
        r"\brunner\s+terminated\b",
        r"\bkilled\b",
        r"\breturn\s+code\s+137\b",
        r"\bexit\s+code\s+137\b",
        r"\bresource\s*exhausted\b"
    ]
}

def classify_error_message(error_text: str) -> Tuple[str, str, List[str]]:
    """
    Classifies a failure string into a probable root cause.
    Returns: (probable_category, confidence, matched_evidence_list)
    """
    if not error_text or str(error_text).strip() == "":
        return "Unknown", "Unknown", ["No error trace recorded in CI log"]

    text = str(error_text).lower()
    matches_by_category: Dict[str, List[str]] = {}

    for category, regex_list in PATTERNS.items():
        found_patterns = []
        for pat in regex_list:
            match = re.findall(pat, text, re.IGNORECASE)
            if match:
                found_patterns.extend(match)
        if found_patterns:
            matches_by_category[category] = list(set(found_patterns))

    if not matches_by_category:
        return "Unknown", "Low", ["No standard failure signature matched heuristics"]

    # Rank categories by number of unique pattern matches
    ranked = sorted(
        matches_by_category.items(),
        key=lambda item: len(item[1]),
        reverse=True
    )
    top_cat, top_evidence = ranked[0]
    match_count = len(top_evidence)

    # Determine confidence level
    if match_count >= 3:
        confidence = "High"
    elif match_count == 2:
        confidence = "Medium"
    else:
        confidence = "Low"

    return top_cat, confidence, top_evidence

def classify_test_root_cause(error_messages: List[str]) -> Tuple[str, str, str]:
    """
    Aggregates classification across multiple execution error traces for a test.
    Returns: (probable_category, confidence, formatted_evidence)
    """
    if not error_messages:
        return "Unknown", "Unknown", "No failure messages available"

    category_votes: Dict[str, int] = {}
    all_evidence: Dict[str, List[str]] = {}
    confidence_levels = []

    for msg in error_messages:
        cat, conf, ev = classify_error_message(msg)
        category_votes[cat] = category_votes.get(cat, 0) + 1
        if cat not in all_evidence:
            all_evidence[cat] = []
        all_evidence[cat].extend(ev)
        confidence_levels.append(conf)

    # Pick dominant category
    # If tie or only unknown, pick most frequent
    sorted_votes = sorted(category_votes.items(), key=lambda x: x[1], reverse=True)
    best_cat = sorted_votes[0][0]

    # If top vote is 'Unknown' but there is an actionable second choice, prefer the actionable category
    if best_cat == "Unknown" and len(sorted_votes) > 1 and sorted_votes[1][1] > 0:
        best_cat = sorted_votes[1][0]

    ev_list = list(set(all_evidence.get(best_cat, [])))
    evidence_str = ", ".join(ev_list[:5]) if ev_list else "Heuristic pattern match"

    if best_cat == "Unknown":
        confidence = "Unknown" if not ev_list else "Low"
    elif "High" in confidence_levels:
        confidence = "High"
    elif "Medium" in confidence_levels:
        confidence = "Medium"
    else:
        confidence = "Low"

    return best_cat, confidence, evidence_str
