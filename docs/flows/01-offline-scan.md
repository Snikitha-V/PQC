# Offline scan workflow

User selects an authorized local directory → CLI validates options and root → traversal excludes configured directories and symlinks → Python AST rules generate findings → report sorts evidence and warnings → JSON or text is written to stdout. Bad files are skipped with warnings; invalid roots return 2. This is syntax-limited evidence, not a safety verdict. See PRD section 10.
