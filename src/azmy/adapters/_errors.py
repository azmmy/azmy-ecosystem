"""Shared adapter exceptions for optional backbone bindings."""


class AdapterUnavailableError(RuntimeError):
    """Raised when strict mode is enabled and backbone_real is unavailable."""
