// Checks for Atproto 2: DID to document. Each exN prints one line, the same lines every house check prints
// ("Exercise N: correct." / "Exercise N: not yet. <hint>"), so the tracker reads this notebook like the rest.
// The names below never change once chosen (tools/lesson.py reads this table).
//
// No check touches the network. While the checks run, fetch answers from recorded/dids02.json (what
// plc.directory answered on Dec 25, 2026) and recorded/handles01.json (Atproto 1's DNS and HTTPS answers),
// and the real fetch and DNS are put back after. Documents and names the checks make up are marked "made up".

import handles from "./recorded/handles01.json" with { type: "json" };
import dids from "./recorded/dids02.json" with { type: "json" };
// Pinned exactly: exercise 9's check looks inside the resolver (see ex9), and the notebook imports the same version.
import { DidResolver } from "npm:@atproto/identity@0.5.32";

export const EXERCISES = {
  1: "plc-url",
  2: "fetch-doc",
  3: "handle-from-doc",
  4: "handle-matches",
  5: "signing-key",
  6: "key-alg",
  7: "pds-endpoint",
  8: "identity",
  9: "sdk-did-resolver",
};

const NB = "atproto/02";

// The three accounts from Atproto 1, and a DID nobody registered (plc.directory answers 404).
export const TENESM = "did:plc:cbiqaf3je5podxe65mwwbge2";
export const NEWCOMBOT = "did:plc:l657ir3vx5fmze2ixxwkjbjm";
export const ATPROTO = "did:plc:ewvi7nxzyoun6zhxrhs64oiz";
export const UNREGISTERED = "did:plc:aaaaaaaaaaaaaaaaaaaaaaaa";

const RECORDS = "recorded/dids02.json or recorded/handles01.json";

export type VerificationMethod = { id: string; type: string; controller: string; publicKeyMultibase: string };
export type Service = { id: string; type: string; serviceEndpoint: string };
export type DidDocument = {
  id: string;
  alsoKnownAs?: string[];
  verificationMethod?: VerificationMethod[];
  service?: Service[];
};

type Answer = { status?: number; contentType?: string; json?: unknown; body?: string; throws?: string };
const https: Record<string, Answer> = {
  ...(handles.https as Record<string, Answer>),
  ...(dids.https as Record<string, Answer>),
};
const txt: Record<string, string[][] | null> = {
  ...(handles.txt as Record<string, string[][] | null>),
  // Made up: a name whose TXT record points at atproto.com's DID, which atproto.com's document doesn't list.
  "_atproto.spoof.example": [["did=" + ATPROTO]],
  // Made up: a name whose TXT record points at a DID nobody registered, so there is no document.
  "_atproto.gone.example": [["did=" + UNREGISTERED]],
};
https["https://spoof.example/.well-known/atproto-did"] = { throws: "TypeError: fetch failed" };

/** A recorded document, as a fresh copy the code under test can't change. */
export function recordedDoc(did: string): DidDocument {
  const answer = https[`https://plc.directory/${did}`];
  if (answer?.status !== 200) throw new Error(`${did} has no recorded document`);
  return structuredClone(answer.json) as DidDocument;
}

/** Deno.resolveDns, answered from the recorded TXT records. */
async function recordedResolveDns(query: string, recordType: string): Promise<string[][]> {
  if (recordType !== "TXT" || !(query in txt)) {
    throw new Error(`${query} (${recordType}) isn't in the recorded answers, ${RECORDS}.`);
  }
  const records = txt[query];
  if (records === null) throw new Deno.errors.NotFound(`no TXT records found for ${query}`);
  return records.map((chunks) => [...chunks]);
}

/** fetch, answered from the recorded responses. The SDK asks for `did%3Aplc%3A...`, so the URL is decoded first. */
async function recordedFetch(input: string | URL | Request, _init?: RequestInit): Promise<Response> {
  const url = decodeURIComponent(input instanceof Request ? input.url : String(input));
  const answer = https[url];
  if (answer === undefined) throw new Error(`${url} isn't in the recorded answers, ${RECORDS}.`);
  if (answer.throws !== undefined) throw new TypeError(answer.throws.replace(/^TypeError: /, ""));
  const body = answer.json !== undefined ? JSON.stringify(answer.json) : answer.body;
  return new Response(body, { status: answer.status, headers: { "content-type": answer.contentType ?? "" } });
}

