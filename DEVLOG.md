# Development log

## 2026-12-28
- **Did:** made six design decisions; built `parse_mission()`, `decide()` and `check_rules()` with an AI agent; wrote 16 scenarios with expected answers before `decide()`; revised decision 1 (two cups) twice and added 2 scenarios for it; tested whole houses in the simulator.
- **Broke / got stuck on:** the first `parse_mission()` ignored "keep away from the kitchen" without warning, so unfamiliar restrictions are now listed as unclear. The first `decide()` sent s3 back to the entrance.
- **Next:** decide what to do about "skip the kitchen", two targets, and kitchens with unusual objects.
