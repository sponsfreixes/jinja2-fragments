
Installation
============

Standard Installation
=====================

You can install ``jinja2-fragments`` from PyPI:

.. code-block:: bash

    pip install jinja2-fragments

That's it! It's a pure Python package that only requires ``jinja2`` as a dependency.

Development Installation
========================

If you're planning to contribute to the project, you can install the package with development dependencies:

.. code-block:: bash

    pip install -e . --group dev

Testing Installation
====================

To run tests, install the package with all testing dependencies (or use a granular group such as ``test-core`` or ``test-flask``):

.. code-block:: bash

    pip install -e . --group tests

And then run the test suite with:

.. code-block:: bash

    pytest

To run ``core`` and per-framework test sessions across all supported Python versions (3.11–3.15) with Nox:

.. code-block:: bash

    nox
    # Or without installing Nox:
    uvx nox
    # Or target a single Python version / session:
    nox -p 3.15
    nox -s flask-3.15 -- -k test_signals

Requirements
============

- Python 3.11+
- Jinja2

This package is designed to be lightweight with minimal dependencies.

