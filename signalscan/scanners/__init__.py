"""Scanners: one per common way noise comes to look like signal.

Each scanner takes a DataFrame and returns a list of Findings. They are
independent, so you can run one or all of them.
"""
from .variation import scan_group_variation, scan_small_numbers
from .integrity import scan_leakage, scan_missingness
from .comparison import scan_selection, scan_gradient, scan_simpson
from .causal import scan_staggered_adoption, scan_placebos

__all__ = [
    "scan_group_variation", "scan_small_numbers",
    "scan_leakage", "scan_missingness",
    "scan_selection", "scan_gradient", "scan_simpson",
    "scan_staggered_adoption", "scan_placebos",
]
