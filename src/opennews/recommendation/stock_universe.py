from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from opennews.recommendation.models import StockEntityMatch

if TYPE_CHECKING:
    from opennews.nlp.entity_extractor import EntityMention


DEFAULT_UNIVERSE_SEED_PATH = Path("seeds/stock_universe_seed.json")
LEGAL_SUFFIXES = (
    "holdings",
    "holding",
    "group",
    "corporation",
    "corp",
    "company",
    "co",
    "incorporated",
    "inc",
    "limited",
    "ltd",
    "plc",
    "股份有限公司",
    "股份",
    "集团",
    "控股",
    "有限公司",
    "有限",
    "公司",
)


def default_alias_normalizer(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value or "").strip().lower()
    normalized = re.sub(r"[()（）,.;:'\"`’‘“”·\-_/&]+", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    changed = True
    while normalized and changed:
        changed = False
        for suffix in LEGAL_SUFFIXES:
            if normalized.endswith(suffix):
                normalized = normalized[: -len(suffix)].strip()
                changed = True
                break
    return normalized.replace(" ", "")


@dataclass(slots=True)
class ListedSecurity:
    ticker: str
    name: str
    market: str
    aliases: list[str] = field(default_factory=list)

    def normalized_aliases(
        self, alias_normalizer: Callable[[str], str]
    ) -> set[str]:
        raw_aliases = [self.ticker, self.name, *self.aliases]
        return {
            alias_normalizer(alias)
            for alias in raw_aliases
            if alias_normalizer(alias)
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "ListedSecurity":
        aliases = data.get("aliases", [])
        return cls(
            ticker=str(data.get("ticker", "")).strip(),
            name=str(data.get("name", "")).strip(),
            market=str(data.get("market", "")).strip(),
            aliases=[str(alias).strip() for alias in aliases if str(alias).strip()],
        )


class StockUniverse:
    """Resolve extracted company mentions to listed securities with confidence."""

    def __init__(
        self,
        *,
        seed_path: str | Path = DEFAULT_UNIVERSE_SEED_PATH,
        securities: list[ListedSecurity] | None = None,
        alias_normalizer: Callable[[str], str] | None = None,
        acceptance_threshold: float = 0.70,
        fuzzy_threshold: float = 0.74,
    ) -> None:
        self.seed_path = Path(seed_path)
        self.alias_normalizer = alias_normalizer or default_alias_normalizer
        self.acceptance_threshold = acceptance_threshold
        self.fuzzy_threshold = fuzzy_threshold
        self.securities = securities or self._load_seed(self.seed_path)
        self._alias_index = self._build_alias_index()
        self._ticker_index = {security.ticker: security for security in self.securities}

    def _load_seed(self, seed_path: Path) -> list[ListedSecurity]:
        rows = json.loads(seed_path.read_text(encoding="utf-8"))
        return [ListedSecurity.from_dict(row) for row in rows]

    def _build_alias_index(self) -> dict[str, list[ListedSecurity]]:
        index: dict[str, list[ListedSecurity]] = {}
        for security in self.securities:
            for alias in security.normalized_aliases(self.alias_normalizer):
                index.setdefault(alias, []).append(security)
        return index

    def lookup(self, ticker: str) -> ListedSecurity | None:
        return self._ticker_index.get(ticker)

    def lookup_market(self, ticker: str) -> str | None:
        security = self.lookup(ticker)
        return security.market if security else None

    def resolve_entity(
        self,
        entity: "EntityMention | str",
        *,
        min_confidence: float | None = None,
    ) -> list[StockEntityMatch]:
        entity_text = entity.text if hasattr(entity, "text") else str(entity)
        threshold = self.acceptance_threshold if min_confidence is None else min_confidence
        normalized = self.alias_normalizer(entity_text)
        if not normalized:
            return []

        exact_matches = self._alias_index.get(normalized, [])
        if exact_matches:
            return self._format_matches(
                exact_matches,
                entity_text=entity_text,
                matched_alias=normalized,
                base_confidence=0.93 if len(exact_matches) == 1 else 0.78,
                threshold=threshold,
                exact=True,
            )

        fuzzy_candidates = self._find_fuzzy_matches(normalized)
        if not fuzzy_candidates:
            return []
        best_ratio = fuzzy_candidates[0][0]
        return self._format_matches(
            [security for ratio, security, alias in fuzzy_candidates if ratio == best_ratio],
            entity_text=entity_text,
            matched_alias=fuzzy_candidates[0][2],
            base_confidence=best_ratio,
            threshold=threshold,
            exact=False,
        )

    def resolve_entities(
        self,
        entities: list["EntityMention | str"],
        *,
        min_confidence: float | None = None,
    ) -> dict[str, list[StockEntityMatch]]:
        return {
            (entity.text if hasattr(entity, "text") else str(entity)): self.resolve_entity(
                entity,
                min_confidence=min_confidence,
            )
            for entity in entities
        }

    def _find_fuzzy_matches(
        self, normalized_entity: str
    ) -> list[tuple[float, ListedSecurity, str]]:
        candidates: list[tuple[float, ListedSecurity, str]] = []
        for alias, securities in self._alias_index.items():
            ratio = SequenceMatcher(None, normalized_entity, alias).ratio()
            if ratio < self.fuzzy_threshold:
                continue
            for security in securities:
                candidates.append((round(ratio, 4), security, alias))
        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates

    def _format_matches(
        self,
        securities: list[ListedSecurity],
        *,
        entity_text: str,
        matched_alias: str,
        base_confidence: float,
        threshold: float,
        exact: bool,
    ) -> list[StockEntityMatch]:
        results: list[StockEntityMatch] = []
        is_ambiguous = len(securities) > 1
        risk_tags = ["entity-ambiguous"] if is_ambiguous else []
        if not exact:
            risk_tags = [*risk_tags, "fuzzy-alias-match"]
        confidence = round(base_confidence, 4)
        if confidence < threshold:
            return []

        for security in securities:
            reason = "exact-alias-match" if exact else "fuzzy-alias-match"
            results.append(
                StockEntityMatch(
                    ticker=security.ticker,
                    name=security.name,
                    market=security.market,
                    confidence=confidence,
                    entity_text=entity_text,
                    matched_alias=matched_alias,
                    reasons=[reason, f"market:{security.market}"],
                    risk_tags=list(risk_tags),
                )
            )
        return results
