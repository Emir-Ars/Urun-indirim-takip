"""ML testlerinin ortak yapay girdileri. Değişiklik deneyleri kendi kopyasına yazar."""

from contextlib import contextmanager

import pytest

from tests.support.ml import (
    write_evaluation_evidence,
    write_experiment_evidence,
    write_ml_evidence,
    write_model_evidence,
)


@contextmanager
def reduced_bootstrap():
    # Tekrar sayısı kanıt dosyalarına da yazılır. Üretirken ve doğrularken
    # aynı ayarlar gerekir. Varsayılan değerleri test_ml_metrics.py sınar.
    from app.ml.metrics import METRIC_RULES

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(METRIC_RULES, "bootstrap_repeats", 100)
        patch.setitem(METRIC_RULES, "bootstrap_minimum_valid", 90)
        yield


@pytest.fixture(scope="module")
def fast_bootstrap():
    with reduced_bootstrap():
        yield


@pytest.fixture(scope="session")
def split_evidence(tmp_path_factory):
    with reduced_bootstrap():
        return write_ml_evidence(tmp_path_factory.mktemp("split"))


@pytest.fixture(scope="session")
def experiment_evidence(tmp_path_factory, split_evidence):
    with reduced_bootstrap():
        root = tmp_path_factory.mktemp("experiment")
        return write_experiment_evidence(root, split_evidence)


@pytest.fixture(scope="session")
def limited_experiment(tmp_path_factory):
    with reduced_bootstrap():
        root = tmp_path_factory.mktemp("limited")
        return write_experiment_evidence(root, write_ml_evidence(root, count=10))


@pytest.fixture(scope="session")
def model_evidence(tmp_path_factory, experiment_evidence):
    with reduced_bootstrap():
        root = tmp_path_factory.mktemp("model")
        return write_model_evidence(root, experiment_evidence)


@pytest.fixture(scope="session")
def evaluation_evidence(tmp_path_factory, model_evidence):
    with reduced_bootstrap():
        root = tmp_path_factory.mktemp("evaluation")
        return write_evaluation_evidence(root, model_evidence)


@pytest.fixture(scope="session")
def delivery_source(tmp_path_factory):
    # Docker kabulü kanıtları varsayılan tekrar sayısıyla okur.
    from tests.support.delivery import write_source

    return write_source(tmp_path_factory.mktemp("delivery"))
