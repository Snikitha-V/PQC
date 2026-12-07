EXCLUSIONS = ['.git', '.venv', 'venv', 'node_modules', '__pycache__', 'build', 'dist']
RULES = {
    'PY-RSA-KEYGEN': ('RSA', 'key_generation'),
    'PY-X25519-KEYGEN': ('X25519', 'key_generation'),
    'PY-RSA-SIGN': ('RSA', 'sign'),
    'PY-RSA-DECRYPT': ('RSA', 'decrypt'),
    'PY-RSA-VERIFY': ('RSA', 'verify'),
    'PY-RSA-ENCRYPT': ('RSA', 'encrypt'),
    'PY-X25519-EXCHANGE': ('X25519', 'key_exchange'),
}
