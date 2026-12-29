"""Load eDB modules in the regression tests with nothing but pytest installed.

``edb.core`` (the storage engine) is missing from the repository (issue #176),
and CI does not install eDB's packages (FastAPI, pydantic, bcrypt, ...). Inside
``edb_modules()`` both are replaced by small stand-ins, just enough to import a
module and call its functions directly. With ``real_packages=True`` only
``edb.core`` is replaced, for tests that need the real framework.

``sys.modules`` is put back on exit, so nothing leaks into other tests.
"""

import contextlib
import importlib
import sqlite3
import sys
import threading
import types
from pathlib import Path

EDB_ROOT = Path(__file__).resolve().parents[2] / "desktop-apps" / "edb"
EDB_SRC = EDB_ROOT / "src"


class SqliteEngine:
    """The calls eDB makes on ``edb.core.engine.StorageEngine``."""

    def __init__(self, path=":memory:"):
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row

    def execute(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params)

    def commit(self):
        with self._lock:
            self._conn.commit()

    def fetchone(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def fetchall(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def close(self):
        self._conn.close()


class Database:
    def __init__(self, path=":memory:"):
        self.path = path
        self.engine = SqliteEngine(path)

    def close(self):
        self.engine.close()


class HTTPException(Exception):
    def __init__(self, status_code, detail=None, headers=None):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class _Router:
    """Records what is registered; route decorators return the function."""

    def __init__(self, **kwargs):
        self.options = kwargs
        self.state = types.SimpleNamespace()
        self.middleware = []
        self.routers = []

    def add_middleware(self, cls, **kwargs):
        self.middleware.append(cls)

    def include_router(self, router, prefix="", **kwargs):
        self.routers.append(prefix)

    def _route(self, *args, **kwargs):
        return lambda function: function

    get = post = put = delete = _route


class _Status:
    def __getattr__(self, name):  # HTTP_404_NOT_FOUND -> 404
        return int(name.split("_")[1])


class _Model:
    """Keyword arguments become attributes; missing ones use the class default."""

    def __init__(self, **values):
        for cls in reversed(type(self).__mro__):
            for name in vars(cls).get("__annotations__", {}):
                setattr(self, name, getattr(type(self), name, None))
        for name, value in values.items():
            setattr(self, name, value)


class _Anything:
    def __init__(self, *args, **kwargs):
        pass


def _field(default=None, default_factory=None, **kwargs):
    return default_factory() if default_factory else default


CORE = {
    "edb.core": {"__path__": []},
    "edb.core.engine": {"StorageEngine": SqliteEngine},
    "edb.core.database": {"Database": Database},
    "edb.core.models": {"ColumnDefinition": _Model, "TableSchema": _Model},
}

PACKAGES = {
    "fastapi": {
        "__path__": [],
        "APIRouter": _Router,
        "Depends": lambda dependency=None: dependency,
        "FastAPI": _Router,
        "HTTPException": HTTPException,
        "Request": _Anything,
        "Response": _Anything,
        "status": _Status(),
    },
    "fastapi.middleware": {"__path__": []},
    "fastapi.middleware.cors": {"CORSMiddleware": type("CORSMiddleware", (), {})},
    "fastapi.security": {
        "HTTPAuthorizationCredentials": _Anything,
        "HTTPBearer": _Anything,
    },
    "starlette": {"__path__": []},
    "starlette.middleware": {"__path__": []},
    "starlette.middleware.base": {
        "BaseHTTPMiddleware": _Anything,
        "RequestResponseEndpoint": _Anything,
    },
    "starlette.responses": {"JSONResponse": _Anything},
    "pydantic": {"BaseModel": _Model, "Field": _field},
    "pydantic_settings": {"BaseSettings": _Model},
    "bcrypt": {
        "gensalt": lambda: b"",
        "hashpw": lambda password, salt: b"hashed:" + password,
        "checkpw": lambda password, hashed: hashed == b"hashed:" + password,
    },
    "jwt": {},
    "cryptography": {"__path__": []},
    "cryptography.hazmat": {"__path__": []},
    "cryptography.hazmat.primitives": {"__path__": [], "hashes": None},
    "cryptography.hazmat.primitives.ciphers": {"__path__": []},
    "cryptography.hazmat.primitives.ciphers.aead": {"AESGCM": _Anything},
    "cryptography.hazmat.primitives.kdf": {"__path__": []},
    "cryptography.hazmat.primitives.kdf.pbkdf2": {"PBKDF2HMAC": _Anything},
}


def _is_edb(name):
    return name == "edb" or name.startswith("edb.")


@contextlib.contextmanager
def edb_modules(real_packages=False):
    """Yield a function that imports an eDB module by its dotted name."""
    fakes = dict(CORE) if real_packages else {**CORE, **PACKAGES}
    saved = {n: m for n, m in sys.modules.items() if _is_edb(n) or n in fakes}
    for name in saved:
        del sys.modules[name]
    for name, attributes in fakes.items():
        module = types.ModuleType(name)
        vars(module).update(attributes)
        sys.modules[name] = module
    sys.path.insert(0, str(EDB_SRC))
    try:
        yield importlib.import_module
    finally:
        sys.path.remove(str(EDB_SRC))
        for name in [n for n in sys.modules if _is_edb(n) or n in fakes]:
            del sys.modules[name]
        sys.modules.update(saved)
