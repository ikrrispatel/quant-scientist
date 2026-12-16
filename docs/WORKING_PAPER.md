# QuantScientist working-paper structure

This template is populated only from actual generated artifacts. It is not a
claim of peer review or academic publication.

## Abstract

State the question, data source, research design, and result without selecting
only favorable candidates.

## Research question and related work

Describe the economic/statistical rationale and cite the reference analysis in
`references/REFERENCE_ANALYSIS.md`.

## Methodology

Define the target, point-in-time features, chronological splits, execution
timing, costs, model configuration, risk metrics, bootstrap, HAC test, and
Benjamini–Hochberg family.

## Experimental design

Record the hypothesis JSON, dataset manifest/checksum, candidate budget, seed,
training/validation/test dates, and frozen held-out boundary.

## Results

Insert the generated candidate table, model comparison, cost table, IC values,
confidence intervals, FDR-adjusted p-values, and risk metrics from the JSON
result artifact.

## Robustness and failure analysis

Compare regimes, costs, parameters, horizons, and negative controls. Include
failed candidates rather than reporting only the best result.

## Limitations and conclusion

Discuss survivorship, delistings, corporate actions, source licensing,
selection effects, and why historical simulations do not guarantee future
returns.
