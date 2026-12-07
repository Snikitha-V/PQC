import json

def to_json(report):
    return json.dumps(report, ensure_ascii=False, indent=2) + '\n'

def to_text(report):
    lines = [f"{f['path']}:{f['line']}:{f['column']} {f['rule_id']} {f['operation']}: {f['evidence']}" for f in report['findings']]
    if not lines:
        lines.append('No findings.')
    for warning in report['warnings']:
        lines.append(f"Warning: {warning['path']}: {warning['code']}")
    c = report['coverage']
    lines.append(f"Coverage: {c['parsed_python_files']} parsed, {c['skipped_python_files']} skipped, {c['eligible_python_files']} eligible Python files.")
    lines.append('Limited coverage: Python syntax-only; no cross-function dataflow. No findings do not imply security.')
    return '\n'.join(lines) + '\n'