/** Runs `test` with DNS and fetch answering from the recordings, and puts the real ones back after. */
async function offline<T>(test: () => Promise<T>): Promise<T> {
  const realDns = Deno.resolveDns;
  const realFetch = globalThis.fetch;
  (Deno as { resolveDns: unknown }).resolveDns = recordedResolveDns;
  globalThis.fetch = recordedFetch as typeof fetch;
  try {
    return await test();
  } finally {
    (Deno as { resolveDns: unknown }).resolveDns = realDns;
    globalThis.fetch = realFetch;
  }
}

/**
 * Atproto 1's resolver, written for you: a handle (as typed) to its DID over DNS, then HTTPS, or undefined.
 * It uses Deno.resolveDns and fetch, so in the checks it answers from the recordings too.
 */
export async function resolveHandle(input: string): Promise<string | undefined> {
  const trimmed = input.trim();
  const handle = (trimmed.startsWith("@") ? trimmed.slice(1) : trimmed).toLowerCase();
  try {
    const found = (await Deno.resolveDns(`_atproto.${handle}`, "TXT"))
      .map((chunks) => chunks.join(""))
      .filter((record) => record.startsWith("did="))
      .map((record) => record.slice("did=".length));
    if (found.length === 1) return found[0];
  } catch (e) {
    if (!(e instanceof Deno.errors.NotFound)) throw e;
  }
  try {
    const res = await fetch(`https://${handle}/.well-known/atproto-did`);
    const text = (await res.text()).trim();
    return res.ok && text.startsWith("did:") ? text : undefined;
  } catch {
    return undefined;
  }
}

class Todo extends Error {}

/** The placeholder in each exercise cell. Replace `return todo();` with your answer. */
export function todo(): never {
  throw new Todo();
}

type Hint = string | undefined;

/** A value as code, cut short when it's long (a whole document is 700 characters). */
function show(v: unknown): string {
  const text = v === undefined ? "undefined" : typeof v === "function" ? "a function" : JSON.stringify(v);
  return text.length > 100 ? text.slice(0, 80) + "...(" + text.length + " characters)" : text;
}

function isRecord(v: unknown): v is Record<string, unknown> {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}

/** Two values as the same JSON, whatever order their keys were written in. */
function same(a: unknown, b: unknown): boolean {
  const canonical = (v: unknown): unknown =>
    Array.isArray(v) ? v.map(canonical)
    : v !== null && typeof v === "object"
      ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, canonical((v as Record<string, unknown>)[k])]))
    : v;
  return JSON.stringify(canonical(a)) === JSON.stringify(canonical(b));
}

/** An exception as "Name: message", on one line and cut short. */
function threw(e: unknown): string {
  const err = e as Error;
  return `${err?.name ?? "an error"}: ${String(err?.message ?? e).split(/\s+/).join(" ").slice(0, 160)}`;
}

async function report(n: number, answer: unknown, test: () => Hint | Promise<Hint>): Promise<void> {
  if (typeof answer !== "function") {
    console.log(`Exercise ${n}: pass your function to the check.`);
    return;
  }
  let hint: Hint;
  try {
    hint = await test();
  } catch (e) {
    if (e instanceof Todo) {
      console.log(`Exercise ${n}: put your answer in place of the todo().`);
      return;
    }
    hint = `It threw ${threw(e)}`;
  }
  console.log(hint === undefined ? `Exercise ${n}: correct.` : `Exercise ${n}: not yet. ${hint}`);
}

/** The first case whose answer differs from what's expected, as a hint. `label` names an argument in the hint. */
async function cases<A extends unknown[]>(
  name: string,
  fn: (...args: A) => unknown,
  table: [A, unknown, string?, string?][],
): Promise<Hint> {
  for (const [args, want, why, label] of table) {
    const call = `${name}(${label ?? args.map(show).join(", ")})`;
    const tail = why ? " " + why : "";
    let got: unknown;
    try {
      got = await fn(...args);
    } catch (e) {
      if (e instanceof Todo) throw e;
      return `${call} threw ${threw(e)}.${tail}`;
    }
    if (!same(got, want)) {
      // Two objects: name the first field that differs, rather than two long lines that look alike.
      if (isRecord(got) && isRecord(want)) {
        const key = [...Object.keys(want), ...Object.keys(got)].find((k) => !same(got[k], want[k]))!;
        return `${call}.${key} gave ${show(got[key])}; expected ${show(want[key])}.${tail}`;
      }
      return `${call} gave ${show(got)}; expected ${show(want)}.${tail}`;
    }
  }
  return undefined;
}

// Made-up documents for the checks, each one change away from a recorded one.

