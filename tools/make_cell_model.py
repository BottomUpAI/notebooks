"""Create the exec-cell-v1 note type in Anki (once; safe to rerun).

Run: uv run tools/make_cell_model.py   (Anki open, AnkiConnect installed)
"""

from cell_cards import CELL_FIELDS, CELL_MODEL
from exec_cards import anki

BACK = ("{{FrontSide}}<hr id=answer><pre>{{Solution}}</pre>{{#Notes}}<div>{{Notes}}</div>{{/Notes}}"
        "{{#Source}}<br><div class='src'>{{Source}}</div>{{/Source}}")

if __name__ == "__main__":
    if CELL_MODEL in anki("modelNames"):
        have = anki("modelFieldNames", modelName=CELL_MODEL)
        missing = [f for f in CELL_FIELDS if f not in have]
        for f in missing:
            anki("modelFieldAdd", modelName=CELL_MODEL, fieldName=f, index=CELL_FIELDS.index(f))
            print(f"added {f}")
        if not missing:
            print(f"{CELL_MODEL} already exists")
    else:
        css = anki("modelStyling", modelName="exec-python-v1")["css"]
        anki("createModel", modelName=CELL_MODEL, inOrderFields=CELL_FIELDS, css=css,
             cardTemplates=[{"Name": "Cell", "Front": "{{Front}}", "Back": BACK}])
        print(f"created {CELL_MODEL}")
