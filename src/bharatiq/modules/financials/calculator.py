from decimal import ROUND_HALF_UP, Decimal

from bharatiq.modules.companies.models import AccountingDomain

TWO_PLACES = Decimal("0.01")
HUNDRED = Decimal("100")


def _round2(value: Decimal) -> Decimal:
    """Round a Decimal to 2 decimal places using standard financial rounding."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def safe_divide(numerator: Decimal | None, denominator: Decimal | None) -> Decimal | None:
    """Divide two Decimals safely; return None if either is missing or denominator is zero."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def compute_percentage(numerator: Decimal | None, denominator: Decimal | None) -> Decimal | None:
    """Compute (numerator / denominator) * 100, rounded to 2 decimal places."""
    ratio = safe_divide(numerator, denominator)
    if ratio is None:
        return None
    return _round2(ratio * HUNDRED)


def compute_yoy_growth(current: Decimal | None, previous: Decimal | None) -> Decimal | None:
    """Compute Year-over-Year growth %: ((current - previous) / abs(previous)) * 100."""
    if current is None or previous is None or previous == 0:
        return None
    growth = ((current - previous) / abs(previous)) * HUNDRED
    return _round2(growth)


def compute_ratios(
    metrics: dict[str, Decimal],
    domain: AccountingDomain,
) -> dict[str, Decimal | None]:
    """Compute domain-appropriate financial ratios from raw line-item metrics."""
    net_profit = metrics.get("net_profit")
    total_equity = metrics.get("total_equity")

    if domain == AccountingDomain.BANKING:
        total_assets = metrics.get("total_assets")
        nii = metrics.get("net_interest_income")

        # Use reported NIM if available, otherwise approximate from NII / Total Assets
        nim = metrics.get("nim_pct")
        if nim is None:
            nim = compute_percentage(nii, total_assets)
        else:
            nim = _round2(nim)

        return {
            "roe_pct": compute_percentage(net_profit, total_equity),
            "roa_pct": compute_percentage(net_profit, total_assets),
            "nim_pct": nim,
            "casa_ratio_pct": _round2(metrics["casa_ratio_pct"])
            if "casa_ratio_pct" in metrics
            else None,
            "gnpa_pct": _round2(metrics["gnpa_pct"]) if "gnpa_pct" in metrics else None,
        }

    # General corporate domain (IT, Energy, Manufacturing, etc.)
    revenue = metrics.get("revenue")
    operating_profit = metrics.get("operating_profit")
    total_debt = metrics.get("total_debt")

    debt_to_equity = safe_divide(total_debt, total_equity)
    capital_employed = (
        total_equity + total_debt if total_equity is not None and total_debt is not None else None
    )

    return {
        "operating_margin_pct": compute_percentage(operating_profit, revenue),
        "net_profit_margin_pct": compute_percentage(net_profit, revenue),
        "roe_pct": compute_percentage(net_profit, total_equity),
        "roce_pct": compute_percentage(operating_profit, capital_employed),
        "debt_to_equity": _round2(debt_to_equity) if debt_to_equity is not None else None,
    }