/** atproto.com's document with its two keys in the other order, #atproto_kem first. */
function keysSwapped(): DidDocument {
  const doc = recordedDoc(ATPROTO);
  doc.verificationMethod = [...doc.verificationMethod!].reverse();
  return doc;
}

/** newcombot's document with relative ids ("#atproto", "#atproto_pds"), which the spec allows. */
function relativeIds(): DidDocument {
  const doc = recordedDoc(NEWCOMBOT);
  doc.verificationMethod = doc.verificationMethod!.map((m) => ({ ...m, id: "#atproto" }));
  doc.service = doc.service!.map((s) => ({ ...s, id: "#atproto_pds" }));
  return doc;
}

/** tenesm.us's document with full ids ("did:plc:...#atproto_pds"), the other form the spec allows. */
function fullIds(): DidDocument {
  const doc = recordedDoc(TENESM);
  doc.service = doc.service!.map((s) => ({ ...s, id: TENESM + "#atproto_pds" }));
  return doc;
}

/** atproto.com's document with a labeler service listed before the PDS. */
function labelerFirst(): DidDocument {
  const doc = recordedDoc(ATPROTO);
  doc.service = [
    { id: "#atproto_labeler", type: "AtprotoLabeler", serviceEndpoint: "https://labeler.example" },
    ...doc.service!,
  ];
  return doc;
}

/** newcombot's document with an #atproto_pds entry whose type isn't a PDS. */
function wrongPdsType(): DidDocument {
  const doc = recordedDoc(NEWCOMBOT);
  doc.service = doc.service!.map((s) => ({ ...s, type: "SomethingElse" }));
  return doc;
}

/** A document whose alsoKnownAs lists a web page before the handle. */
function webPageFirst(): DidDocument {
  const doc = recordedDoc(TENESM);
  doc.alsoKnownAs = ["https://tenesm.us", ...doc.alsoKnownAs!];
  return doc;
}

/** tenesm.us's document listing a second handle after its own. */
function secondHandle(other: string): DidDocument {
  const doc = recordedDoc(TENESM);
  doc.alsoKnownAs = [...doc.alsoKnownAs!, `at://${other}`];
  return doc;
}

/** atproto.com's document whose #atproto key is a P-256 one (the key its #atproto_kem holds). */
function p256Signing(): DidDocument {
  const doc = recordedDoc(ATPROTO);
  const kem = doc.verificationMethod!.find((m) => m.id.endsWith("#atproto_kem"))!;
  doc.verificationMethod = [{ ...kem, id: ATPROTO + "#atproto" }];
  return doc;
}

/** tenesm.us's document with a second PDS-typed service, under another id, listed first. */
function otherPdsFirst(): DidDocument {
  const doc = recordedDoc(TENESM);
  doc.service = [
    { id: "#backup_pds", type: "AtprotoPersonalDataServer", serviceEndpoint: "https://backup.example" },
    ...doc.service!,
  ];
  return doc;
}

/** A document with no keys, no services and no alsoKnownAs. */
function bare(): DidDocument {
  return { id: TENESM };
}

/** tenesm.us's document with the handle written in capitals. */
function capitals(): DidDocument {
  const doc = recordedDoc(TENESM);
  doc.alsoKnownAs = ["at://Tenesm.US"];
  return doc;
}

export function ex1(plcUrl: (did: string) => string) {
  return report(1, plcUrl, () =>
    cases("plcUrl", plcUrl, [
      [[TENESM], `https://plc.directory/${TENESM}`],
      [[NEWCOMBOT], `https://plc.directory/${NEWCOMBOT}`, "The whole DID goes after the slash, did:plc: included."],
    ]));
}

export function ex2(fetchDoc: (did: string) => Promise<DidDocument | undefined>) {
  return report(2, fetchDoc, () =>
    offline(() => cases("fetchDoc", fetchDoc, [
      [[TENESM], recordedDoc(TENESM)],
      [[ATPROTO], recordedDoc(ATPROTO)],
      [[UNREGISTERED], undefined, "plc.directory answers 404 with a JSON message, and res.json() reads it happily. Check res.ok first."],
    ])));
}

