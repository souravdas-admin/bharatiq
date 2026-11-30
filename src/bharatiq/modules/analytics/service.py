from decimal import Decimal
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.cache import analytics_cache
from bharatiq.modules.analytics.schemas import (
    MetricLeader,
    PeerCompanyMetrics,
    PeerComparisonResponse,
    ScreenerItem,
    ScreenerResponse,
)
from bharatiq.modules.companies.models import AccountingDomain
from bharatiq.modules.companies.service import CompanyService
from bharatiq.modules.financials.service import FinancialService

# Ratios where a lower number is financially stronger
LOWER_IS_BETTER = {"debt_to_equity", "gnpa_pct"}


class ComparisonError(Exception):
    """Base exception for peer comparison validation failures."""


class CompanyNotFoundError(ComparisonError):
    """Raised when one or more requested companies cannot be found."""


class DomainMismatchError(ComparisonError):
    """Raised when attempting to compare companies across incompatible accounting domains."""


class AnalyticsService:
    """Cross-company analytics: peer comparison and financial screening."""

    def __init__(self, db: AsyncSession) -> None:
        self.company_service = CompanyService(db)
        self.financial_service = FinancialService(db)

    async def compare_peers(
        self,
        raw_tickers: str,
        fiscal_year: int | None = None,
    ) -> PeerComparisonResponse:
        # 1. Parse and deduplicate comma-separated identifiers
        seen: set[str] = set()
        identifiers: list[str] = []
        for token in raw_tickers.split(","):
            cleaned = token.strip()
            if cleaned and cleaned.upper() not in seen:
                seen.add(cleaned.upper())
                identifiers.append(cleaned)

        if len(identifiers) < 2 or len(identifiers) > 5:
            raise ComparisonError("Provide between 2 and 5 unique companies to compare.")

        cache_key = f"compare:{','.join(i.upper() for i in identifiers)}:{fiscal_year}"
        cached = await analytics_cache.get(cache_key, PeerComparisonResponse)
        if cached is not None:
            return cached

        # 2. Resolve all companies and enforce the accounting-domain guardrail
        companies = []
        for ident in identifiers:
            company = await self.company_service.resolve_company(ident)
            if company is None:
                raise CompanyNotFoundError(f"Company '{ident}' not found.")
            companies.append(company)

        domains = {c.sector.accounting_domain for c in companies}
        if len(domains) > 1:
            domain_names = ", ".join(sorted(d.value for d in domains))
            raise DomainMismatchError(
                f"Cannot compare companies across different accounting domains ({domain_names}). "
                "Compare banks with banks, and general corporates with general corporates."
            )

        shared_domain = next(iter(domains))

        # 3. Fetch financials for each company
        financials_list = []
        for company in companies:
            fin = await self.financial_service.get_company_financials(str(company.id), years=5)
            if fin is None or not fin.periods:
                raise ComparisonError(f"No financial data available for '{company.display_name}'.")
            financials_list.append((company, fin))

        # Default to the latest fiscal year of the first company if not specified
        target_fy = fiscal_year or financials_list[0][1].periods[0].fiscal_year

        # 4. Extract target-year metrics for each peer
        peers: list[PeerCompanyMetrics] = []
        for company, fin in financials_list:
            period = next((p for p in fin.periods if p.fiscal_year == target_fy), None)
            if period is None:
                raise ComparisonError(
                    f"No FY{target_fy} financial data available for '{company.display_name}'."
                )
            peers.append(
                PeerCompanyMetrics(
                    company_id=company.id,
                    display_name=company.display_name,
                    sector_name=company.sector.name,
                    fiscal_year=target_fy,
                    ratios=period.ratios,
                    yoy_growth=period.yoy_growth,
                )
            )

        # 5. Determine the best-in-class leader for each ratio
        leaders = self._compute_leaders(peers)

        response = PeerComparisonResponse(
            accounting_domain=shared_domain,
            fiscal_year=target_fy,
            peers=peers,
            leaders=leaders,
        )
        await analytics_cache.set(cache_key, response)
        return response

    @staticmethod
    def _compute_leaders(peers: list[PeerCompanyMetrics]) -> dict[str, MetricLeader]:
        leaders: dict[str, MetricLeader] = {}
        ratio_keys = peers[0].ratios.keys()

        for key in ratio_keys:
            candidates: list[tuple[str, Decimal]] = [
                (p.display_name, p.ratios[key]) for p in peers if p.ratios.get(key) is not None
            ]
            if not candidates:
                continue

            winner_name, winner_val = (
                min(candidates, key=lambda item: item[1])
                if key in LOWER_IS_BETTER
                else max(candidates, key=lambda item: item[1])
            )
            leaders[key] = MetricLeader(display_name=winner_name, value=winner_val)

        return leaders

    async def screen_companies(
        self,
        domain: AccountingDomain | None = None,
        sector: str | None = None,
        fiscal_year: int = 2025,
        min_roe: Decimal | None = None,
        max_debt_to_equity: Decimal | None = None,
        min_operating_margin: Decimal | None = None,
        min_nim: Decimal | None = None,
        max_gnpa: Decimal | None = None,
        sort_by: str = "roe_pct",
        sort_order: Literal["asc", "desc"] = "desc",
    ) -> ScreenerResponse:
        cache_key = (
            f"screener:{domain}:{sector}:{fiscal_year}:{min_roe}:{max_debt_to_equity}:"
            f"{min_operating_margin}:{min_nim}:{max_gnpa}:{sort_by}:{sort_order}"
        )
        cached = await analytics_cache.get(cache_key, ScreenerResponse)
        if cached is not None:
            return cached

        companies, _ = await self.company_service.search_companies(
            sector=sector, limit=100, offset=0
        )

        matched: list[ScreenerItem] = []

        for company in companies:
            comp_domain = company.sector.accounting_domain
            if domain is not None and comp_domain != domain:
                continue

            fin = await self.financial_service.get_company_financials(str(company.id), years=5)
            if fin is None:
                continue

            period = next((p for p in fin.periods if p.fiscal_year == fiscal_year), None)
            if period is None:
                continue

            ratios = period.ratios

            # Apply numeric filters (exclude company if a filtered metric is missing)
            if not self._passes_min(ratios.get("roe_pct"), min_roe):
                continue
            if not self._passes_max(ratios.get("debt_to_equity"), max_debt_to_equity):
                continue
            if not self._passes_min(ratios.get("operating_margin_pct"), min_operating_margin):
                continue
            if not self._passes_min(ratios.get("nim_pct"), min_nim):
                continue
            if not self._passes_max(ratios.get("gnpa_pct"), max_gnpa):
                continue

            matched.append(
                ScreenerItem(
                    company_id=company.id,
                    display_name=company.display_name,
                    sector_name=company.sector.name,
                    accounting_domain=comp_domain,
                    fiscal_year=fiscal_year,
                    ratios=ratios,
                    yoy_growth=period.yoy_growth,
                )
            )

        # Sort matched companies; keep items missing the sort metric at the bottom
        with_metric = [m for m in matched if m.ratios.get(sort_by) is not None]
        without_metric = [m for m in matched if m.ratios.get(sort_by) is None]

        with_metric.sort(
            key=lambda m: m.ratios[sort_by],  # type: ignore[arg-type, return-value]
            reverse=(sort_order == "desc"),
        )
        ordered = with_metric + without_metric

        response = ScreenerResponse(total=len(ordered), fiscal_year=fiscal_year, items=ordered)
        await analytics_cache.set(cache_key, response)
        return response

    @staticmethod
    def _passes_min(value: Decimal | None, threshold: Decimal | None) -> bool:
        if threshold is None:
            return True
        return value is not None and value >= threshold

    @staticmethod
    def _passes_max(value: Decimal | None, threshold: Decimal | None) -> bool:
        if threshold is None:
            return True
        return value is not None and value <= threshold
