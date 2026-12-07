"""Exact fixture label matching; reports null when a denominator is zero."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

def key(item):
    return (item['path'], item['line'], item['rule_id'])

def evaluate(labels, report):
    expected = [key(item) for item in labels['findings']]
    if len(set(expected)) != len(expected):
        raise ValueError('duplicate expected labels')
    found = Counter(key(item) for item in report['findings'])
    truth = Counter(expected)
    tp = sum((truth & found).values())
    fp = sum(found.values()) - tp
    fn = len(expected) - tp
    return {'labeled_cases': len(labels['cases']), 'tp': tp, 'fp': fp, 'fn': fn,
            'precision': tp / (tp + fp) if tp + fp else None,
            'recall': tp / (tp + fn) if tp + fn else None}

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('labels')
    parser.add_argument('report')
    args = parser.parse_args(argv)
    try:
        labels = json.loads(Path(args.labels).read_text(encoding='utf-8'))
        report = json.loads(Path(args.report).read_text(encoding='utf-8'))
        print(json.dumps(evaluate(labels, report), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'evaluation error: {exc}', file=sys.stderr)
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