export function ex3(handleFromDoc: (doc: DidDocument) => string | undefined) {
  return report(3, handleFromDoc, () =>
    cases("handleFromDoc", handleFromDoc, [
      [[recordedDoc(TENESM)], "tenesm.us", "Drop the at:// in front.", "tenesm.us's document"],
      [[recordedDoc(NEWCOMBOT)], "newcombot.pds.goldentooth.net", undefined, "newcombot's document"],
      [[webPageFirst()], "tenesm.us", "alsoKnownAs can hold other URIs: take the first that starts with at://, not the first entry.",
        'a document with alsoKnownAs ["https://tenesm.us", "at://tenesm.us"]'],
      [[secondHandle("old.example")], "tenesm.us", "The handle is the first at:// entry, as the SDK takes it; a later one doesn't count.",
        'a document with alsoKnownAs ["at://tenesm.us", "at://old.example"]'],
      [[bare()], undefined, "A document may have no alsoKnownAs at all: then there's no handle.", "a document with no alsoKnownAs"],
    ]));
}

export function ex4(handleMatches: (handle: string, doc: DidDocument) => boolean) {
  return report(4, handleMatches, () =>
    cases("handleMatches", handleMatches, [
      [["tenesm.us", recordedDoc(TENESM)], true, undefined, '"tenesm.us", tenesm.us\'s document'],
      [["atproto.com", recordedDoc(ATPROTO)], true, undefined, '"atproto.com", atproto.com\'s document'],
      [["spoof.example", recordedDoc(ATPROTO)], false,
        "Anyone can point a name at a DID; it counts only when the document lists the name back.", '"spoof.example", atproto.com\'s document'],
      [["tenesm.us", capitals()], true, "Handles compare without case: lowercase both sides.", '"tenesm.us", a document listing "at://Tenesm.US"'],
      [["Tenesm.US", recordedDoc(TENESM)], true, 'Lowercase the handle you are given too: "Tenesm.US" is tenesm.us.',
        '"Tenesm.US", tenesm.us\'s document'],
      [["spoof.example", secondHandle("spoof.example")], false,
        "Only the document's handle (its first at:// entry, exercise 3) counts; a name listed after it doesn't.",
        '"spoof.example", a document with alsoKnownAs ["at://tenesm.us", "at://spoof.example"]'],
      [["us", recordedDoc(TENESM)], false, 'Compare the whole handle: "us" is only the end of tenesm.us.',
        '"us", tenesm.us\'s document'],
      [["tenesm", recordedDoc(TENESM)], false, 'Compare the whole handle: "tenesm" is only part of tenesm.us.',
        '"tenesm", tenesm.us\'s document'],
      [["tenesm.us", bare()], false, "No handle in the document means nothing matches.", '"tenesm.us", a document with no alsoKnownAs'],
    ]));
}

export function ex5(signingKey: (did: string, doc: DidDocument) => string | undefined) {
  return report(5, signingKey, () =>
    cases("signingKey", signingKey, [
      [[ATPROTO, recordedDoc(ATPROTO)], "did:key:zQ3shunBKsXixLxKtC5qeSG9E4J5RkGN57im31pcTzbNQnm5w",
        'The key is "did:key:" followed by its publicKeyMultibase.', "atproto.com's DID and document"],
      [[ATPROTO, keysSwapped()], "did:key:zQ3shunBKsXixLxKtC5qeSG9E4J5RkGN57im31pcTzbNQnm5w",
        "Find the key by its id, #atproto, not by its place in the list: here #atproto_kem comes first.",
        "atproto.com's DID, and its document with #atproto_kem listed first"],
      [[NEWCOMBOT, relativeIds()], "did:key:zQ3shTza7iSZPwLFLPuRtVckt5J5DhRAEXPMm2ZoHUXgecgZj",
        'An id can be written short, "#atproto", as well as "did:plc:...#atproto": accept both.',
        'newcombot\'s DID, and its document with the id written "#atproto"'],
      [[TENESM, bare()], undefined, "No #atproto key: undefined.", "tenesm.us's DID, and a document with no keys"],
    ]));
}

export function ex6(keyAlg: (did: string, doc: DidDocument) => string | undefined) {
  return report(6, keyAlg, () =>
    cases("keyAlg", keyAlg, [
      [[TENESM, recordedDoc(TENESM)], "ES256K", undefined, "tenesm.us's DID and document"],
      [[ATPROTO, keysSwapped()], "ES256K",
        "ES256 is the curve of #atproto_kem, the other key. Use your signingKey from exercise 5.",
        "atproto.com's DID, and its document with #atproto_kem listed first"],
      [[ATPROTO, p256Signing()], "ES256",
        "A signing key can be on P-256 too: read the algorithm from the key with parseDidKey rather than assuming ES256K.",
        "atproto.com's DID, and its document with a P-256 key as #atproto"],
      [[TENESM, bare()], undefined, "No signing key, no algorithm: undefined.", "tenesm.us's DID, and a document with no keys"],
    ]));
}

