"""The base classes of src/utils: contracts of the ETL steps and of the validation report."""
import pytest

from src.utils.base_etl import BaseETL
from src.utils.base_extractor import BaseExtractor
from src.utils.base_loader import BaseLoader
from src.utils.base_transformer import BaseTransformer
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport
from src.utils.paths import SRC_DIR, OutputPaths
from src.utils.seeds import SeedFactory


@pytest.mark.parametrize("base", [BaseETL, BaseExtractor, BaseTransformer, BaseValidator, BaseLoader])
def test_base_classes_are_abstract(base):
    with pytest.raises(TypeError):
        base()


def test_etl_run_calls_the_four_steps_in_order():
    calls = []

    class Pipeline(BaseETL):
        def extract(self):
            calls.append("extract")

        def transform(self, factor=1):
            calls.append("transform")
            return 21 * factor

        def validate(self, data):
            calls.append("validate")

        def load(self, data):
            calls.append("load")

    assert Pipeline().run(factor=2) == 42
    assert calls == ["extract", "transform", "validate", "load"]


def check(identifier, passed):
    return CheckResult(id=identifier, description="", reference="", computed=1, expected=1, passed=passed,
                       criterion="")


def test_validation_report_counts_failed_and_compared():
    report = ValidationReport(name="a", checks=[check("x", True), check("y", None)])
    assert report.is_valid and report.failed == [] and report.compared == 1
    report.extend(ValidationReport(name="b", checks=[check("z", False)]))
    assert not report.is_valid and report.failed == ["z"]
    with pytest.raises(Exception):
        report.raise_if_failed()


def test_quick_profile_never_writes_where_the_full_profile_does():
    full, quick = OutputPaths.for_profile("full", "chapter_3"), OutputPaths.for_profile("quick", "chapter_3")
    assert full.results == SRC_DIR / "results" / "chapter_3"
    assert quick.results == SRC_DIR / "results" / "quick" / "chapter_3"
    assert {full.results, full.figures, full.tables}.isdisjoint({quick.results, quick.figures, quick.tables})


def test_replica_seeds_do_not_depend_on_how_many_are_asked():
    import numpy as np
    first = SeedFactory.replica_seeds(np.random.SeedSequence(7), 5)
    second = SeedFactory.replica_seeds(np.random.SeedSequence(7), 9)
    assert list(first) == list(second[:5])
