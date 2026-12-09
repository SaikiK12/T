import test from "node:test";
import assert from "node:assert/strict";
import {
  computeArenaHeadlineStats,
  filterAndSortArenaLanes,
  type ArenaLane,
} from "./paperArenaLogic";

const SAMPLE_LANES: ArenaLane[] = [
  {
    id: "L01_MASTER_DEEP_D8",
    rank: 1,
    name: "Master Deep Portfolio (Total w/ Cash)",
    category: "proven_core",
    description: "92% Deepened 12C carry + 8% DSV + cash",
    historical_verdict: "PROVEN_OOS",
    historical_dsr_m92: 0.9496,
    historical_ann_pct: 16.47,
    historical_mdd_pct: 0.91,
    leverage: 2.4,
    nav_1x_eur: 2001.2,
    nav_2x_eur: 2000.4,
    nav_3x_eur: 1999.6,
    cumulative_net_2x_pct: 0.02,
    max_drawdown_2x_pct: 0.05,
    effective_live_2x_bp_day: 4.5,
    excess_over_cash_2x_bp_day: 3.37,
    excess_over_venue_bar_2x_bp_day: 2.98,
    composite_score: 4.48,
    kill_switch_status: "OK",
    turnover_events_total: 3,
    live_run_rate: {
      gross_apr_pct: 19.5,
      gross_bp_day: 5.34,
      est_cost_1x_bp_day: 0.42,
      net_1x_bp_day: 4.92,
      net_2x_bp_day: 4.5,
      net_3x_bp_day: 4.08,
    },
  },
  {
    id: "L04_CARRY_12C_4SLOTS_1X_D4",
    rank: 2,
    name: "Deep Carry 12C (4-Slot, 1.0x)",
    category: "deepened_carry",
    description: "Unlevered 4-slot 12C HL/KF/LT carry",
    historical_verdict: "PROVEN_OOS",
    historical_dsr_m92: 0.9903,
    historical_ann_pct: 6.82,
    historical_mdd_pct: 0.25,
    leverage: 1.0,
    nav_1x_eur: 2000.5,
    nav_2x_eur: 2000.1,
    nav_3x_eur: 1999.7,
    cumulative_net_2x_pct: 0.005,
    max_drawdown_2x_pct: 0.01,
    effective_live_2x_bp_day: 2.1,
    excess_over_cash_2x_bp_day: 0.97,
    excess_over_venue_bar_2x_bp_day: 0.58,
    composite_score: 2.09,
    kill_switch_status: "OK",
    turnover_events_total: 4,
    live_run_rate: {
      gross_apr_pct: 9.1,
      gross_bp_day: 2.49,
      est_cost_1x_bp_day: 0.19,
      net_1x_bp_day: 2.3,
      net_2x_bp_day: 2.1,
      net_3x_bp_day: 1.9,
    },
  },
  {
    id: "L12_TBILL_CASH_HURDLE",
    rank: 3,
    name: "Benchmark: Risk-Free Cash",
    category: "benchmark",
    description: "Zero-risk 4.13% T-bill cash hurdle",
    historical_verdict: "BENCHMARK",
    historical_dsr_m92: null,
    historical_ann_pct: 4.13,
    historical_mdd_pct: 0.0,
    leverage: 1.0,
    nav_1x_eur: 2000.0,
    nav_2x_eur: 2000.0,
    nav_3x_eur: 2000.0,
    cumulative_net_2x_pct: 0.0,
    max_drawdown_2x_pct: 0.0,
    effective_live_2x_bp_day: 1.13,
    excess_over_cash_2x_bp_day: 0.0,
    excess_over_venue_bar_2x_bp_day: -0.39,
    composite_score: 1.13,
    kill_switch_status: "OK",
    turnover_events_total: 1,
    live_run_rate: {
      gross_apr_pct: 4.13,
      gross_bp_day: 1.13,
      est_cost_1x_bp_day: 0.0,
      net_1x_bp_day: 1.13,
      net_2x_bp_day: 1.13,
      net_3x_bp_day: 1.13,
    },
  },
];

test("filterAndSortArenaLanes filters by category and search query", () => {
  const carryOnly = filterAndSortArenaLanes(SAMPLE_LANES, "deepened_carry", "rank");
  assert.equal(carryOnly.length, 1);
  assert.equal(carryOnly[0].id, "L04_CARRY_12C_4SLOTS_1X_D4");

  const searchHit = filterAndSortArenaLanes(SAMPLE_LANES, "all", "rank", "t-bill");
  assert.equal(searchHit.length, 1);
  assert.equal(searchHit[0].id, "L12_TBILL_CASH_HURDLE");
});

test("filterAndSortArenaLanes sorts by DSR and lowest historical MDD", () => {
  const byDsr = filterAndSortArenaLanes(SAMPLE_LANES, "all", "dsr");
  assert.equal(byDsr[0].id, "L04_CARRY_12C_4SLOTS_1X_D4");
  assert.equal(byDsr[2].id, "L12_TBILL_CASH_HURDLE");

  const byMdd = filterAndSortArenaLanes(SAMPLE_LANES, "all", "mdd");
  assert.equal(byMdd[0].id, "L12_TBILL_CASH_HURDLE");
  assert.equal(byMdd[1].id, "L04_CARRY_12C_4SLOTS_1X_D4");
});

test("computeArenaHeadlineStats counts cash and venue-bar winners accurately", () => {
  const stats = computeArenaHeadlineStats(SAMPLE_LANES);
  assert.equal(stats.totalLanes, 3);
  assert.equal(stats.beatingCash, 3);
  assert.equal(stats.beatingVenueBar, 2);
  assert.equal(stats.leaderId, "L01_MASTER_DEEP_D8");
  assert.equal(stats.healthyKillSwitches, 3);
});
