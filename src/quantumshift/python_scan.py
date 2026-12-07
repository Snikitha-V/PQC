"""Conservative syntax-only detection. Never evaluates scanned source."""
import ast
from .rules import RULES

PREFIX = 'cryptography.hazmat.primitives.asymmetric'

class Scanner(ast.NodeVisitor):
    def __init__(self, path, source):
        self.path, self.lines = path, source.splitlines()
        self.imports = {}
        self.scopes = [{}]
        self.findings = []

    def resolve(self, node):
        if isinstance(node, ast.Name):
            return self.imports.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return self.resolve(node.value) + '.' + node.attr
        return ''

    def visit_Import(self, node):
        for item in node.names:
            if item.asname:
                self.imports[item.asname] = item.name
            else:
                self.imports[item.name.split('.')[0]] = item.name.split('.')[0]

    def visit_ImportFrom(self, node):
        if node.level == 0 and node.module:
            for item in node.names:
                self.imports[item.asname or item.name] = node.module + '.' + item.name

    def key_type(self, call):
        if not isinstance(call, ast.Call):
            return None
        name = self.resolve(call.func)
        if name == PREFIX + '.rsa.generate_private_key':
            return 'rsa_private'
        if name == PREFIX + '.x25519.X25519PrivateKey.generate':
            return 'x25519_private'
        if isinstance(call.func, ast.Attribute) and call.func.attr == 'public_key' and isinstance(call.func.value, ast.Name):
            if self.scopes[-1].get(call.func.value.id) == 'rsa_private':
                return 'rsa_public'
        return None

    def visit_Call(self, node):
        typ = self.key_type(node)
        rule = {'rsa_private': 'PY-RSA-KEYGEN', 'x25519_private': 'PY-X25519-KEYGEN'}.get(typ)
        if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            owner = self.scopes[-1].get(node.func.value.id)
            rule = {('rsa_private', 'sign'): 'PY-RSA-SIGN', ('rsa_private', 'decrypt'): 'PY-RSA-DECRYPT',
                    ('rsa_public', 'verify'): 'PY-RSA-VERIFY', ('rsa_public', 'encrypt'): 'PY-RSA-ENCRYPT',
                    ('x25519_private', 'exchange'): 'PY-X25519-EXCHANGE'}.get((owner, node.func.attr), rule)
        if rule:
            algorithm, operation = RULES[rule]
            prefix = self.lines[node.lineno - 1].encode('utf-8')[:node.col_offset].decode('utf-8')
            self.findings.append(dict(path=self.path, line=node.lineno, column=len(prefix) + 1,
                rule_id=rule, algorithm=algorithm, operation=operation, confidence='high',
                evidence=self.lines[node.lineno - 1].strip()[:200], context=None))
        self.generic_visit(node)

    def visit_Assign(self, node):
        self.visit(node.value)
        typ = self.key_type(node.value)
        for target in node.targets:
            for child in ast.walk(target):
                if isinstance(child, ast.Name):
                    self.scopes[-1].pop(child.id, None)
                    self.imports.pop(child.id, None)
            if isinstance(target, ast.Name) and typ:
                self.scopes[-1][target.id] = typ

    def visit_AnnAssign(self, node):
        if node.value:
            self.visit(node.value)
        typ = self.key_type(node.value)
        if isinstance(node.target, ast.Name):
            self.scopes[-1].pop(node.target.id, None)
            self.imports.pop(node.target.id, None)
            if typ:
                self.scopes[-1][node.target.id] = typ

    def visit_AugAssign(self, node):
        self.visit(node.value)
        if isinstance(node.target, ast.Name):
            self.scopes[-1].pop(node.target.id, None)
            self.imports.pop(node.target.id, None)

    def visit_Delete(self, node):
        for target in node.targets:
            for child in ast.walk(target):
                if isinstance(child, ast.Name):
                    self.scopes[-1].pop(child.id, None)
                    self.imports.pop(child.id, None)

    def visit_FunctionDef(self, node):
        saved_imports = self.imports
        self.imports = self.imports.copy()
        for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            self.imports.pop(arg.arg, None)
        for arg in (node.args.vararg, node.args.kwarg):
            if arg:
                self.imports.pop(arg.arg, None)
        self.scopes.append({})
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()
        self.imports = saved_imports
    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        saved_imports = self.imports
        self.imports = self.imports.copy()
        self.scopes.append({})
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()
        self.imports = saved_imports

def scan_python(path, source):
    tree = ast.parse(source, filename=path)
    scanner = Scanner(path, source)
    scanner.visit(tree)
    return scanner.findings
