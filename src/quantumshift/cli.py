import argparse
import sys
from pathlib import Path
from .discovery import scan
from .report import to_json, to_text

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
    args = parser.parse_args(argv)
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

if __name__ == '__main__':
    sys.exit(main())
