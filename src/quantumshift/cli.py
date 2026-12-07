import argparse
import json
import sys
from pathlib import Path
from .discovery import scan
from .report import to_json, to_text
from .planning import build_plan, PlanError, selected_finding
from .context import source_context
from .model import CommandProvider, MockProvider, ModelError, OpenAIProvider, OllamaProvider

def positive_int(value):
    try:
        number = int(value)
        if number > 0:
            return number
    except ValueError:
        pass
    raise argparse.ArgumentTypeError('must be a positive integer')

def main(argv=None):
    parser = argparse.ArgumentParser(prog='quantumshift')
    sub = parser.add_subparsers(dest='command', required=True)
    scan_parser = sub.add_parser('scan', help='scan a local directory without executing its code')
    scan_parser.add_argument('path')
    scan_parser.add_argument('--format', choices=['json', 'text'], default='text')
    scan_parser.add_argument('--max-file-bytes', type=positive_int, default=1048576)
    plan_parser = sub.add_parser('plan', help='create a reviewable plan from one scan finding')
    plan_parser.add_argument('report', help='JSON scan report')
    plan_parser.add_argument('--finding', type=int, required=True, help='zero-based finding index')
    plan_parser.add_argument('--format', choices=['json', 'text'], default='text')
    providers = plan_parser.add_mutually_exclusive_group()
    providers.add_argument('--mock-model', action='store_true', help='use the offline mock')
    providers.add_argument('--model-command', help='user-configured provider executable and arguments')
    providers.add_argument('--openai', action='store_true', help='use the OpenAI Responses API')
    providers.add_argument('--ollama', action='store_true', help='use local Ollama')
    plan_parser.add_argument('--model-name', help='provider model identifier')
    plan_parser.add_argument('--allow-model-data', action='store_true', help='allow selected finding metadata to be sent to the configured command')
    plan_parser.add_argument('--include-evidence', action='store_true', help='include the selected source line in model context')
    plan_parser.add_argument('--source-root', help='opt in to bounded source context from this scanned directory')
    args = parser.parse_args(argv)
    if args.command == 'plan':
        if (args.model_command or args.openai or args.ollama) and (not args.allow_model_data or not args.model_name):
            print('error: model provider requires --allow-model-data and --model-name', file=sys.stderr)
            return 2
        if args.source_root and not (args.model_command or args.mock_model or args.openai or args.ollama):
            print('error: --source-root requires a model', file=sys.stderr)
            return 2
        if args.include_evidence and not (args.model_command or args.mock_model or args.openai or args.ollama):
            print('error: --include-evidence requires a model', file=sys.stderr)
            return 2
        if not (args.model_command or args.openai or args.ollama) and (args.model_name or args.allow_model_data):
            print('error: --model-name and --allow-model-data require a real provider', file=sys.stderr)
            return 2
        try:
            with Path(args.report).open(encoding='utf-8') as file:
                report = json.load(file)
            provider = OllamaProvider(args.model_name) if args.ollama else OpenAIProvider(args.model_name) if args.openai else CommandProvider(args.model_command) if args.model_command else MockProvider() if args.mock_model else None
            excerpt = source_context(args.source_root, selected_finding(report, args.finding)) if args.source_root else None
            plan = build_plan(report, args.finding, provider, 'ollama' if args.ollama else 'openai' if args.openai else 'command' if args.model_command else 'mock' if args.mock_model else None,
                              args.model_name if (args.openai or args.ollama or args.model_command) else 'mock-v1' if args.mock_model else None, args.include_evidence, excerpt)
            sys.stdout.write(to_json(plan) if args.format == 'json' else plan_text(plan))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, PlanError, ValueError):
            print('error: invalid report, finding, or model configuration', file=sys.stderr)
            return 2
        except ModelError as exc:
            print(f'error: {exc}', file=sys.stderr)
            return 3
        return 0
    root = Path(args.path)
    if root.is_symlink() or not root.is_dir():
        print('error: scan path must be an existing non-symlink directory', file=sys.stderr)
        return 2
    try:
        report = scan(root, args.max_file_bytes)
        sys.stdout.write(to_json(report) if args.format == 'json' else to_text(report))
    except Exception:
        print('error: scan could not be completed', file=sys.stderr)
        return 3
    return 0

def plan_text(plan):
    f = plan['facts'][0]
    lines = [f"Finding {plan['finding_index']}: {f['path']}:{f['line']} {f['rule_id']}"]
    for name in ('inferences', 'unknowns', 'compatibility_checks', 'recommended_actions', 'limitations'):
        lines.append(name.replace('_', ' ').title() + ':')
        lines.extend('  - ' + value for value in plan[name])
    if plan['model']:
        lines.append('Model suggestions (unverified):')
        lines.extend('  - ' + value for value in plan['model']['suggestions'])
    return '\n'.join(lines) + '\n'

if __name__ == '__main__':
    sys.exit(main())
