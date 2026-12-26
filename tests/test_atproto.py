"""The atproto notebooks' TypeScript checks, run under Deno with no network permission: each notebook's
shown solutions pass, each likely wrong answer gets its own message, and the checks put the real fetch and
DNS back after. Checks 01's house lines are in test_lesson_files.py."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ATPROTO = ROOT / "atproto"
NB02 = ATPROTO / "02-did-to-document.ipynb"
SOLUTION = re.compile(r"<summary>Solution to exercise (\d+)</summary>\s*```ts\n(.*?)```", re.S)
NPM_IMPORT = re.compile(r'^import \{[^}]*\} from "npm:[^"]+";$', re.M)



def _deno(tmp_path, body: str) -> list[str]:
    if not shutil.which("deno"):
        pytest.skip("Deno isn't installed, so Atproto 2's TypeScript checks were not run (install it to run them)")
    script = tmp_path / "run.ts"
    script.write_text(f'import * as check from "{(ATPROTO / "checks02.ts").as_uri()}";\n'
                      f'import {{ todo }} from "{(ATPROTO / "checks02.ts").as_uri()}";\n' + body)
    # --cached-only: the npm packages come from Deno's cache, never the registry. --allow-env is for the SDK's own
    # start-up; there is no --allow-net, so a check that reached the network would fail.
    out = subprocess.run(["deno", "run", "--quiet", "--no-lock", "--cached-only", "--allow-env", "--allow-read", str(script)],
                         capture_output=True, text=True, timeout=300, env={**os.environ, "NO_COLOR": "1"})
    if out.returncode != 0 and re.search(r"cached-only|not found in cache|isn't cached", out.stderr, re.I):
        pytest.skip("Deno's cache lacks the SDK packages, so Atproto 2's checks were not run: run any cell that imports "
                    "npm:@atproto/identity@0.5.32 and npm:@atproto/crypto@0.4.5 once, online, to fill it")
    assert out.returncode == 0, out.stderr[-2000:]
    return out.stdout.splitlines()


def _cells(path):
    return json.loads(path.read_text())["cells"]


def _solutions(path) -> dict[int, str]:
    text = "\n".join("".join(c["source"]) for c in _cells(path) if c["cell_type"] == "markdown")
    return {int(n): code for n, code in SOLUTION.findall(text)}


def _imports(path) -> str:
    code = "\n".join("".join(c["source"]) for c in _cells(path) if c["cell_type"] == "code")
    return "\n".join(NPM_IMPORT.findall(code)) + "\n"


CALLS = {1: "plcUrl", 2: "fetchDoc", 3: "handleFromDoc", 4: "handleMatches", 5: "signingKey", 6: "keyAlg",
         7: "pdsEndpoint", 8: "identity", 9: "makeDidResolver"}


def test_the_sdk_is_pinned_to_one_version():
    """Exercise 9's check reads inside @atproto/identity 0.5.32's resolver, so the notebook imports exactly that."""
    assert re.findall(r'npm:@atproto/identity@[^"]+', _imports(NB02)) == ["npm:@atproto/identity@0.5.32"]
    assert 'import { DidResolver } from "npm:@atproto/identity@0.5.32";' in (ATPROTO / "checks02.ts").read_text()


def test_every_exercise_has_a_solution():
    assert sorted(_solutions(NB02)) == list(range(1, 10))


def test_the_shown_solutions_pass_offline(tmp_path):
    sols = _solutions(NB02)
    body = _imports(NB02) + "\n".join(sols[n] for n in sorted(sols))
    body += "".join(f"await check.ex{n}({CALLS[n]});\n" for n in sorted(CALLS))
    body += "console.log(typeof Deno.resolveDns, Deno.resolveDns.name, fetch.name);\n"
    out = _deno(tmp_path, body)
    assert out == [f"Exercise {n}: correct." for n in range(1, 10)] + ["function resolveDns fetch"]


# Each likely wrong answer, and the start of the hint it should get. The solutions are in scope.
WRONG = [
    ("ex1", "(did: string) => `https://plc.directory/${did.slice(\"did:plc:\".length)}`",
     "plcUrl(\"did:plc:cbiqaf3je5podxe65mwwbge2\") gave \"https://plc.directory/cbiq"),
    ("ex2", "async (did: string) => await (await fetch(plcUrl(did))).json()",
     'fetchDoc("did:plc:aaaaaaaaaaaaaaaaaaaaaaaa") gave {"message":"DID not registered'),
    ("ex3", "(doc: check.DidDocument) => doc.alsoKnownAs?.[0]?.slice(5)",
     'handleFromDoc(a document with alsoKnownAs ["https://tenesm.us", "at://tenesm.us"]) gave "://tenesm.us"'),
    ("ex3", "(doc: check.DidDocument) => doc.alsoKnownAs?.find((u) => u.startsWith(\"at://\"))",
     "handleFromDoc(tenesm.us's document) gave \"at://tenesm.us\""),
    ("ex3", "(doc: check.DidDocument) => doc.alsoKnownAs?.findLast((u) => u.startsWith(\"at://\"))?.slice(5)",
     'handleFromDoc(a document with alsoKnownAs ["at://tenesm.us", "at://old.example"]) gave "old.example"'),
    ("ex4", "(handle: string, doc: check.DidDocument) => handleFromDoc(doc)?.toLowerCase() === handle",
     "handleMatches(\"Tenesm.US\", tenesm.us's document) gave false"),
    ("ex4", "(handle: string, doc: check.DidDocument) => (doc.alsoKnownAs ?? []).some((u) => u.toLowerCase() === `at://${handle.toLowerCase()}`)",
     'handleMatches("spoof.example", a document with alsoKnownAs ["at://tenesm.us", "at://spoof.example"]) gave true'),
    ("ex4", "(handle: string, doc: check.DidDocument) => handleFromDoc(doc)?.toLowerCase().endsWith(handle.toLowerCase()) ?? false",
     "handleMatches(\"us\", tenesm.us's document) gave true"),
    ("ex4", "(handle: string, doc: check.DidDocument) => handleFromDoc(doc)?.toLowerCase().includes(handle.toLowerCase()) ?? false",
     "handleMatches(\"us\", tenesm.us's document) gave true"),
    ("ex4", "(handle: string, doc: check.DidDocument) => true",
     "handleMatches(\"spoof.example\", atproto.com's document) gave true"),
    ("ex4", "(handle: string, doc: check.DidDocument) => handleFromDoc(doc) === handle",
     'handleMatches("tenesm.us", a document listing "at://Tenesm.US") gave false'),
    ("ex5", "(did: string, doc: check.DidDocument) => doc.verificationMethod?.[0] && `did:key:${doc.verificationMethod[0].publicKeyMultibase}`",
     "signingKey(atproto.com's DID, and its document with #atproto_kem listed first)"),
    ("ex5", "(did: string, doc: check.DidDocument) => { const m = doc.verificationMethod?.find((m) => m.id === `${did}#atproto`); return m && `did:key:${m.publicKeyMultibase}`; }",
     "signingKey(newcombot's DID, and its document with the id written \"#atproto\") gave undefined"),
    ("ex5", "(did: string, doc: check.DidDocument) => doc.verificationMethod?.find((m) => m.id.endsWith(\"#atproto\"))?.publicKeyMultibase",
     "signingKey(atproto.com's DID and document) gave \"zQ3sh"),
    ("ex6", "(did: string, doc: check.DidDocument) => { const m = doc.verificationMethod?.[0]; return m && parseDidKey(`did:key:${m.publicKeyMultibase}`).jwtAlg; }",
     "keyAlg(atproto.com's DID, and its document with #atproto_kem listed first) gave \"ES256\""),
    ("ex6", "(did: string, doc: check.DidDocument) => signingKey(did, doc) ? \"ES256K\" : undefined",
     "keyAlg(atproto.com's DID, and its document with a P-256 key as #atproto) gave \"ES256K\""),
    ("ex7", "(did: string, doc: check.DidDocument) => doc.service?.find((s) => s.type === \"AtprotoPersonalDataServer\")?.serviceEndpoint",
     "pdsEndpoint(tenesm.us's DID, and its document with a #backup_pds service listed first) gave \"https://backup.example\""),
    ("ex7", "(did: string, doc: check.DidDocument) => doc.service?.[0]?.serviceEndpoint",
     "pdsEndpoint(atproto.com's DID, and its document with a labeler listed first) gave \"https://labeler.example\""),
    ("ex7", "(did: string, doc: check.DidDocument) => doc.service?.find((s) => s.id === \"#atproto_pds\" && s.type === \"AtprotoPersonalDataServer\")?.serviceEndpoint",
     "pdsEndpoint(tenesm.us's DID, and its document with the id written \"did:plc:...#atproto_pds\") gave undefined"),
    ("ex7", "(did: string, doc: check.DidDocument) => doc.service?.find((s) => s.id === \"#atproto_pds\" || s.id === `${did}#atproto_pds`)?.serviceEndpoint",
     "pdsEndpoint(newcombot's DID, and its document with the PDS entry's type changed) gave \"https://pds.goldentooth.net\""),
    ("ex8", "async (input: string) => { const h = input.trim().replace(/^@/, \"\").toLowerCase(); const did = await check.resolveHandle(h); if (!did) return undefined; const doc = (await fetchDoc(did))!; return { did, handle: h, signingKey: signingKey(did, doc), pds: pdsEndpoint(did, doc) }; }",
     'identity("spoof.example").handle gave "spoof.example"; expected "handle.invalid".'),
    ("ex8", "async (input: string) => { const did = await check.resolveHandle(input); if (!did) return undefined; const doc = (await fetchDoc(did))!; return { did, handle: handleMatches(input, doc) ? input : \"handle.invalid\", signingKey: signingKey(did, doc), pds: pdsEndpoint(did, doc) }; }",
     'identity("@Tenesm.US").handle gave "handle.invalid"; expected "tenesm.us".'),
    ("ex8", "async (input: string) => { const h = input.trim().replace(/^@/, \"\").toLowerCase(); const did = await check.resolveHandle(h); if (!did) return undefined; const doc = (await fetchDoc(did))!; return { did, handle: handleMatches(h, doc) ? h : \"handle.invalid\", signingKey: signingKey(did, doc), pds: pdsEndpoint(did, doc) }; }",
     'identity("gone.example") threw TypeError'),
    ("ex8", "async (input: string) => { const h = input.replace(/^@/, \"\").toLowerCase(); const did = await check.resolveHandle(h); if (!did) return undefined; const doc = await fetchDoc(did); if (!doc) return undefined; return { did, handle: handleMatches(h, doc) ? h : \"handle.invalid\", signingKey: signingKey(did, doc), pds: pdsEndpoint(did, doc) }; }",
     'identity("  newcombot.pds.goldentooth.net ").handle gave "handle.invalid"'),
    ("ex9", "(fetch: typeof globalThis.fetch) => new DidResolver({})",
     "makeDidResolver(fetch) threw"),
    ("ex9", "(fetch: typeof globalThis.fetch) => new DidResolver({ fetch: (u: string | URL | Request, i?: RequestInit) => fetch(u, i) })",
     "The resolver doesn't use the fetch makeDidResolver was given"),
]


# Hints that must end by teaching, whatever the thrown message said (the SDK's own words aren't pinned).
TEACHES = {
    'identity("gone.example") threw TypeError': "fetchDoc gives undefined, and so should identity.",
    "makeDidResolver(fetch) threw": "give it the fetch makeDidResolver is passed, as { fetch }.",
}


def test_a_resolver_built_beforehand_is_refused_without_the_network(tmp_path):
    """A resolver built once, outside the function, keeps the real fetch: the check refuses it before resolving.
    The script has no --allow-net, so reaching the network would show as a thrown error instead."""
    out = _deno(tmp_path, _imports(NB02) + "const early = new DidResolver({ fetch: globalThis.fetch });\n"
                          "await check.ex9((fetch: typeof globalThis.fetch) => early);\n")
    assert out == ["Exercise 9: not yet. The resolver doesn't use the fetch makeDidResolver was given: build a new "
                   "DidResolver({ fetch }) inside the function, with that fetch, nothing wrapped around it. "
                   "(Nothing was resolved, so nothing reached the network.)"]


def test_each_likely_wrong_answer_gets_its_own_message(tmp_path):
    sols = _solutions(NB02)
    body = _imports(NB02) + "\n".join(sols[n] for n in sorted(sols))
    body += "".join(f"await check.{ex}({fn});\n" for ex, fn, _ in WRONG)
    out = _deno(tmp_path, body)
    assert len(out) == len(WRONG), out
    for line, (ex, _, hint) in zip(out, WRONG):
        assert line.startswith(f"Exercise {ex[2:]}: not yet. {hint}"), line
        if hint in TEACHES:
            assert line.endswith(TEACHES[hint]), line


def test_a_blank_answer_and_a_non_function_get_the_house_lines(tmp_path):
    out = _deno(tmp_path, "await check.ex1((did: string) => todo());\nawait check.ex2(undefined as never);\n")
    assert out == ["Exercise 1: put your answer in place of the todo().", "Exercise 2: pass your function to the check."]


def test_the_pretest_prints_its_answer_and_asks_for_how_sure(tmp_path):
    out = _deno(tmp_path, 'check.pre1("", { sure: undefined });\ncheck.pre1("b");\ncheck.pre1("(B)", { sure: false });\n'
                          'check.pre2("a", { sure: true });\n')
    assert out[0] == "Pretest 1: put one letter, a, b, c, d, and { sure: true } or { sure: false }."
    assert out[1] == "Pretest 1: add { sure: true } or { sure: false }, then run it again."
    assert out[2].startswith("Pretest 1: (b), yes.")
    assert out[3].startswith("Pretest 2: (c), not (a).")
    assert out[4].startswith("You were sure")


def test_pretest_cells_are_handed_over_unrun_and_no_cell_kept_an_error():
    for cell in _cells(NB02):
        src = "".join(cell["source"])
        if cell["cell_type"] != "code":
            continue
        if re.match(r"check\.pre\d", src):
            assert cell["outputs"] == [] and cell["execution_count"] is None, src
        assert not any(o.get("output_type") == "error" for o in cell["outputs"]), src
        if "return todo();" in src:
            assert all("correct." not in "".join(o.get("text", "")) for o in cell["outputs"]), src


def test_the_recorded_documents_hold_only_the_public_fields():
    """A DID document is public, but the fixture keeps to the fields the notebook reads, so nothing else slips in."""
    recorded = json.loads((ATPROTO / "recorded" / "dids02.json").read_text())
    assert recorded["recorded"] == "2026-12-25"
    docs = [a["json"] for a in recorded["https"].values() if a["status"] == 200]
    assert len(docs) == 3
    for doc in docs:
        assert set(doc) == {"@context", "id", "alsoKnownAs", "verificationMethod", "service"}
