# TASK-01 V2 — Used Motorcycle Price Prediction

## Decision and intended use

A buyer comparing a used bike or a seller considering a price in India needs a reference amount for a motorcycle with similar attributes. The MVP estimates the observed source price in INR. It supports comparison. It cannot certify a vehicle's condition, establish fair market value, or predict a completed sale with verified accuracy.

## Regression specification

One observation is one CSV record. Learn a function of available motorcycle and location attributes that predicts the numeric response `price` in INR. Kaggle identifies the currency and target. The stage at which the price was observed is unknown. Candidate inputs are model name, model year, distance driven, owner category, seller location, fuel economy and engine power. At prediction time the buyer or seller must know or supply the inputs used by the selected model. Check availability of specifications such as mileage and power before retaining them. The response is unavailable at inference.

The publisher describes web collection from an Indian used-bike portal. The approved v1 archive contains no vehicle ID, observation date, explicit age or separate brand column. Model year alone cannot establish age at observation. See the [source contract](data_collection/kaggle_raw_schema_v1.md) and [provenance manifest](data_collection/manifests/used_bikes_india.json).

## Modeling and evaluation plan

Start with a training-median price predictor and an interpretable tabular regression baseline. Ask whether attributes improve absolute error over the median and whether errors differ across supported price, location and model-year groups. Choose MAE in INR as primary because it expresses the average absolute pricing error in the user's currency. Track RMSE for large misses, median absolute error for typical misses and R² for relative fit. Zero prices prevent ordinary MAPE over the full release.

Investigate duplicate and related observations before fixing a split protocol. An exact row match does not establish physical vehicle identity, and related records can leak across partitions without matching exactly. Decide grouping proxies, missing-value handling, zero-target policy, validation design and minimum subgroup sizes during downstream work. Document coverage and uncertainty. Reserve an independent final test set before selection. Fit every preprocessing step only on the training portion of each validation split.

## Scope, limitations and acceptance

The MVP covers used motorcycles in the Indian source population. Portal coverage, selection probabilities and observation dates are unknown. Historical observations may poorly represent current prices. Results cannot establish predictive validity for Vietnam, including after currency conversion. Confirm permitted use before training.

Accept V2 when users, target, currency, source, available inputs, evaluation protocol and unresolved assumptions are documented, project navigation identifies India as active, and the historical [Vietnam specification](problem_definition.md) and governance evidence remain accessible. Later modeling acceptance requires a reproducible baseline comparison and independent evaluation. A numerical deployment threshold remains open.