export function ex7(pdsEndpoint: (did: string, doc: DidDocument) => string | undefined) {
  return report(7, pdsEndpoint, () =>
    cases("pdsEndpoint", pdsEndpoint, [
      [[TENESM, recordedDoc(TENESM)], "https://ganoderma.us-west.host.bsky.network",
        "The PDS is the serviceEndpoint of the #atproto_pds service, whatever the handle's own domain is.",
        "tenesm.us's DID and document"],
      [[ATPROTO, labelerFirst()], "https://enoki.us-east.host.bsky.network",
        "Find the service by its id, #atproto_pds, not by its place: here a labeler comes first.",
        "atproto.com's DID, and its document with a labeler listed first"],
      [[TENESM, fullIds()], "https://ganoderma.us-west.host.bsky.network",
        'An id can be written in full, "did:plc:...#atproto_pds", as well as "#atproto_pds": accept both.',
        'tenesm.us\'s DID, and its document with the id written "did:plc:...#atproto_pds"'],
      [[TENESM, otherPdsFirst()], "https://ganoderma.us-west.host.bsky.network",
        "Match the id #atproto_pds as well as the type: here another PDS-typed service, #backup_pds, comes first.",
        "tenesm.us's DID, and its document with a #backup_pds service listed first"],
      [[NEWCOMBOT, wrongPdsType()], undefined,
        "An #atproto_pds entry counts only when its type is AtprotoPersonalDataServer.",
        "newcombot's DID, and its document with the PDS entry's type changed"],
      [[TENESM, bare()], undefined, "No services: undefined.", "tenesm.us's DID, and a document with no services"],
    ]));
}

export type Identity = { did: string; handle: string; signingKey: string | undefined; pds: string | undefined };

export function ex8(identity: (input: string) => Promise<Identity | undefined>) {
  return report(8, identity, () =>
    offline(() => cases("identity", identity, [
      [["@Tenesm.US"], {
        did: TENESM, handle: "tenesm.us",
        signingKey: "did:key:zQ3shfwDML7bGY9a6XedeooSSUVpRaCpGRnPnkiKyf5aV5T8N",
        pds: "https://ganoderma.us-west.host.bsky.network",
      }, 'Normalize the input before comparing it (Atproto 1, exercise 1): "@Tenesm.US" is "tenesm.us".'],
      [["newcombot.pds.goldentooth.net"], {
        did: NEWCOMBOT, handle: "newcombot.pds.goldentooth.net",
        signingKey: "did:key:zQ3shTza7iSZPwLFLPuRtVckt5J5DhRAEXPMm2ZoHUXgecgZj",
        pds: "https://pds.goldentooth.net",
      }],
      [["  newcombot.pds.goldentooth.net "], {
        did: NEWCOMBOT, handle: "newcombot.pds.goldentooth.net",
        signingKey: "did:key:zQ3shTza7iSZPwLFLPuRtVckt5J5DhRAEXPMm2ZoHUXgecgZj",
        pds: "https://pds.goldentooth.net",
      }, "Trim the spaces too, as in Atproto 1, exercise 1, before comparing."],
      [["spoof.example"], {
        did: ATPROTO, handle: "handle.invalid",
        signingKey: "did:key:zQ3shunBKsXixLxKtC5qeSG9E4J5RkGN57im31pcTzbNQnm5w",
        pds: "https://enoki.us-east.host.bsky.network",
      }, "spoof.example (made up) points at atproto.com's DID, whose document doesn't list it: the handle is \"handle.invalid\"."],
      [["gone.example"], undefined,
        "gone.example (made up) points at a DID with no document (plc.directory answers 404): fetchDoc gives undefined, and so should identity."],
      [["nope.invalid"], undefined, "A handle that resolves to nothing gives no identity: undefined."],
    ])));
}

const SDK_DATA: [string, Identity][] = [
  [TENESM, {
    did: TENESM, handle: "tenesm.us",
    signingKey: "did:key:zQ3shfwDML7bGY9a6XedeooSSUVpRaCpGRnPnkiKyf5aV5T8N",
    pds: "https://ganoderma.us-west.host.bsky.network",
  }],
  [ATPROTO, {
    did: ATPROTO, handle: "atproto.com",
    signingKey: "did:key:zQ3shunBKsXixLxKtC5qeSG9E4J5RkGN57im31pcTzbNQnm5w",
    pds: "https://enoki.us-east.host.bsky.network",
  }],
];

