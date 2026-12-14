from __future__ import annotations

import nox

nox.needs_version = ">=2025.2.9"
nox.options.default_venv_backend = "uv|virtualenv"
nox.options.sessions = [
    "core",
    "flask",
    "quart",
    "starlette",
    "fastapi",
    "sanic",
    "litestar",
]

PYPROJECT = nox.project.load_toml("pyproject.toml")
PYTHON_VERSIONS = nox.project.python_versions(PYPROJECT)


def _run_pytest(session: nox.Session, group: str, test_file: str) -> None:
    session.install(".", *nox.project.dependency_groups(PYPROJECT, group))
    session.run("pytest", test_file, *session.posargs)


@nox.session(python=PYTHON_VERSIONS)
def core(session: nox.Session) -> None:
    """Run core Jinja2 block rendering tests without framework dependencies."""
    _run_pytest(session, "test-core", "tests/test_render_block.py")


@nox.session(python=PYTHON_VERSIONS)
def flask(session: nox.Session) -> None:
    """Run Flask integration tests."""
    _run_pytest(session, "test-flask", "tests/test_flask.py")


@nox.session(python=PYTHON_VERSIONS)
def quart(session: nox.Session) -> None:
    """Run Quart integration tests."""
    _run_pytest(session, "test-quart", "tests/test_quart.py")


@nox.session(python=PYTHON_VERSIONS)
def starlette(session: nox.Session) -> None:
    """Run Starlette integration tests."""
    _run_pytest(session, "test-starlette", "tests/test_starlette.py")


@nox.session(python=PYTHON_VERSIONS)
def fastapi(session: nox.Session) -> None:
    """Run FastAPI integration tests."""
    _run_pytest(session, "test-fastapi", "tests/test_fastapi.py")


@nox.session(python=PYTHON_VERSIONS)
def sanic(session: nox.Session) -> None:
    """Run Sanic integration tests."""
    _run_pytest(session, "test-sanic", "tests/test_sanic.py")


@nox.session(python=PYTHON_VERSIONS)
def litestar(session: nox.Session) -> None:
    """Run Litestar integration tests."""
    _run_pytest(session, "test-litestar", "tests/test_litestar.py")
