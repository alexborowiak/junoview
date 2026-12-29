"""The whole renderer, pinned by the bytes it produces.

Every other test checks one behaviour. This one checks that rendering the
example notebook produces *exactly* the page it produced before -- which is what
caught the one real bug in the split from a single module into this package
(`dir(__builtins__)` returns the builtins module's names in ``__main__`` but
dict methods inside an imported module, so syntax highlighting silently started
marking ``.update`` as a builtin and stopped marking ``print``).

When you change the output on purpose, update ``EXPECTED_MD5`` in the same
commit and say in the message what changed and why. Run this to get the new
value::

    pytest tests/test_characterization.py -q
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from junoview.notebook.loader import load_doc
from junoview.render.page import render_page

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" \
    / "example_climate_analysis.ipynb"

# md5 of the rendered page as a string.
#
# Hashed in memory rather than after writing to disk: writing the file
# translates line endings on Windows, so its bytes, and its hash, differ by
# platform while the render itself does not.
#
# If this is the only test that fails, the page's bytes changed without a
# behaviour test noticing. When the change is deliberate, update both
# values and say in the commit message what moved them.
EXPECTED_MD5 = "d1932cd267752ab939a75ba8c57c4489"
EXPECTED_BYTES = 17_727_468


def _render_example() -> str:
    """Render exactly as ``junoview NOTEBOOK.ipynb`` does."""
    doc = load_doc(EXAMPLE)
    doc.source_name = "example_climate_analysis"
    return render_page([doc])


@pytest.mark.skipif(not EXAMPLE.exists(),
                    reason="example notebook not in this checkout")
def test_example_notebook_renders_byte_for_byte_as_before():
    html = _render_example()
    digest = hashlib.md5(html.encode("utf-8")).hexdigest()
    assert digest == EXPECTED_MD5, (
        f"rendered output changed: {len(html)} bytes, md5 {digest} "
        f"(expected {EXPECTED_BYTES} bytes, md5 {EXPECTED_MD5}). "
        "If you meant to change the output, update EXPECTED_MD5 and "
        "EXPECTED_BYTES in this file and explain the change in your commit."
    )


@pytest.mark.skipif(not EXAMPLE.exists(),
                    reason="example notebook not in this checkout")
def test_rendering_is_deterministic():
    """Two renders in one process must agree.

    Guards against anything order-dependent leaking into the page -- a set
    iterated directly, a dict keyed on object identity, a cached asset mutated
    in place.
    """
    assert _render_example() == _render_example()


def test_every_asset_loader_returns_something():
    """Every named loader resolves and is non-empty.

    This does not test the installed package: pyproject's ``pythonpath =
    ["src", ...]`` puts the checkout ahead of any installed copy, so the
    loaders resolve off disk. Packaging itself is tests/test_packaging.py,
    which compares the declared package-data patterns against the files on
    disk.
    """
    from junoview import assets

    loaders = {
        "core.css": assets.core_css, "app.css": assets.app_css,
        "deck.css": assets.deck_css, "app.js": assets.app_js,
        "deck.js": assets.deck_js, "pptx.js": assets.pptx_js,
        "saved-file.js": assets.saved_file_js,
        "page.html": assets.page_template,
        "shell.html": assets.shell_template, "deck.html": assets.deck_html,
        "help.html": assets.help_html, "mathjax.html": assets.mathjax_html,
        "web-loader.html": assets.web_loader, "sw.js": assets.sw_js,
    }
    for name, load in loaders.items():
        assert load().strip(), f"asset {name} is empty or missing"


def test_page_template_placeholders_match_what_render_page_supplies():
    """The template and its caller must agree on every named placeholder.

    A stray ``{`` in the HTML, or a renamed keyword in ``render_page``, raises
    KeyError/IndexError only at render time -- and only for the code path that
    happens to be exercised. Checking the field set directly is cheaper.
    """
    import string

    from junoview import assets

    supplied = {
        "title", "shells", "css", "app_css", "js", "mathjax", "deck_shell",
        "app_data", "deck_css", "deck_js", "pptx_js", "repo", "kofi",
        "help_html", "logo", "favicon", "head_extra", "icons_js",
        "saved_file_js",    # what a saved file runs, as inert text
        "build",            # the version on Home (app and web only)
        # the pictures on Home's doors
        "door_folder", "door_pres", "door_log", "door_star", "door_notes",
        "door_nb",
        # the first layout, painted as app.js will arrange it (page.py
        # _first_layout), and the web build sent as its welcome screen
        "html_attrs", "body_attrs", "bar_hidden",
        # ...and the web build sent as its welcome screen (load-static #11)
        "welcome_hidden", "web_hidden", "welcome_reveal",
        # the site's wordmark and version, on the app's Home too
        "home_hidden",
        # the saved colour scheme, applied before the first paint
        "scheme_boot",
        # junoview.com's feature trail (web build only, home_trail)
        "welcome_more",
        # Help's Report a problem (app and web only, _report_link)
        "report",
    }
    required = {name for _, name, _, _
                in string.Formatter().parse(assets.page_template())
                if name}
    # Only the missing direction is fatal -- a placeholder the template needs
    # and nobody supplies is a KeyError at render time. A supplied name the
    # template ignores is merely dead weight (`repo` currently is).
    assert not required - supplied, (
        f"page.html uses {sorted(required - supplied)}, which render_page "
        "does not pass; rendering would raise KeyError"
    )
