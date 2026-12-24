# Technical evidence · branch snapshots

Source inspected statically except the separate River release pilot. Counts from GitHub API pages. Contributors are lower bounds from the first page, open items include PRs. Commit is the first non-obvious maintenance candidate in the fetched page, not certified last substantive change. Reports are unconfirmed. Trees show candidate paths, not tested features. UIs, persistent storage, deployment readiness, weights, minimum hardware and dependency compatibility remain unverified unless called out. Dates and branches can differ across cached endpoints.

## [open-edge-platform/anomalib](https://github.com/open-edge-platform/anomalib) · Apache-2.0

Created 2021-11-02 · pushed 2026-12-23 · Python · 6509 stars · 1078 forks · ≥30 contributors · 138 open items · archived False. [API](https://api.github.com/repos/open-edge-platform/anomalib)

- [2026-12-18](https://github.com/open-edge-platform/anomalib/commit/1dee2869371e0eb227173af0dc30007ffc98d504) fix(model): load WinCLIP and AI-VAD CLIP weights on torch 2.16 (#4045)
- [Issue](https://github.com/open-edge-platform/anomalib/issues/4059) ✨ Add PILAR for lightweight feature reconstruction in industrial anomaly detection
- Setup · 4 matches · `pyproject.toml`, `application/backend/pyproject.toml`, `application/binary/sidecar/hooks/setup.py`
- Tests · 257 matches · `tests/README.md`, `tests/fuzzing.md`, `tests/__init__.py`
- Train / inference / evaluation · 46 matches · `tools/benchmark_mebin.py`, `src/anomalib/data/predict.py`, `tools/tiled_ensemble/train.py`
- Deployment / interface · 46 matches · `application/docker/Dockerfile`, `examples/api/02_data/mvtec.py`, `examples/api/02_data/folder.py`
- [src/anomalib/models/image/patchcore/torch_model.py](https://raw.githubusercontent.com/open-edge-platform/anomalib/main/src/anomalib/models/image/patchcore/torch_model.py) · __init__, forward, generate_embedding, reshape_embedding, subsample_embedding, euclidean_dist, nearest_neighbors, compute_anomaly_score

## [online-ml/river](https://github.com/online-ml/river) · BSD-3-Clause

Created 2019-01-24 · pushed 2026-12-22 · Python · 6150 stars · 830 forks · ≥30 contributors · 96 open items · archived False. [API](https://api.github.com/repos/online-ml/river)

- [2026-12-18](https://github.com/online-ml/river/commit/2e7854482cb719230c20e95b4a3de61a52cd99b8) Enable strict typing for river.forest (#2143)
- [Issue](https://github.com/online-ml/river/issues/2161) proba.Beta(600, 600)(0.5) raises ZeroDivisionError instead of returning about 27.634
- Setup · 1 matches · `pyproject.toml`
- Tests · 173 matches · `tests/frames.py`, `tests/__init__.py`, `tests/test_docs.py`
- Train / inference / evaluation · 46 matches · `river/evaluate/gen.py`, `river/drift/retrain.py`, `river/bandit/evaluate.py`
- Deployment / interface · 0 matches · 
- [river/evaluate/progressive_validation.py](https://raw.githubusercontent.com/online-ml/river/main/river/evaluate/progressive_validation.py) · works_with, _evaluation_update, __getitem__, write, flush, _progressive_validation, predict, learn, metric_update, report, iter_progressive_val_score, progressive_val_score, _prepare_metric, _build_clustering_closures, update_transformed
- [river/drift/adwin.py](https://raw.githubusercontent.com/online-ml/river/main/river/drift/adwin.py) · __init__, _reset, width, n_detections, variance, total, estimation, update
- [river/datasets/elec2.py](https://raw.githubusercontent.com/online-ml/river/main/river/datasets/elec2.py) · __init__, _iter
- [river/stream/simulate_qa.py](https://raw.githubusercontent.com/online-ml/river/main/river/stream/simulate_qa.py) · 

## [Nixtla/neuralforecast](https://github.com/Nixtla/neuralforecast) · Apache-2.0

Created 2021-04-26 · pushed 2026-12-21 · Python · 4363 stars · 566 forks · ≥30 contributors · 76 open items · archived False. [API](https://api.github.com/repos/Nixtla/neuralforecast)

- [2026-12-17](https://github.com/Nixtla/neuralforecast/commit/8930db1d986a5591ff3e02a51fb423f26bd87bee) perf(models): build the multivariate training panel once per fit (#1825)
- [Issue](https://github.com/Nixtla/neuralforecast/issues/1865) [Core] Batch-level padding alters training and validation windows when step_size > 1 or val_size > h
- Setup · 4 matches · `pyproject.toml`, `experiments/long_horizon/environment.yml`, `action_files/test_models/requirements.txt`
- Tests · 109 matches · `tests/__init__.py`, `tests/conftest.py`, `tests/test_core.py`
- Train / inference / evaluation · 7 matches · `tests/test_common/test_training_mode.py`, `action_files/test_models/src/evaluation.py`, `action_files/test_models/src/evaluation2.py`
- Deployment / interface · 0 matches · 
- [neuralforecast/models/nhits.py](https://raw.githubusercontent.com/Nixtla/neuralforecast/main/neuralforecast/models/nhits.py) · __init__, forward, _upgrade_hparams, create_stack

## [cleanlab/cleanlab](https://github.com/cleanlab/cleanlab) · Apache-2.0

Created 2018-05-11 · pushed 2026-01-13 · Python · 11798 stars · 955 forks · ≥30 contributors · 202 open items · archived False. [API](https://api.github.com/repos/cleanlab/cleanlab)

- [2026-01-13](https://github.com/cleanlab/cleanlab/commit/750625747de1b26d8530954f51f0530bd0b51d3c) Update CI Build (#1297)
- [Issue](https://github.com/cleanlab/cleanlab/issues/1418) `outlier.correct_precision_errors()` raises `ZeroDivisionError` when `metric='minkowski'` and `p <= 0`
- Setup · 5 matches · `setup.py`, `pyproject.toml`, `requirements-dev.txt`
- Tests · 60 matches · `tests/conftest.py`, `tests/test_rank.py`, `tests/test_util.py`
- Train / inference / evaluation · 2 matches · `cleanlab/benchmarking/__init__.py`, `cleanlab/benchmarking/noise_generation.py`
- Deployment / interface · 0 matches · 
- [cleanlab/filter.py](https://raw.githubusercontent.com/cleanlab/cleanlab/master/cleanlab/filter.py) · find_label_issues, _find_label_issues_multilabel, _keep_at_least_n_per_class, _reduce_prune_counts, find_predicted_neq_given, _find_predicted_neq_given_multilabel, find_label_issues_using_argmax_confusion_matrix, _to_np_array, _init, _get_shared_data, _prune_by_class, _prune_by_count, _multiclass_crossval_predict

## [microsoft/FLAML](https://github.com/microsoft/FLAML) · MIT

Created 2020-08-20 · pushed 2026-12-23 · Jupyter Notebook · 4443 stars · 609 forks · ≥30 contributors · 224 open items · archived False. [API](https://api.github.com/repos/microsoft/FLAML)

- [2026-12-22](https://github.com/microsoft/FLAML/commit/5f950e814dcd1773e0fe0d4383c32da13586cdcd) Default missing optional tolerances and targets in lexico_objectives (#1725)
- [Issue](https://github.com/microsoft/FLAML/issues/1712) Calendar features are constants when fourier_time=False (date_feature_dict)
- Setup · 4 matches · `setup.py`, `pyproject.toml`, `test/test_spark_setup.py`
- Tests · 266 matches · `test/reg.py`, `test/rep.py`, `test/rank.py`
- Train / inference / evaluation · 11 matches · `flaml/automl/training_log.py`, `test/tune/test_constraints.py`, `test/automl/test_constraints.py`
- Deployment / interface · 5 matches · `Dockerfile`, `.devcontainer/Dockerfile`, `test/.Docker/Dockerfile-cpu`
- [flaml/automl/automl.py](https://raw.githubusercontent.com/microsoft/FLAML/main/flaml/automl/automl.py) · _restore_mlflow_after_fit, wrapped, _select_training_log_record, __init__, suggest, on_trial_complete, _learner_size, size, custom_metric, __getstate__, __setstate__, _validate_metric_parameter, _validate_resampler, get_params, config_history, model, best_model_for_estimator, best_estimator, best_iteration, best_config, best_config_per_estimator, b

## [amazon-science/chronos-forecasting](https://github.com/amazon-science/chronos-forecasting) · Apache-2.0

Created 2024-02-23 · pushed 2026-12-22 · Python · 6615 stars · 813 forks · ≥27 contributors · 54 open items · archived False. [API](https://api.github.com/repos/amazon-science/chronos-forecasting)

- [2026-12-22](https://github.com/amazon-science/chronos-forecasting/commit/21338bbc48a944d85c7b36bb2a106775d4001716) Put the fine-tuned Chronos-2 model in eval mode before returning it from fit (#581)
- [Issue](https://github.com/amazon-science/chronos-forecasting/issues/582) [BUG] The evaluation commands in scripts/README.md exit with code 2
- Setup · 2 matches · `pyproject.toml`, `docs/requirements.txt`
- Tests · 20 matches · `test/util.py`, `test/__init__.py`, `test/test_utils.py`
- Train / inference / evaluation · 4 matches · `scripts/training/train.py`, `scripts/evaluation/evaluate.py`, `src/chronos/chronos2/trainer.py`
- Deployment / interface · 0 matches · 
- [src/chronos/chronos2/pipeline.py](https://raw.githubusercontent.com/amazon-science/chronos-forecasting/main/src/chronos/chronos2/pipeline.py) · __init__, _get_prob_mass_per_quantile_level, model_context_length, model_output_patch_size, model_prediction_length, quantiles, max_output_patches, fit, _prepare_inputs_for_long_horizon_unrolling, _autoregressive_unroll_for_long_horizon, predict, _predict_batch, get_num_output_patches, _predict_step, _slide_context_and_future_covariates, predict_qu

## [Lightning-AI/torchmetrics](https://github.com/Lightning-AI/torchmetrics) · Apache-2.0

Created 2020-12-22 · pushed 2026-12-07 · Python · 2494 stars · 645 forks · ≥30 contributors · 415 open items · archived False. [API](https://api.github.com/repos/Lightning-AI/torchmetrics)

- [2026-11-27](https://github.com/Lightning-AI/torchmetrics/commit/276a987b751cafa6ff64953c7dcb1b94d6dc7c94) Count all samples in multilabel ranking loss (#3672)
- [Issue](https://github.com/Lightning-AI/torchmetrics/issues/3820) UpperFaceDynamicsDeviation fails when updates have different numbers of frames
- Setup · 31 matches · `setup.py`, `pyproject.toml`, `requirements.txt`
- Tests · 196 matches · `tests/README.md`, `tests/unittests/__init__.py`, `tests/unittests/conftest.py`
- Train / inference / evaluation · 3 matches · `src/torchmetrics/classification/negative_predictive_value.py`, `tests/unittests/classification/test_negative_predictive_value.py`, `src/torchmetrics/functional/classification/negative_predictive_value.py`
- Deployment / interface · 2 matches · `.devcontainer/Dockerfile`, `dockers/ubuntu-cuda/Dockerfile`
- [src/torchmetrics/functional/classification/calibration_error.py](https://raw.githubusercontent.com/Lightning-AI/torchmetrics/master/src/torchmetrics/functional/classification/calibration_error.py) · _binning_bucketize, _ce_compute, _binary_calibration_error_arg_validation, _binary_calibration_error_tensor_validation, _binary_calibration_error_update, binary_calibration_error, _multiclass_calibration_error_arg_validation, _multiclass_calibration_error_tensor_validation, _multiclass_calibration_error_update, multiclass_calibration_error, calibra

## [yzhao062/pyod](https://github.com/yzhao062/pyod) · BSD-2-Clause

Created 2017-10-03 · pushed 2026-12-19 · Python · 10139 stars · 1530 forks · ≥30 contributors · 205 open items · archived False. [API](https://api.github.com/repos/yzhao062/pyod)

- [2026-12-19](https://github.com/yzhao062/pyod/commit/a94681fac14f24991410edb2b6fc21cf68339e27) Constrain torch in CI and check latest PyG compatibility weekly
- [Issue](https://github.com/yzhao062/pyod/issues/803) HBOS assigns values on internal histogram edges to the wrong bin
- Setup · 4 matches · `setup.py`, `pyproject.toml`, `requirements.txt`
- Tests · 107 matches · `pyod/test/test_cd.py`, `pyod/test/__init__.py`, `pyod/test/conftest.py`
- Train / inference / evaluation · 1 matches · `notebooks/benchmark.py`
- Deployment / interface · 0 matches · 
- [pyod/models/iforest.py](https://raw.githubusercontent.com/yzhao062/pyod/master/pyod/models/iforest.py) · __init__, fit, decision_function, estimators_, estimators_samples_, max_samples_, estimators_features_, n_features_in_, offset_, feature_importances_

## [microsoft/graphrag](https://github.com/microsoft/graphrag) · MIT

Created 2024-03-27 · pushed 2026-12-21 · Python · 37196 stars · 3955 forks · ≥30 contributors · 80 open items · archived False. [API](https://api.github.com/repos/microsoft/graphrag)

- [2026-12-14](https://github.com/microsoft/graphrag/commit/9f837908c0cac04e3673f52db5f64800ac1cadb9) Fix accesbility bug (#2666)
- [Issue](https://github.com/microsoft/graphrag/issues/2680) [Docs]: graphrag-llm PyPI README links resolve under pypi.org instead of GitHub
- Setup · 10 matches · `pyproject.toml`, `packages/graphrag/pyproject.toml`, `unified-search-app/pyproject.toml`
- Tests · 193 matches · `tests/__init__.py`, `tests/conftest.py`, `tests/verbs/util.py`
- Train / inference / evaluation · 1 matches · `tests/unit/cache/test_cache_benchmark.py`
- Deployment / interface · 5 matches · `unified-search-app/Dockerfile`, `packages/graphrag/graphrag/api/index.py`, `packages/graphrag/graphrag/api/query.py`
- [packages/graphrag/graphrag/query/structured_search/global_search/search.py](https://raw.githubusercontent.com/microsoft/graphrag/main/packages/graphrag/graphrag/query/structured_search/global_search/search.py) · __init__, stream_search, search, _map_response_single_batch, _parse_search_response, _reduce_response, _stream_reduce_response

## [stanford-futuredata/ColBERT](https://github.com/stanford-futuredata/ColBERT) · MIT

API unavailable. Direct code and license checked.

- [colbert/modeling/colbert.py](https://raw.githubusercontent.com/stanford-futuredata/ColBERT/main/colbert/modeling/colbert.py) · __init__, try_load_torch_extensions, forward, compute_ib_loss, query, doc, score, mask, colbert_score_reduce, colbert_score, colbert_score_packed
- [LICENSE](https://raw.githubusercontent.com/stanford-futuredata/ColBERT/main/LICENSE) · 

## [flwrlabs/flower](https://github.com/flwrlabs/flower) · Apache-2.0

Created 2020-02-17 · pushed 2026-12-23 · Python · 7252 stars · 1279 forks · ≥30 contributors · 429 open items · archived False. [API](https://api.github.com/repos/flwrlabs/flower)

- [2026-12-23](https://github.com/flwrlabs/flower/commit/72727313853d9814fc5af9034c3a1d1ee79d9a1f) fix(*:skip): Update GitPython to 3.2.1 (#8750)
- [Issue](https://github.com/flwrlabs/flower/issues/8748) [Bug]: SecAgg+ returns wrong aggregate for scalar (0-d) parameters (offset and scaling not applied)
- Setup · 105 matches · `dev/pyproject.toml`, `agent/pyproject.toml`, `datasets/pyproject.toml`
- Tests · 32 matches · `framework/e2e/test_legacy.sh`, `framework/e2e/test_windows.sh`, `framework/e2e/test_superlink.sh`
- Train / inference / evaluation · 18 matches · `baselines/ssfl/ssfl/training.py`, `baselines/craft/craft/evaluation.py`, `baselines/ssfl/tests/test_training.py`
- Deployment / interface · 119 matches · `.devcontainer/Dockerfile`, `framework/py/flwr/server/server.py`, `framework/py/flwr/server/history.py`
- [framework/py/flwr/server/strategy/fedavg.py](https://raw.githubusercontent.com/flwrlabs/flower/main/framework/py/flwr/server/strategy/fedavg.py) · __init__, __repr__, num_fit_clients, num_evaluation_clients, initialize_parameters, evaluate, configure_fit, configure_evaluate, aggregate_fit, aggregate_evaluate

## [DLR-RM/stable-baselines3](https://github.com/DLR-RM/stable-baselines3) · MIT

Created 2020-05-05 · pushed 2026-12-11 · Python · 14151 stars · 2193 forks · ≥30 contributors · 99 open items · archived False. [API](https://api.github.com/repos/DLR-RM/stable-baselines3)

- [2026-12-11](https://github.com/DLR-RM/stable-baselines3/commit/928637704bac7a3334a82c5f01b5f022d514384c) Add security warnings for loading functions (#2305)
- [Issue](https://github.com/DLR-RM/stable-baselines3/issues/2309) [Bug]: VecEnvWrapper hides reset_infos from the underlying vectorized environment
- Setup · 2 matches · `setup.py`, `pyproject.toml`
- Tests · 31 matches · `tests/__init__.py`, `tests/test_cnn.py`, `tests/test_gae.py`
- Train / inference / evaluation · 3 matches · `tests/test_predict.py`, `tests/test_train_eval_mode.py`, `stable_baselines3/common/evaluation.py`
- Deployment / interface · 1 matches · `Dockerfile`
- [stable_baselines3/ppo/ppo.py](https://raw.githubusercontent.com/DLR-RM/stable-baselines3/master/stable_baselines3/ppo/ppo.py) · __init__, _setup_model, train, learn

## [torchgeo/torchgeo](https://github.com/torchgeo/torchgeo) · MIT

Created 2021-05-21 · pushed 2026-12-21 · Python · 4281 stars · 620 forks · ≥30 contributors · 213 open items · archived False. [API](https://api.github.com/repos/torchgeo/torchgeo)

- [2026-12-21](https://github.com/torchgeo/torchgeo/commit/63a553bf5e7de0babd169a8fc29606fe8c9677c1) U-Net metadata: use lowercase (#4354)
- [Issue](https://github.com/torchgeo/torchgeo/issues/4364) kornia update: bugfix for horizontal flip in keypoints
- Setup · 1 matches · `pyproject.toml`
- Tests · 3622 matches · `tests/__init__.py`, `tests/conftest.py`, `tests/datasets/aws`
- Train / inference / evaluation · 7 matches · `torchgeo/trainers/__init__.py`, `torchgeo/datasets/ssl4eo_benchmark.py`, `tests/data/copernicus/pretrain/data.py`
- Deployment / interface · 207 matches · `docs/api/index.rst`, `docs/api/tasks.rst`, `docs/api/losses.rst`
- [torchgeo/datasets/eurosat.py](https://raw.githubusercontent.com/torchgeo/torchgeo/main/torchgeo/datasets/eurosat.py) · __init__, is_in_split, __getitem__, _verify, _validate_bands

## [facebookresearch/faiss](https://github.com/facebookresearch/faiss) · MIT

Created 2017-02-07 · pushed 2026-12-23 · C++ · 42171 stars · 4734 forks · ≥30 contributors · 417 open items · archived False. [API](https://api.github.com/repos/facebookresearch/faiss)

- [2026-12-23](https://github.com/facebookresearch/faiss/commit/fc998635b9850d4118ffac564ba5f8c78bf3ac2d) Vectorize BF16 code-to-code L2 on RISC-V (#4503)
- [Issue](https://github.com/facebookresearch/faiss/issues/6136) faiss-cpu Linux wheels run SSE BLAS kernels on Sapphire Rapids (bundled OpenBLAS 0.3.15)
- Setup · 2 matches · `pyproject.toml`, `faiss/python/setup.py`
- Tests · 224 matches · `tests/test_io.py`, `tests/test_util.h`, `misc/test_blas.cpp`
- Train / inference / evaluation · 5 matches · `contrib/evaluation.py`, `benchs/bench_fw/benchmark.py`, `benchs/bench_fw/benchmark_io.py`
- Deployment / interface · 1 matches · `faiss/cppcontrib/docker_dev/Dockerfile`
- [faiss/IndexIVF.cpp](https://raw.githubusercontent.com/facebookresearch/faiss/main/faiss/IndexIVF.cpp) · IndexIVF, add, add_with_ids, add_sa_codes, add_core, make_direct_map, set_direct_map_type, search, search_preassigned, range_search, range_search_preassigned, search1, get_InvertedListScanner, reconstruct, reconstruct_n, check_ids_sorted, decode_vectors, sa_code_size, sa_encode, search_and_reconstruct, search_and_return_codes, reconstruct_from_offs

## [google-research/timesfm](https://github.com/google-research/timesfm) · Apache-2.0

Created 2024-04-29 · pushed 2026-12-17 · Python · 36621 stars · 3637 forks · ≥30 contributors · 268 open items · archived False. [API](https://api.github.com/repos/google-research/timesfm)

- [2026-12-17](https://github.com/google-research/timesfm/commit/45fea6d91a83bdfdb15dfd536d6937c4d54d2568) Address PR #596 review comments on BigQuery backend
- [Issue](https://github.com/google-research/timesfm/issues/608) [google-research/timesfm] MAPTRIX audit + 3+1 fix rounds: 34.1 -> 40.5 / 100
- Setup · 3 matches · `pyproject.toml`, `requirements.txt`, `v1/pyproject.toml`
- Tests · 23 matches · `tests/__init__.py`, `tests/test_configs.py`, `tests/test_xreg_lib.py`
- Train / inference / evaluation · 10 matches · `src/timesfm3/evaluator.py`, `src/timesfm3/torch/evaluator.py`, `src/timesfm3/torch/evaluator_test.py`
- Deployment / interface · 0 matches · 
- [src/timesfm/timesfm_2p5/timesfm_2p5_torch.py](https://raw.githubusercontent.com/google-research/timesfm/master/src/timesfm/timesfm_2p5/timesfm_2p5_torch.py) · __init__, load_checkpoint, forward, decode, forecast_naive, _from_pretrained, _save_pretrained, compile, _compiled_decode, flip_quantile_fn

## [vllm-project/vllm](https://github.com/vllm-project/vllm) · Apache-2.0

Created 2023-02-09 · pushed 2026-12-23 · Python · 99397 stars · 26697 forks · ≥30 contributors · 13923 open items · archived False. [API](https://api.github.com/repos/vllm-project/vllm)

- [2026-12-23](https://github.com/vllm-project/vllm/commit/c966421b26cc6fbb0bbaffdd97eaf24235f0a099) [Perf][KV Offload] Skip the offload commit while GPU blocks cannot hold a readable hit (#75909)
- [Issue](https://github.com/vllm-project/vllm/issues/77279) [Bug]: Gemma 4 and EmbeddingGemma 2 audio crashes when --dtype differs from the checkpoint's
- Setup · 43 matches · `setup.py`, `pyproject.toml`, `requirements/cpu.txt`
- Tests · 3541 matches · `tests/utils.py`, `tests/AGENTS.md`, `tests/CLAUDE.md`
- Train / inference / evaluation · 311 matches · `benchmarks/__init__.py`, `vllm/benchmarks/plot.py`, `vllm/benchmarks/serve.py`
- Deployment / interface · 132 matches · `docker/Dockerfile`, `docs/api/README.md`, `docker/Dockerfile.cpu`
- [vllm/v1/core/sched/scheduler.py](https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/core/sched/scheduler.py) · __init__, _drafts_unused, _min_in_flight_output_tokens, _validate_prefill_chunk_alignment, _mamba_block_aligned_split, _get_local_prefix_cache_hit, _clip_prefill_chunk_end, schedule, waiting_lora_blocked, skip_request, _build_kv_connector_meta, _get_new_block_ids_to_zero, _preempt_request, _update_after_schedule, _update_request_as_session, _emit_d

## [huggingface/peft](https://github.com/huggingface/peft) · Apache-2.0

Created 2022-11-25 · pushed 2026-12-23 · Python · 22053 stars · 2755 forks · ≥30 contributors · 135 open items · archived False. [API](https://api.github.com/repos/huggingface/peft)

- [2026-12-23](https://github.com/huggingface/peft/commit/ffbece50fa9bb146853a28e92e5cc4cb9f4a31af) DOC Caveat on loading pruned AdaLoRA checkpoints (#4380)
- [Issue](https://github.com/huggingface/peft/issues/4381) DoRA Conv1d/Conv2d/Conv3d fails with float16 or bfloat16 base weights when training with nonzero LoRA dropout
- Setup · 24 matches · `setup.py`, `pyproject.toml`, `requirements.txt`
- Tests · 83 matches · `tests/README.md`, `tests/__init__.py`, `tests/conftest.py`
- Train / inference / evaluation · 30 matches · `examples/sft/train.py`, `scripts/train_memory.py`, `tests/training/lora_tp.py`
- Deployment / interface · 3 matches · `docker/peft-cpu/Dockerfile`, `docker/peft-gpu/Dockerfile`, `examples/lora_finetuning_transformer_engine/Dockerfile`
- [src/peft/tuners/lora/layer.py](https://raw.githubusercontent.com/huggingface/peft/main/src/peft/tuners/lora/layer.py) · supports_lora_conversion, supports_probabilistic_sampling, init, merge_safe, merge_unsafe, unmerge, forward, __init__, delete_adapter, _get_in_out_features, lora_variants, resolve_lora_variant, update_layer, nora_init, reset_lora_parameters, _sync_tp_replicated_lora_weights, _sync_fsdp_lora_weights, local, average_gradient, olora_init, pissa_init, 

## [facebookresearch/segment-anything](https://github.com/facebookresearch/segment-anything) · Apache-2.0

Created 2023-03-23 · pushed 2024-09-18 · Jupyter Notebook · 55318 stars · 6433 forks · ≥17 contributors · 608 open items · archived False. [API](https://api.github.com/repos/facebookresearch/segment-anything)

- [2024-09-18](https://github.com/facebookresearch/segment-anything/commit/dca509fe793f601edb92606367a655c15ac00fdf) add a more detailed description of SAM 2 in README.md
- [Issue](https://github.com/facebookresearch/segment-anything/issues/873) https://github.com/facebookresearch/segment-anything/issues/864
- Setup · 1 matches · `setup.py`
- Tests · 0 matches · 
- Train / inference / evaluation · 1 matches · `segment_anything/predictor.py`
- Deployment / interface · 0 matches · 
- [segment_anything/predictor.py](https://raw.githubusercontent.com/facebookresearch/segment-anything/main/segment_anything/predictor.py) · __init__, set_image, set_torch_image, predict, predict_torch, get_image_embedding, device, reset_image

## [evidentlyai/evidently](https://github.com/evidentlyai/evidently) · Apache-2.0

Created 2020-11-25 · pushed 2026-09-29 · Jupyter Notebook · 8173 stars · 1010 forks · ≥30 contributors · 399 open items · archived False. [API](https://api.github.com/repos/evidentlyai/evidently)

- [2026-09-10](https://github.com/evidentlyai/evidently/commit/34771fe41c08ca074d96a52aaf4a45cd640cbaf5) Update version of pypa/gh-action-pypi-publish to 1.14.2 (#1925)
- [Issue](https://github.com/evidentlyai/evidently/issues/2034) Regression dummy MAPE baseline raises IndexError on symmetric signed or all-zero targets
- Setup · 6 matches · `pyproject.toml`, `tests/test_setup.py`, `requirements.dev.txt`
- Tests · 261 matches · `tests/__init__.py`, `tests/conftest.py`, `tests/test_core.py`
- Train / inference / evaluation · 5 matches · `src/evidently/legacy/metrics/recsys/train_stats.py`, `src/evidently/legacy/metrics/data_quality/conflict_prediction_metric.py`, `src/evidently/legacy/metrics/regression_performance/predicted_vs_actual.py`
- Deployment / interface · 26 matches · `docker/Dockerfile.service`, `ui/service/src/api/index.ts`, `docker/Dockerfile.service.dev`
- [src/evidently/legacy/calculations/stattests/psi.py](https://raw.githubusercontent.com/evidentlyai/evidently/main/src/evidently/legacy/calculations/stattests/psi.py) · _psi

## [py-why/EconML](https://github.com/py-why/EconML) · MIT

Created 2018-04-30 · pushed 2026-12-21 · Jupyter Notebook · 4889 stars · 850 forks · ≥30 contributors · 438 open items · archived False. [API](https://api.github.com/repos/py-why/EconML)

- [2026-11-19](https://github.com/py-why/EconML/commit/0a42032ece0e6d662d32dc135713422604a8e49e) Use fitted metalearner models directly
- [Issue](https://github.com/py-why/EconML/issues/1101) DRTester.evaluate_uplift: p-value is one tail of /z/
- Setup · 2 matches · `setup.py`, `pyproject.toml`
- Tests · 46 matches · `econml/tests/dgp.py`, `econml/tests/__init__.py`, `econml/tests/test_dml.py`
- Train / inference / evaluation · 5 matches · `econml/inference/__init__.py`, `econml/inference/_bootstrap.py`, `econml/inference/_inference.py`
- Deployment / interface · 0 matches · 
- [econml/dml/dml.py](https://raw.githubusercontent.com/py-why/EconML/main/econml/dml/dml.py) · _combine, __init__, predict, score, _wrap_scoring, train, best_model, best_score, _make_first_stage_selector, fit, original_featurizer, featurizer_, model_final_, model_cate, models_y, models_t, cate_feature_names, _gen_allowed_missing_vars, _gen_featurizer, _gen_model_y, _gen_model_t, _gen_model_final, _gen_rlearner_model_final, refit_final, bias_
- [LICENSE](https://raw.githubusercontent.com/py-why/EconML/main/LICENSE) · 
