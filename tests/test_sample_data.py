import pandas as pd

from expense_tracker.import_export import Import
from expense_tracker.main import _generate_sample_dataset_csv


def test_every_sample_row_is_accepted(fresh_db, tmp_path):
    file = tmp_path / "sample.csv"
    _generate_sample_dataset_csv(file)
    importer = Import(fresh_db)
    importer.from_csv(str(file))
    assert importer.last_result.skipped == 0
    assert importer.last_result.imported == len(pd.read_csv(file))
