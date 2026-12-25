# ADR-001 Keep the hand warmer pilot separate from the account backtest

## Status

Accepted

## Date

2026-12-25

## Context

The original product analysis checks whether enough comparable purchases exist to assess the price of SKU 22632. The later study ranks accounts across 20 other products. The [pipeline](../../src/pipeline.py) checks that the pilot stays outside the ranked product list. The [monthly exception query](../../src/exceptions.py) also excludes it.

## Decision

Use the four calibration bands for SKU 22632 to report benchmark coverage and observed median prices in the README. Keep strategy comparisons in a separately labeled section. Verify the [pilot summary](../../evidence/hand_warmer.json) against the local calibration export during reproduction.

## Alternatives considered

Choosing an example from the monthly exceptions would illustrate the backtest but change the original product question. Adding the pilot to the backtest would change the eligible population and require a new experiment.

## Consequences

The pilot supports decisions about which orders have credible comparisons. Its coverage figures cannot measure the financial effect of repricing. The wider study can guide staffing decisions. Any claim about demand response requires additional evidence.
