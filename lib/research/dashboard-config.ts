import type { Company, DashboardConfig } from "./types";

// The monthly and quarterly variants are mutually exclusive. Missing or
// malformed data remains a hard failure; explicit null is valid only for an
// identified US issuer with source-linked official fiscal quarters.
export function parseDashboardConfig(value: string | null | undefined, company: Pick<Company, "market" | "currency">): DashboardConfig | null {
  if (!value) return null;
  try {
    const parsed = JSON.parse(value) as DashboardConfig;
    if (!parsed || !Array.isArray(parsed.headlineForecastYears) ||
        !parsed.headlineForecastYears.every(year => Number.isInteger(year) && year >= 1900 && year <= 2100)) return null;
    if (parsed.monthlyRevenue === null) {
      const quarter = parsed.quarterlyRevenue;
      if (!["US", "NASDAQ", "NYSE", "AMEX"].includes(company.market) || company.currency !== "USD" ||
          !quarter || quarter.unitLabel !== "USD million" ||
          typeof quarter.reason !== "string" || !quarter.reason.trim() ||
          !Array.isArray(quarter.sourceIds) || !quarter.sourceIds.length ||
          !quarter.sourceIds.every(id => typeof id === "string" && id.trim())) return null;
    } else {
      const monthly = parsed.monthlyRevenue;
      if (!monthly || !Number.isInteger(monthly.focusYear) ||
          !Number.isInteger(monthly.cumulativeThroughMonth) ||
          monthly.cumulativeThroughMonth < 1 || monthly.cumulativeThroughMonth > 12 ||
          !Number.isFinite(monthly.unitDivisor) || monthly.unitDivisor <= 0 ||
          typeof monthly.unitLabel !== "string" || !monthly.unitLabel.trim()) return null;
    }
    return parsed;
  } catch { return null; }
}

// Do not send Infinity/-Infinity as a D1 bind parameter for an empty cohort.
export function headlineForecastYear(config: DashboardConfig): number | undefined {
  return config.headlineForecastYears.length ? Math.max(...config.headlineForecastYears) : undefined;
}

export function forecastRangeLabel(config: DashboardConfig): string {
  if (!config.headlineForecastYears.length) return "無可比較 EPS 預估";
  return `${Math.min(...config.headlineForecastYears)}F / ${Math.max(...config.headlineForecastYears)}F 預估`;
}