/**
 * Exercise 9 gives makeDidResolver a fetch of its own on every call, one that answers from the recording. Before
 * resolving anything, it checks that the resolver it got back holds that fetch (the PLC method's `fetch`, in
 * @atproto/identity 0.5.32), so a resolver built earlier with the real fetch is refused without touching the network.
 */
export function ex9(makeDidResolver: (fetch: typeof globalThis.fetch) => DidResolver) {
  return report(9, makeDidResolver, async () => {
    for (const [did, want] of SDK_DATA) {
      const given = ((input: string | URL | Request, init?: RequestInit) => recordedFetch(input, init)) as typeof fetch;
      let resolver: unknown;
      try {
        resolver = makeDidResolver(given);
      } catch (e) {
        if (e instanceof Todo) throw e;
        return `makeDidResolver(fetch) threw ${threw(e)}. Built the default way, DidResolver wants a guarded fetch that needs Node: give it the fetch makeDidResolver is passed, as { fetch }.`;
      }
      if (!(resolver instanceof DidResolver)) {
        return `makeDidResolver(fetch) gave ${show(resolver)}; expected a new DidResolver.`;
      }
      const plc = (resolver as unknown as { methods?: Map<string, { fetch?: unknown }> }).methods?.get?.("plc");
      if (plc === undefined) throw new Error("This check reads @atproto/identity 0.5.32's resolver; import that version.");
      if (plc.fetch !== given) {
        return "The resolver doesn't use the fetch makeDidResolver was given: build a new DidResolver({ fetch }) inside the function, with that fetch, nothing wrapped around it. (Nothing was resolved, so nothing reached the network.)";
      }
      const got: unknown = await resolver.resolveAtprotoData(did);
      if (!same(got, want)) {
        const key = isRecord(got) ? Object.keys(want).find((k) => !same(got[k], (want as Record<string, unknown>)[k])) : undefined;
        return key
          ? `makeDidResolver(fetch).resolveAtprotoData(${show(did)}).${key} gave ${show((got as Record<string, unknown>)[key])}; expected ${show((want as Record<string, unknown>)[key])}.`
          : `makeDidResolver(fetch).resolveAtprotoData(${show(did)}) gave ${show(got)}; expected ${show(want)}.`;
      }
    }
    return undefined;
  });
}

// The pretest: one letter, and how sure, for each question at the top of the notebook (docs/predictions.md).
// The answer and why print at once. Nothing is scored or kept.

type Sure = { sure?: boolean };

function prediction(notebook: string, number: string, name: string, answer: string, why: string, choices = "abcd") {
  const label = `Pretest ${number.slice(4)}`;
  const check = (letter = "", opts: Sure = {}) => {
    const picked = String(letter).trim().toLowerCase().replace(/^\(|\)$/g, "");
    if (!picked || !choices.includes(picked) || picked.length !== 1) {
      console.log(`${label}: put one letter, ${choices.split("").join(", ")}, and { sure: true } or { sure: false }.`);
      return;
    }
    if (opts.sure === undefined) {
      console.log(`${label}: add { sure: true } or { sure: false }, then run it again.`);
      return;
    }
    if (picked === answer) {
      console.log(`${label}: (${answer}), yes. ${why}`);
    } else {
      console.log(`${label}: (${answer}), not (${picked}). ${why}`);
      if (opts.sure) console.log("You were sure, so this one is worth a sentence: what made it look like it would be the other way?");
    }
  };
  check.prediction = [notebook, number, name];
  return check;
}

export const pre1 = prediction(NB, "pre-1", "not-found-status", "b",
  "plc.directory is up and answers: status 404, with a JSON body saying the DID isn't registered. fetch throws only when nothing answers. Section 3.");
export const pre2 = prediction(NB, "pre-2", "handle-listed-back", "c",
  "A name counts as the account's handle only when the account's document lists it back. Anyone can point their own DNS at any DID. Section 5.");
export const pre3 = prediction(NB, "pre-3", "signing-key-by-id", "a",
  "The key that signs is the one with the id #atproto, wherever it sits in the list. #atproto_kem is for something else. Section 6.");
export const pre4 = prediction(NB, "pre-4", "pds-from-service", "d",
  "The PDS is the document's #atproto_pds service. tenesm.us's data lives at ganoderma.us-west.host.bsky.network, nowhere near tenesm.us. Section 8.");
