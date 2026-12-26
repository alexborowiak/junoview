"""Buttons that shared a name no longer share it.

- Table's four buttons say Add row, Remove row, Add column, Remove column,
  and the column-types button beside them says Column types, not "Columns".
- Arrange's "Left / Right" (rotate a group) is told apart from Paragraph's
  "Left / Right" (align): Rotate left / right. Its "Row / Grid" are In a row
  / In a grid, apart from the table's Row.
- Home's star makes a version the master: Promote, and Main version on
  the master.
- Object's History tile opens this object's history, apart from Home's
  History of the deck: Object history.
- A text box's colour buttons read Text colour and Box colour (a shape's say
  Border colour / Fill colour).
- The figure-part pills read Figure, Code and Split in two, in sans with
  icons.
- The Source cell shows the file's name first, its folder quieter beneath,
  rather than eliding a path in the middle and cutting it at 170px. The whole
  path stays on hover and the cell stays the first thing on the tab.
"""

from __future__ import annotations


def test_the_table_buttons_say_their_verb(out):
    for bid, words in (("fmt-tbl-rowplus", "Add row"),
                       ("fmt-tbl-rowminus", "Remove row"),
                       ("fmt-tbl-colplus", "Add column"),
                       ("fmt-tbl-colminus", "Remove column")):
        btn = out.split(f'id="{bid}"')[1].split("</button>")[0]
        assert btn.rstrip().endswith(words), bid
    assert out.split('id="fmt-table"')[1].split("</button>")[0] \
        .rstrip().endswith("Column types")


def test_rotate_and_arrange_say_what_they_do(out):
    for bid, words in (("fmt-rotl", "Rotate left"),
                       ("fmt-rotr", "Rotate right"),
                       ("fmt-arline", "In a row"),
                       ("fmt-argrid", "In a grid")):
        btn = out.split(f'id="{bid}"')[1].split("</button>")[0]
        assert btn.rstrip().endswith(words), bid


def test_main_object_history_and_the_colour_doors(out):
    assert "var stLab=bic('star')+' '+(isA?'Promote':'Main version');" \
        in out
    assert "<span>Object history</span></button>" in out
    # style, not colour: the buttons hold opacity, a highlight and a border
    # as well as colours
    assert "((isText||kind==='cell')?'Text colour ▾'" in out
    assert "((kind==='rect')?'Fill colour ▾':'Box colour ▾')" in out


def test_the_part_pills_are_words_and_icons(out):
    fn = out.split("  function buildPartChooser(s,ai){")[1].split("\n  }\n")[0]
    assert "var PART_IC={figure:'plots',code:'code',output:'output'};" in fn
    assert "+esc(fp.charAt(0).toUpperCase()+fp.slice(1));" in fn
    assert "sp.innerHTML=bic('outline')+' Split in two';" in fn
    assert "#fmt-parts .cellpartbtn{font-family:var(--sans);font-size:12px;" \
        in out


def test_the_source_cell_leads_with_the_file_name(out):
    assert "pth.innerHTML='<span>From</span><span><b></b><i></i></span>';" \
        in out
    assert "pth.querySelector('b').textContent=fbase;" in out
    assert "pth.title='From '+from+(none?': '+none:'');" in out
    assert ".fmt-path i{display:block;max-width:170px;" in out
