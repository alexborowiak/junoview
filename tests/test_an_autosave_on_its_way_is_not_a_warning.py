"""An autosave on its way is not a warning.

After every edit the save readout reads "unsaved -- saving..." until the
autosave timer fires. That state needs nothing from the user, so it is drawn
in the chrome's quiet ink, not the warning colour. The warning colour is
kept for states that do need attention: autosave off, a file waiting on a
click, a full browser. The countdown button is unchanged.

Driven: a fresh auto-built deck reads "unsaved -- saving..." with
`deck-status draft pending`.
"""

from __future__ import annotations


def test_the_pending_state_is_marked(out):
    assert ("    if(source==='draft'&&auto&&deckEdited()) "
            "el.classList.add('pending');") in out
    # after the className assignment, which would wipe it
    fn = out.split("  function statusSay(){")[1].split("\n  }\n")[0]
    assert fn.index("el.className='deck-status '+source;") \
        < fn.index("el.classList.add('pending');")


def test_it_reads_quietly_and_the_warning_stays_for_the_rest(out):
    assert (".deck-status.draft.pending{background:var(--surface-active);\n"
            "  color:var(--chrome-ink-2);}") in out
    assert ".deck-status.draft{background:color-mix(in srgb,var(--warning)" \
        in out
