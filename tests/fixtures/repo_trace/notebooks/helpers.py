"""Helpers the analysis notebook imports (a trace fixture)."""
import numpy as np
from plotkit.shapes import envelope

AMPLITUDE = 2.0


def wave(x):
    """The wave the figure draws."""
    return AMPLITUDE * np.sin(2 * np.pi * x) * envelope(x)


def unused_helper():
    return "never in a trace"
