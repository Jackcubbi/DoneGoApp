import importlib.util
import os
import sys

# Delegate entirely to donego_app.py which owns all startup logic and the
# WSGI bridge. This file is kept minimal so cPanel cannot regenerate it
# with the broken `import imp` pattern (Python 3.12 removed imp).
# On the server this file is chmod 444.
_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _dir)

_spec = importlib.util.spec_from_file_location(
    "donego_app", os.path.join(_dir, "donego_app.py")
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

application = _mod.application
