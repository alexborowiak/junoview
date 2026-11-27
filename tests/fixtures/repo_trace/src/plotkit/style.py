import matplotlib.pyplot as plt

from .shapes import envelope


def styled(x, y):
    """The figure, with the envelope dashed under the wave."""
    fig, ax = plt.subplots()
    ax.plot(x, y)
    ax.plot(x, envelope(x), linestyle="--")
    return fig
