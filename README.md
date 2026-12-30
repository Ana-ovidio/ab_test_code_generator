# A/B tests with trend, seasonality and interference: dissertation code

Object-oriented code that reproduces the numbers, tables and figures of the dissertation. Each section of the
dissertation is one notebook, and each notebook is an ETL (extract, transform, validate, load) that runs one
class from `src/`.

Implemented: Chapter 2 (A/B tests without interference) with Appendix A.5, and the experiment sizing chapter
with its appendix. The other chapters follow the same pattern.

Numbering: `chapter_2` follows the current version of the text. The folders `chapter_3` and `appendix_b` were
written for the previous version, before a chapter was added at the beginning; in the current text that
content is Chapter 4 and Appendix C, and its figure and table numbers are 4.x.

## Layout

```
notebooks/                          one folder per chapter, one notebook per section
  chapter_2_ab_tests_without_interference/   2_0 ... 2_5
  appendix_a_chapter_2_proofs/      a_3, a_5
  chapter_3_experiment_sizing/      3_0 ... 3_6
  appendix_b_chapter_3_proofs/      b_1
  tools/                            sizing_suggestion (not a section of the text)
src/
  configs/                          parameters (TOML): chapter_2.toml, chapter_2_diagrams.toml, chapter_3.toml,
                                    chapter_3_flowcharts.toml
  data/chapter_2/                   saved results of the original simulation run of Section 2.5 (four CSV files)
  hooks/                            file connectors: JSON, text, TOML, CSV, figures
  utils/                            base classes and helpers shared by every chapter
  modules/
    calculators/                    generic mathematics (Kalman filter, power, Monte Carlo, sizing, MLE,
                                    estimators of the effect, data generator, C core of the filter in native/)
    extractors/chapter_N/           inputs: planning parameters, flowchart texts, synthetic data
    transformers/chapter_N/         computations, tables and figures
    validators/chapter_N/           checks against the numbers printed in the text
    loaders/                        writers of results, tables and figures
    etl/chapter_N/                  one ETL class per notebook
  results/  figs/  tables/          outputs, by chapter
tests/
```

## Base classes (`src/utils`)

| Class | File | Role |
|---|---|---|
| `BaseETL` | `base_etl.py` | abstract `extract`, `transform`, `validate`, `load`; `run()` calls the four in order |
| `BaseExtractor` | `base_extractor.py` | abstract `extract` |
| `BaseTransformer` | `base_transformer.py` | abstract `process_data` |
| `BaseValidator` | `base_validator.py` | abstract `validate`, returns a `ValidationReport` of `CheckResult` |
| `BaseLoader` | `base_loader.py` | abstract `write`, keeps the list of files written |

Classes used by several processes live in `src/modules`: `SectionETL` (`modules/etl/section_etl.py`, the ETL of
one section of the text: output folders, run manifest, merged validation report), `MonteCarlo`, `KalmanFilter`,
`SampleSizer`, `ZTest`, `VaryingEffectMLE` (`modules/calculators/`).

Inheritance of a notebook class, for example Section 3.3:

```
BaseETL → SectionETL → Chapter3ETL → OptimizationProblemETL
```

## Notebooks

Every notebook has the same cells:

```python
profile = NotebookHelper.get_profile(default="quick")
etl = OptimizationProblemETL(profile=profile, output_root=output_root)
parameters = etl.extract()        # reads src/configs
output = etl.transform()          # computes results, tables and figures
report = etl.validate(output)     # compares with the numbers printed in the text
written = etl.load(output)        # writes src/results, src/tables, src/figs
```

| Notebook | Class | Produces |
|---|---|---|
| `3_0_procedure_overview` | `ProcedureOverviewETL` | Figure 3.1 |
| `3_1_power_significance_and_mde` | `PowerAndMdeETL` | Figure 3.2 |
| `3_2_power_in_state_space_model` | `StateSpacePowerETL` | Figure 3.3 |
| `3_3_optimization_problem` | `OptimizationProblemETL` | Table 3.2, Figures 3.4 and 3.5 |
| `3_4_sizing_with_known_graph` | `KnownGraphSizingETL` | Table 3.3, Figure 3.6 |
| `3_5_sizing_with_unknown_graph` | `UnknownGraphSizingETL` | Figure 3.7 |
| `3_6_simulation_study` | `SimulationStudyETL` | Tables 3.4, 3.5, 3.6, Figures 3.8 and 3.9 |
| `b_1_contrast_and_period_mean` | `ContrastAndPeriodMeanETL` | check of equation (B.1) |
| `tools/sizing_suggestion` | `SizingSuggestionETL` | suggested n and T for a given MDE |

Figure 3.1 comes before Section 3.1 in the text, so it has its own notebook (`3_0`).

## Running

