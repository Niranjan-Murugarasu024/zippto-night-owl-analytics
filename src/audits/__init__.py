"""
Zippto Night Owl — Independent Silver Forensic Data Audit Package.
"""

from dataclasses import dataclass, asdict
from typing import Any, Dict


@dataclass
class AuditCheck:
    """Structured audit check record for the independent scorecard."""

    check_id: str
    category: str
    description: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    status: str    # PASS, WARNING, FAIL, NOT VERIFIED
    actual_value: Any
    expected_condition: str
    discrepancy_count: int
    evidence: str
    recommended_action: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
