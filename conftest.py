"""Pytest bootstrap for the validation repo.

Importing the shim here registers the frozen pipeline's ``src/`` on
``sys.path`` before any test is collected, so the frozen unit tests under
``vendor/pipeline/tests`` run *through the shim* rather than relying only on
their own path fix-up.
"""
import pipeline_shim  # noqa: F401  (side effect: puts vendor/pipeline/src on sys.path)
