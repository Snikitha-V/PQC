"""Optional user-selected model adapters. Model output is untrusted."""
import json
import shlex
import subprocess
import tempfile
from typing import Protocol

PROMPT_VERSION = 'planning-v1'
MAX_OUTPUT_BYTES = 65536

class ModelError(Exception):
    """Provider failed to return a valid bounded response."""

class ModelProvider(Protocol):
    def suggest(self, request: dict) -> list[str]: ...

class MockProvider:
    def suggest(self, request):
        return ['Review the selected finding and verify dependencies before choosing a migration.']

class CommandProvider:
    def __init__(self, command):
        try:
            self.argv = shlex.split(command)
        except ValueError as exc:
            raise ValueError('invalid model command') from exc
        if not self.argv:
            raise ValueError('model command must not be empty')

    def suggest(self, request):
        try:
            # Temporary files prevent unbounded provider output from accumulating in memory.
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                result = subprocess.run(self.argv, input=json.dumps(request, ensure_ascii=False).encode('utf-8'),
                                        stdout=stdout, stderr=stderr, timeout=30, check=False)
                if result.returncode != 0:
                    raise ModelError('model command failed')
                stdout.seek(0)
                raw = stdout.read(MAX_OUTPUT_BYTES + 1)
            if len(raw) > MAX_OUTPUT_BYTES:
                raise ModelError('model output exceeds limit')
            response = json.loads(raw.decode('utf-8'))
            suggestions = response['suggestions']
            if not isinstance(suggestions, list) or len(suggestions) > 20 or any(not isinstance(s, str) or len(s) > 4000 for s in suggestions):
                raise ValueError('invalid suggestions')
            return suggestions
        except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError, ValueError, KeyError, TypeError) as exc:
            raise ModelError('invalid model response or model unavailable') from exc
