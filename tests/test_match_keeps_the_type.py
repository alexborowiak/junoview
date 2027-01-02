"""Matching never deletes a heading's type.

MATCH_PROPS includes `style`, and the copy loops treat "undefined on the
model" as "delete on the target". Matching a typed heading against an untyped
model box must therefore not strip `a.style`, or the box would look like a
heading without being one, which the outline, "apply to all headings" and the
standardiser cannot see. A model with no name leaves the target's alone. One
helper serves all three callers.
"""

from __future__ import annotations


def test_the_rule_lives_in_one_helper(out):
    rule = out.split("function matchProp(from,to,p){")[1].split("\n  }")[0]
    assert ("    if(from[p]===undefined){\n"
            "      if(p!=='style') delete to[p];\n"
            "      return;\n"
            "    }") in rule
    assert ("    to[p]=(typeof from[p]==='object'&&from[p])"
            "?deep(from[p]):from[p];") in rule


def test_all_three_loops_use_it(out):
    # Match this slide
    body = out.split("function matchSlide(fromIdx,toIdx){")[1].split("\n  }")[0]
    # locks are spared, and values are kept as the target would keep them
    assert "          matchProp(mas,p2.a,prop);});" in body
    assert "delete p2.a[prop]" not in body
    # Apply to all of this type
    body = out.split("function applyToType(key,src,want,idxs){")[1]
    body = body.split("\n  }")[0]
    # (one locked in place takes the look and stays where it is)
    assert ("if(w2[p]&&!(still&&MATCH_GEOM[p])) matchProp(as,a,p);"
            in body)
    assert "delete a[p]" not in body
    # Copy this look to objects I click
    body = out.split("function matchCopy(from,to,want){")[1].split("\n  }")[0]
    assert "if(want[p]) matchProp(from,to,p);" in body
    assert "delete to[p]" not in body


def test_a_named_model_still_carries_its_name(out):
    """The guard is only for a model without a name: a Heading 2 model
    still makes the target a Heading 2, which is what "Named style" in
    the Apply dialog is for."""
    assert "['style',  'Named style',               'Type',      'text'," in out
    rule = out.split("function matchProp(from,to,p){")[1].split("\n  }")[0]
    assert "if(p!=='style') delete to[p];" in rule
    assert rule.count("delete") == 1
