"""Tools layer exposing system capabilities to ASTRA."""

from data import setup as _data_setup  # Ensure workspace/log directories exist

__all__ = ["_data_setup"]
