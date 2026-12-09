export interface ArenaLaneRunRate {
  gross_apr_pct: number;
  gross_bp_day: number;
  est_cost_1x_bp_day: number;
  net_1x_bp_day: number;
  net_2x_bp_day: number;
  net_3x_bp_day: number;
  active_slots?: number;
  target_slots?: number;
}

export interface ArenaLane {
  id: string;
  rank: number;
  name: string;
  category: string;
  description: string;
  historical_verdict: string;
  historical_dsr_m92: number | null;
  historical_ann_pct: number;
  historical_mdd_pct: number;
  leverage: number;
  nav_1x_eur: number;
  nav_2x_eur: number;
  nav_3x_eur: number;
  cumulative_net_2x_pct: number;
  max_drawdown_2x_pct: number;
  effective_live_2x_bp_day: number;
  excess_over_cash_2x_bp_day: number;
  excess_over_venue_bar_2x_bp_day: number;
  composite_score: number;
  kill_switch_status: string;
  turnover_events_total: number;
  live_run_rate: ArenaLaneRunRate;
}

export type ArenaCategoryFilter =
  | "all"
  | "proven_core"
  | "deepened_carry"
  | "defi_vaults"
  | "benchmark";

export function filterAndSortArenaLanes(
  lanes: ArenaLane[],
  category: ArenaCategoryFilter,
  sortBy: "rank" | "net_2x" | "dsr" | "mdd" = "rank",
  search = "",
): ArenaLane[] {
  const q = search.trim().toLowerCase();
  const filtered = lanes.filter((lane) => {
    if (category !== "all" && lane.category !== category) return false;
    if (q) {
      const hay = `${lane.id} ${lane.name} ${lane.description}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const sorted = [...filtered];
  sorted.sort((a, b) => {
    if (sortBy === "net_2x") {
      return b.live_run_rate.net_2x_bp_day - a.live_run_rate.net_2x_bp_day;
    }
    if (sortBy === "dsr") {
      return (b.historical_dsr_m92 ?? -1) - (a.historical_dsr_m92 ?? -1);
    }
    if (sortBy === "mdd") {
      return a.historical_mdd_pct - b.historical_mdd_pct;
    }
    return a.rank - b.rank;
  });
  return sorted;
}

export function computeArenaHeadlineStats(lanes: ArenaLane[], cashBar = 1.13, venueBar = 1.52): {
  totalLanes: number;
  beatingCash: number;
  beatingVenueBar: number;
  leaderId: string | null;
  leaderNet2xBpDay: number;
  healthyKillSwitches: number;
} {
  if (lanes.length === 0) {
    return {
      totalLanes: 0,
      beatingCash: 0,
      beatingVenueBar: 0,
      leaderId: null,
      leaderNet2xBpDay: 0,
      healthyKillSwitches: 0,
    };
  }
  const ranked = [...lanes].sort((a, b) => a.rank - b.rank);
  return {
    totalLanes: lanes.length,
    beatingCash: lanes.filter((l) => l.live_run_rate.net_2x_bp_day >= cashBar).length,
    beatingVenueBar: lanes.filter((l) => l.live_run_rate.net_2x_bp_day >= venueBar).length,
    leaderId: ranked[0]?.id ?? null,
    leaderNet2xBpDay: ranked[0]?.live_run_rate.net_2x_bp_day ?? 0,
    healthyKillSwitches: lanes.filter((l) => l.kill_switch_status === "OK").length,
  };
}
