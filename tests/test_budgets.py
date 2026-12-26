from expense_tracker.budget_manager import BudgetManager


def test_a_damaged_file_is_kept(tmp_path):
    BudgetManager(str(tmp_path)).set_category_budget("Food", 500)
    assert BudgetManager(str(tmp_path)).get_all_budgets()["Food"]["amount"] == 500
    (tmp_path / "budgets.json").write_text('{"Food": {"amo')
    BudgetManager(str(tmp_path)).set_category_budget("Other", 5)
    assert (tmp_path / "budgets.damaged.json").read_text() == '{"Food": {"amo'
    assert list(BudgetManager(str(tmp_path)).get_all_budgets()) == ["Other"]