```bash
uv venv --python 3.12
uv pip install numpy==2.5.5 scipy==1.18.1 matplotlib==3.11.2 pytest nbclient nbformat ipykernel jupyterlab
.venv/bin/jupyter lab notebooks/                                   # interactive
ABTEST_PROFILE=full .venv/bin/jupyter nbconvert --to notebook --execute --inplace \
    notebooks/chapter_3_experiment_sizing/3_6_simulation_study.ipynb
```

Parameters of a notebook can be set by environment variables, without editing it: `ABTEST_PROFILE` (`quick` or
`full`), `ABTEST_PROCESSES` (worker processes; default: every core) and `ABTEST_OUTPUT_ROOT` (default: `src/`).

Profiles: `quick` uses few replicas and only tests the chain; it writes to `src/results/quick/…` and never
overwrites the real outputs. `full` uses the replicas of the text and writes to `src/results/chapter_3`,
`src/figs/chapter_3` and `src/tables/chapter_3`. Only Section 3.6 is slow: about 25 minutes in the full profile
with 8 processes. If it is interrupted, running it again resumes from the partial files. The results do not
depend on the number of processes.

Section 2.5 has two sources for its tables, figures and checked numbers (`ABTEST_SOURCE`): `saved`, the default
of the full profile, reads the four CSV files of the original run in `src/data/chapter_2`, which hold the
numbers printed in the text; `simulation` reads the files written by the notebook itself. `ABTEST_SIMULATE=true`
redoes the simulation (about an hour in the full profile) and compares it with the saved files. The filter of
that simulation is a C core (`src/modules/calculators/native/kf.c`), compiled on first use with the compiler
named in `chapter_2.toml`; the maximum likelihood estimates change with the compiler, so a redone simulation
agrees with the saved files within the margins of the `[comparison]` section, not bit by bit.

## Tests

```bash
.venv/bin/python -m pytest -m "not slow"     # about 2 minutes
.venv/bin/python -m pytest                   # also the Monte Carlo of Section 3.6 in the quick profile
```

The regression tests compare the new classes with the previous package (`dissertacao-agentes/src/abssm`) and
its saved quick-profile outputs: same numbers, tables identical byte by byte, figures identical apart from the
creation date. They are skipped if `dissertacao-agentes/` is not present.

## Output names

File names are in English and carry the number of the figure or table. Labels inside figures and tables stay
in Portuguese because they are printed in the dissertation.

| Previous file | New file |
|---|---|
| `fig_3_1_procedimento.pdf` | `fig_3_1_procedure.pdf` |
| `fig_3_poder_mde.pdf` | `fig_3_2_power_mde.pdf` |
| `fig_3_variancia.pdf` | `fig_3_3_mde_by_sample.pdf` |
| `fig_3_fronteira.pdf` | `fig_3_4_frontier.pdf` |
| `fig_3_5_algoritmo.pdf` | `fig_3_5_algorithm.pdf` |
| `fig_3_grafo_conhecido.pdf` | `fig_3_6_known_graph.pdf` |
| `fig_3_grafo_candidato.pdf` | `fig_3_7_candidate_graph.pdf` |
| `fig_3_restricoes.pdf` | `fig_3_8_constraints.pdf` |
| `fig_3_simulacao.pdf` | `fig_3_9_simulation.pdf` |
| `tab_3_fronteira.tex` | `tab_3_2_frontier.tex` |
| `tab_3_3_erros_padrao_grafo.tex` | `tab_3_3_graph_standard_errors.tex` |
| `tab_3_restricoes_fronteira.tex` | `tab_3_4_constrained_frontier.tex` |
| `tab_3_restricoes_cenarios.tex` | `tab_3_5_constrained_scenarios.tex` |
| `tab_3_simulacao.tex` | `tab_3_6_simulation.tex` |
| `parte3_simulacao.json` | `section_3_6_comparison.json` |
| `parte3_restricoes.json` | `section_3_6_constraints.json` |
| `parte3_previsto.json` | `section_3_6_predicted_power.json` |
| `parte3_resumos.json` | `section_3_6_summaries.json` |
| `parte3_conferencias.json` | `section_<n>_checks.json`, one per section |

Each section also writes `section_<n>_manifest.json`: environment, seeds, replicas, configuration and SHA-256
of every file written.

## Not carried over from the previous package

- The command-line interface (`python -m abssm ...`): the notebooks are the entry points.
- The Markdown run report and the Mermaid call diagram.
- The agent workflow (`dissertacao-agentes/`), which stays where it is and still holds the text (`contexto/`),
  the knowledge base (`kb/`) and the review history (`fluxo/`).

## Adding a chapter

1. Parameters in `src/configs/<chapter>.toml`.
2. Extractors, transformers and validators in `src/modules/<role>/<chapter>/`, each inheriting its base class.
3. One ETL class per section in `src/modules/etl/<chapter>/`, inheriting `SectionETL`.
4. One notebook per section in `notebooks/<chapter>/`, with the same cells as above.

The notebooks find the project root by looking for `pyproject.toml`, so the package does not need to be installed.
