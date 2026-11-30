from bharatiq.modules.financials.schemas import CompanyFinancialsResponse


def format_financial_context(financials: CompanyFinancialsResponse) -> str:
    """Serialize verified company financials into a compact, LLM-ready fact sheet."""
    lines: list[str] = [
        f"Company: {financials.display_name}",
        f"Accounting Domain: {financials.accounting_domain.value}",
        "",
    ]

    for period in financials.periods:
        lines.append(
            f"--- FY{period.fiscal_year} ({period.period_type.value}, "
            f"{period.currency} {period.unit}) ---"
        )

        # Raw statement line items
        for item in period.line_items:
            lines.append(f"  - {item.metric_label} ({item.metric_code}): {item.value}")

        # Deterministic ratios
        ratio_parts = [
            f"{key}={val if val is not None else 'N/A'}" for key, val in period.ratios.items()
        ]
        lines.append(f"  Ratios: {', '.join(ratio_parts)}")

        # Deterministic YoY growth
        growth_parts = [
            f"{key}={f'{val}%' if val is not None else 'N/A'}"
            for key, val in period.yoy_growth.items()
        ]
        lines.append(f"  YoY Growth: {', '.join(growth_parts)}")
        lines.append("")

    return "\n".join(lines).strip()
