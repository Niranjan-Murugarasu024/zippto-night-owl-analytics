"""
Source discovery and SHA-256 checksum computation for Stage 1 Bronze ingestion.

Discovers expected source datasets in `data/raw/` (if present) or the project
root without duplicating or modifying raw source files.
"""

from dataclasses import dataclass, asdict
import hashlib
from pathlib import Path
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ExpectedSource:
    """Definition of an expected Zippto Night Owl source dataset."""

    name: str
    filename: str
    category: str
    source_system_hint: str
    critical_columns: tuple[str, ...]
    business_key_candidates: tuple[str, ...]
    timestamp_columns: tuple[str, ...]
    missing_impact: str


EXPECTED_SOURCES: List[ExpectedSource] = [
    ExpectedSource(
        name="orders",
        filename="orders.csv",
        category="Transactional Dataset",
        source_system_hint="app / legacy_pos (mixed in source_system column)",
        critical_columns=("order_id", "customer_id", "store_id", "created_at", "status", "gmv"),
        business_key_candidates=("order_id",),
        timestamp_columns=("created_at",),
        missing_impact="Critical: Blocks all order-level, unit economics, SLA, and refund analyses.",
    ),
    ExpectedSource(
        name="customers",
        filename="customers.csv",
        category="Master Dataset",
        source_system_hint="customer_master",
        critical_columns=("customer_id", "city", "signup_date"),
        business_key_candidates=("customer_id",),
        timestamp_columns=("signup_date",),
        missing_impact="High: Blocks customer-level cohorts, repeat rates, and city mapping.",
    ),
    ExpectedSource(
        name="stores",
        filename="stores.csv",
        category="Master Dataset",
        source_system_hint="store_master",
        critical_columns=("store_id", "city", "night_enabled"),
        business_key_candidates=("store_id",),
        timestamp_columns=(),
        missing_impact="High: Blocks store-night fixed cost allocation and store-level analysis.",
    ),
    ExpectedSource(
        name="riders",
        filename="riders.csv",
        category="Master Dataset",
        source_system_hint="rider_master",
        critical_columns=("rider_id", "city"),
        business_key_candidates=("rider_id",),
        timestamp_columns=(),
        missing_impact="Medium: Blocks rider-level delivery capacity and home-city checks.",
    ),
    ExpectedSource(
        name="experiment_assignment",
        filename="experiment_assignment.csv",
        category="Reference / Experiment Dataset",
        source_system_hint="experiment_platform",
        critical_columns=("customer_id", "experiment_group", "assigned_at"),
        business_key_candidates=("customer_id",),
        timestamp_columns=("assigned_at",),
        missing_impact="Critical: Blocks A/B experiment lift and incremental demand evaluation.",
    ),
    ExpectedSource(
        name="cost_rider_by_hour",
        filename="cost_rider_by_hour.csv",
        category="Cost Sheet",
        source_system_hint="finance_cost_model",
        critical_columns=("hour", "rider_cost_per_order"),
        business_key_candidates=("hour",),
        timestamp_columns=(),
        missing_impact="Critical: Blocks hourly variable rider cost calculation.",
    ),
    ExpectedSource(
        name="cost_sheet",
        filename="cost_sheet.json",
        category="Cost Sheet",
        source_system_hint="finance_cost_model",
        critical_columns=(
            "gross_margin_on_goods",
            "packaging_cost_per_order",
            "night_store_cost_per_store_per_night_inr",
        ),
        business_key_candidates=(),
        timestamp_columns=(),
        missing_impact="Critical: Blocks gross margin, packaging, and night store fixed cost calculations.",
    ),
]


@dataclass
class DiscoveredSource:
    """Metadata for a discovered (or missing) source file."""

    name: str
    filename: str
    category: str
    source_system_hint: str
    relative_path: Optional[str]
    absolute_path: Optional[str]
    file_format: str
    exists: bool
    readable: bool
    file_size_bytes: Optional[int]
    sha256: Optional[str]
    status: str
    impact: Optional[str]
    critical_columns: List[str]
    business_key_candidates: List[str]
    timestamp_columns: List[str]

    def to_dict(self) -> Dict:
        return asdict(self)


def compute_sha256(file_path: Path, chunk_size: int = 65536) -> str:
    """Compute deterministic SHA-256 hex digest of a file in streaming chunks."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def _resolve_source_path(project_root: Path, filename: str) -> Optional[Path]:
    """Locate a source file in source_data/, data/raw/, or project_root."""
    candidates = [
        project_root / "source_data" / filename,
        project_root / "data" / "raw" / filename,
        project_root / filename,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def discover_sources(
    project_root: Path,
    expected_sources: Optional[List[ExpectedSource]] = None,
) -> List[DiscoveredSource]:
    """Discover all expected sources, validate readability, and compute SHA-256."""
    sources = expected_sources if expected_sources is not None else EXPECTED_SOURCES
    discovered: List[DiscoveredSource] = []

    for spec in sources:
        found_path = _resolve_source_path(project_root, spec.filename)
        file_format = Path(spec.filename).suffix.lstrip(".").lower()

        if found_path is None:
            discovered.append(
                DiscoveredSource(
                    name=spec.name,
                    filename=spec.filename,
                    category=spec.category,
                    source_system_hint=spec.source_system_hint,
                    relative_path=None,
                    absolute_path=None,
                    file_format=file_format,
                    exists=False,
                    readable=False,
                    file_size_bytes=None,
                    sha256=None,
                    status="MISSING",
                    impact=spec.missing_impact,
                    critical_columns=list(spec.critical_columns),
                    business_key_candidates=list(spec.business_key_candidates),
                    timestamp_columns=list(spec.timestamp_columns),
                )
            )
            continue

        try:
            rel_path = found_path.relative_to(project_root).as_posix()
        except ValueError:
            rel_path = str(found_path)

        try:
            size_bytes = found_path.stat().st_size
            checksum = compute_sha256(found_path)
            readable = True
            status = "DISCOVERED"
            impact = None
        except OSError as exc:
            size_bytes = None
            checksum = None
            readable = False
            status = "UNREADABLE"
            impact = f"File exists but could not be read: {exc}"

        discovered.append(
            DiscoveredSource(
                name=spec.name,
                filename=spec.filename,
                category=spec.category,
                source_system_hint=spec.source_system_hint,
                relative_path=rel_path,
                absolute_path=str(found_path),
                file_format=file_format,
                exists=True,
                readable=readable,
                file_size_bytes=size_bytes,
                sha256=checksum,
                status=status,
                impact=impact,
                critical_columns=list(spec.critical_columns),
                business_key_candidates=list(spec.business_key_candidates),
                timestamp_columns=list(spec.timestamp_columns),
            )
        )

    return discovered
