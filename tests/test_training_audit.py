import importlib.util
from pathlib import Path

def load_script(name):
    path = Path(__file__).parent.parent / 'scripts' / (name+'.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_audit_counts_truncation_and_missing_targets():
    module = load_script('audit_training_data')
    class Dataset:
        values = [([1, 2, 3, 4], 2), ([1]*10, 8), ([1]*10, 4)]
        def __len__(self): return len(self.values)
        def __getitem__(self, index): return self.values[index]
        def process(self, row): return row
    result = module.audit(Dataset(), 6)
    assert result == {'examples':3, 'max_sequence_length':6, 'truncated':2,
                      'no_retained_completion_tokens':1, 'retained_completion_tokens':4}

def test_selection_by_commit_or_all():
    module = load_script('evaluate_real_changes')
    records = [{'sha':'a'}, {'sha':'a'}, {'sha':'b'}, {'sha':'a'}]
    assert module.select_indices(records, 'all', 3) == [0,1,2]
    assert module.select_indices(records, 'per-commit', 10) == [0,2]
