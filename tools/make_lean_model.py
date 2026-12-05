"""Create the exec-lean-v1 note type in Anki (once; safe to rerun).

Run: uv run tools/make_lean_model.py   (Anki open, AnkiConnect installed)
"""

from exec_cards import anki
from lean_cards import FIELDS, LEAN_MODEL

FRONT = "<pre>{{Front}}</pre>"
BACK = ("{{FrontSide}}<hr id=answer><pre>{{Answer}}</pre>{{#Notes}}<div>{{Notes}}</div>{{/Notes}}"
        "{{#Source}}<br><div class='src'>{{Source}}</div>{{/Source}}")


def main() -> None:
    if LEAN_MODEL in anki("modelNames"):
        have = anki("modelFieldNames", modelName=LEAN_MODEL)
        missing = [f for f in FIELDS if f not in have]
        for f in missing:
            anki("modelFieldAdd", modelName=LEAN_MODEL, fieldName=f, index=FIELDS.index(f))
            print(f"added {f}")
        if not missing:
            print(f"{LEAN_MODEL} already exists")
    else:
        css = anki("modelStyling", modelName="exec-python-v1")["css"]
        anki("createModel", modelName=LEAN_MODEL, inOrderFields=FIELDS, css=css,
             cardTemplates=[{"Name": "Lean", "Front": FRONT, "Back": BACK}])
        print(f"created {LEAN_MODEL}")


if __name__ == "__main__":
    main()
