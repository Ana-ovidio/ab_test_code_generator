"""Shared fixtures. The regression tests compare the new classes with the previous package (abssm), kept in
dissertacao-agentes/; they are skipped if that folder is not present."""
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PREVIOUS_REPOSITORY = PROJECT_ROOT / "dissertacao-agentes"
sys.path.insert(0, str(PROJECT_ROOT))


def leaves(value):
    """Flatten nested dicts, lists and tuples into the sequence of their non-text leaves, in order.

    Keys and text values are ignored, so two results with the same structure and numbers compare equal even
    when their keys and labels are written in different languages.
    """
    if isinstance(value, dict):
        return [leaf for item in value.values() for leaf in leaves(item)]
    if isinstance(value, (list, tuple)):
        return [leaf for item in value for leaf in leaves(item)]
    if isinstance(value, str):
        return []
    if hasattr(value, "tolist"):
        return leaves(value.tolist())
    return [value]


@pytest.fixture(scope="session")
def previous():
    """The previous package, imported from dissertacao-agentes/src."""
    source = PREVIOUS_REPOSITORY / "src"
    if not source.exists():
        pytest.skip("previous repository (dissertacao-agentes) not present")
    sys.path.insert(0, str(source))
    import abssm  # noqa: F401
    return abssm


@pytest.fixture(scope="session")
def quick_parameters():
    from src.modules.extractors.chapter_3.planning_parameters import PlanningParametersExtractor
    return PlanningParametersExtractor().extract(profile="quick")


@pytest.fixture(scope="session")
def previous_quick_parameters(previous):
    from abssm.parte3.parametros import carrega_parametros
    return carrega_parametros("rapido")


@pytest.fixture(scope="session")
def planning(quick_parameters):
    from src.modules.transformers.chapter_3.formula_plan import FormulaPlanTransformer
    return FormulaPlanTransformer().process_data(quick_parameters)


PREVIOUS_QUICK_RESULTS = PREVIOUS_REPOSITORY / "resultados" / "rapido"


def read_json(path):
    import json
    with open(path, encoding="utf-8") as file:
        return json.load(file)


@pytest.fixture(scope="session")
def previous_quick_results():
    """Folder with the quick-profile outputs of the previous package (results, tables and figures)."""
    if not PREVIOUS_QUICK_RESULTS.exists():
        pytest.skip("quick-profile results of the previous repository not present")
    return PREVIOUS_QUICK_RESULTS


@pytest.fixture(scope="session")
def deterministic_outputs(tmp_path_factory):
    """Runs every pipeline without Monte Carlo in the quick profile; returns (output root, {class name: etl})."""
    import matplotlib
    matplotlib.use("Agg")
    from src.modules.etl.chapter_3.appendix_b1 import ContrastAndPeriodMeanETL
    from src.modules.etl.chapter_3.known_graph_sizing import KnownGraphSizingETL
    from src.modules.etl.chapter_3.optimization_problem import OptimizationProblemETL
    from src.modules.etl.chapter_3.power_and_mde import PowerAndMdeETL
    from src.modules.etl.chapter_3.procedure_overview import ProcedureOverviewETL
    from src.modules.etl.chapter_3.state_space_power import StateSpacePowerETL
    from src.modules.etl.chapter_3.unknown_graph_sizing import UnknownGraphSizingETL
    root = tmp_path_factory.mktemp("deterministic")
    pipelines = {}
    for cls in (ProcedureOverviewETL, PowerAndMdeETL, StateSpacePowerETL, OptimizationProblemETL,
                KnownGraphSizingETL, UnknownGraphSizingETL, ContrastAndPeriodMeanETL):
        etl = cls(profile="quick", output_root=root)
        etl.run()
        pipelines[cls.__name__] = etl
    return root, pipelines


@pytest.fixture(scope="session")
def simulation_outputs(tmp_path_factory):
    """Runs the simulation study of Section 3.6 in the quick profile (Monte Carlo); returns (root, etl)."""
    import os

    import matplotlib
    matplotlib.use("Agg")
    from src.modules.etl.chapter_3.simulation_study import SimulationStudyETL
    root = tmp_path_factory.mktemp("simulation")
    etl = SimulationStudyETL(profile="quick", output_root=root)
    etl.run(n_processes=os.cpu_count() or 1)
    return root, etl
