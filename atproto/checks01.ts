// Checks for Atproto 1: handle to DID. Each exN prints one line, the same lines every house check prints
// ("Exercise N: correct." / "Exercise N: not yet. <hint>"), so the tracker reads this notebook like the rest.
// The names below never change once chosen (tools/lesson.py reads this table).
//
// No check touches the network. While checks 4 to 8 run, DNS and fetch answer from recorded/handles01.json,
// what the real servers answered when it was recorded (Dec 18, 2026), and the real ones are put back after.

import recorded from "./recorded/handles01.json" with { type: "json" };

export const EXERCISES = {
  1: "normalize",
  2: "txt-name",
  3: "did-from-txt",
  4: "resolve-dns",
  5: "well-known-url",
  6: "resolve-http",
  7: "resolve",
  8: "sdk-resolver",
};

// Three handles that each resolve a different way (recorded Dec 18, 2026).
export const TENESM = "did:plc:cbiqaf3je5podxe65mwwbge2"; // tenesm.us: DNS only; no web server answers
export const NEWCOMBOT = "did:plc:l657ir3vx5fmze2ixxwkjbjm"; // newcombot.pds.goldentooth.net: HTTPS only
export const ATPROTO = "did:plc:ewvi7nxzyoun6zhxrhs64oiz"; // atproto.com: DNS, and an HTML 404 over HTTPS

const RECORDS = "recorded/handles01.json";
const txt = recorded.txt as Record<string, string[][] | null>;
const https = recorded.https as Record<string, { status?: number; contentType?: string; body?: string; throws?: string }>;

/** Deno.resolveDns, answered from the recorded TXT records. */
async function recordedResolveDns(query: string, recordType: string): Promise<string[][]> {
  if (recordType !== "TXT" || !(query in txt)) {
    throw new Error(`${query} (${recordType}) isn't in the recorded answers, ${RECORDS}. Ask for the handle's _atproto name, TXT.`);
  }
  const records = txt[query];
  if (records === null) throw new Deno.errors.NotFound(`no TXT records found for ${query}`);
  return records.map((chunks) => [...chunks]);
}

/** fetch, answered from the recorded responses. */
async function recordedFetch(input: string | URL | Request, _init?: RequestInit): Promise<Response> {
  const url = input instanceof Request ? input.url : String(input);
  const answer = https[url];
  if (answer === undefined) throw new Error(`${url} isn't in the recorded answers, ${RECORDS}.`);
  if (answer.throws !== undefined) throw new TypeError(answer.throws.replace(/^TypeError: /, ""));
  return new Response(answer.body, { status: answer.status, headers: { "content-type": answer.contentType ?? "" } });
}

/** Runs `test` with DNS and fetch answering from the recording, and puts the real ones back after. */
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

class Todo extends Error {}

/** The placeholder in each exercise cell. Replace `return todo();` with your answer. */
export function todo(): never {
  throw new Todo();
}

type Hint = string | undefined;

/** A value as code, cut short when it's long (a 404 page is 5 KB of HTML). */
function show(v: unknown): string {
  const text = v === undefined ? "undefined" : JSON.stringify(v);
  return text.length > 80 ? text.slice(0, 60) + "...(" + text.length + " characters)" : text;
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
    const err = e as Error;
    hint = `It threw ${err?.name ?? "an error"}: ${String(err?.message ?? e).split(/\s+/).join(" ").slice(0, 160)}`;
  }
  console.log(hint === undefined ? `Exercise ${n}: correct.` : `Exercise ${n}: not yet. ${hint}`);
}

/** The first case whose answer differs from what's expected, as a hint. */
async function cases<A extends unknown[]>(
  name: string,
  fn: (...args: A) => unknown,
  table: [A, unknown, string?][],
): Promise<Hint> {
  for (const [args, want, why] of table) {
    const got = await fn(...args);
    if (got !== want) {
      const call = `${name}(${args.map(show).join(", ")})`;
      return `${call} gave ${show(got)}; expected ${show(want)}.${why ? " " + why : ""}`;
    }
  }
  return undefined;
}

export function ex1(normalize: (input: string) => string) {
  return report(1, normalize, () =>
    cases("normalize", normalize, [
      [["tenesm.us"], "tenesm.us"],
      [["Tenesm.US"], "tenesm.us", "Handles compare without case: lowercase it."],
      [["@tenesm.us"], "tenesm.us", "The @ is how people write a handle, not part of it."],
      [["  @ATproto.com "], "atproto.com", "Trim the spaces too."],
    ]));
}

export function ex2(txtName: (handle: string) => string) {
  return report(2, txtName, () =>
    cases("txtName", txtName, [
      [["tenesm.us"], "_atproto.tenesm.us"],
      [["newcombot.pds.goldentooth.net"], "_atproto.newcombot.pds.goldentooth.net"],
    ]));
}

export function ex3(didFromTxt: (records: string[][]) => string | undefined) {
  return report(3, didFromTxt, () =>
    cases("didFromTxt", didFromTxt, [
      [[[["did=" + TENESM]]], TENESM],
      [[[["v=spf1 -all"], ["did=" + TENESM]]], TENESM, "A name can hold other TXT records; skip any that don't start with did=."],
      [[[["did=did:plc:cbiqaf3je5", "podxe65mwwbge2"]]], TENESM, "One record can arrive in pieces: join a record's strings before reading it."],
      [[[]], undefined, "No records means no DID."],
      [[[["v=spf1 -all"]]], undefined, "No did= record means no DID."],
      [[[["did=did:plc:aaaa"], ["did=did:plc:bbbb"]]], undefined, "Two different DIDs: the handle is ambiguous, so it resolves to nothing."],
    ]));
}

export function ex4(resolveDns: (handle: string) => Promise<string | undefined>) {
  return report(4, resolveDns, () =>
    offline(() => cases("resolveDns", resolveDns, [
      [["tenesm.us"], TENESM],
      [["atproto.com"], ATPROTO],
      [["newcombot.pds.goldentooth.net"], undefined, "No _atproto record is an answer (undefined), not an error: catch Deno.errors.NotFound."],
      [["nope.invalid"], undefined, "A name that doesn't exist at all resolves to nothing too."],
    ])));
}

export function ex5(wellKnownUrl: (handle: string) => string) {
  return report(5, wellKnownUrl, () =>
    cases("wellKnownUrl", wellKnownUrl, [
      [["newcombot.pds.goldentooth.net"], "https://newcombot.pds.goldentooth.net/.well-known/atproto-did"],
      [["atproto.com"], "https://atproto.com/.well-known/atproto-did"],
    ]));
}

export function ex6(resolveHttp: (handle: string) => Promise<string | undefined>) {
  return report(6, resolveHttp, () =>
    offline(() => cases("resolveHttp", resolveHttp, [
      [["newcombot.pds.goldentooth.net"], NEWCOMBOT, "Trim the body: a trailing newline is common."],
      [["atproto.com"], undefined, "That URL answers 404 with an HTML page. Check res.ok, and that the text starts with did:."],
      [["tenesm.us"], undefined, "No web server answers there, so fetch throws: catch it and resolve to nothing."],
      [["nope.invalid"], undefined],
    ])));
}

export function ex7(resolveHandle: (input: string) => Promise<string | undefined>) {
  return report(7, resolveHandle, () =>
    offline(() => cases("resolveHandle", resolveHandle, [
      [["@Tenesm.US"], TENESM, "Normalize first (exercise 1)."],
      [["newcombot.pds.goldentooth.net"], NEWCOMBOT, "When DNS has nothing, fall back to HTTPS."],
      [["atproto.com"], ATPROTO, "DNS answers here, so the 404 over HTTPS never matters."],
      [["nope.invalid"], undefined],
    ])));
}

export function ex8(sdkResolve: (handle: string) => Promise<string | undefined>) {
  return report(8, sdkResolve, async () => {
    // The SDK asks DNS through node:dns, not Deno.resolveDns, so its DNS step is pointed at the recording here.
    // Its HTTPS step calls the fetch the resolver was given, which is the recorded one while this runs.
    const { HandleResolver } = await import("npm:@atproto/identity@0.5");
    const proto = HandleResolver.prototype as { resolveDns: (handle: string) => Promise<string | undefined> };
    const realResolveDns = proto.resolveDns;
    proto.resolveDns = async function (this: { parseDnsResult(r: string[][]): string | undefined }, handle: string) {
      const records = txt[`_atproto.${handle}`];
      return records ? this.parseDnsResult(records) : undefined;
    };
    try {
      return await offline(() =>
        cases("sdkResolve", sdkResolve, [
          [["tenesm.us"], TENESM],
          [["newcombot.pds.goldentooth.net"], NEWCOMBOT, "Only HTTPS answers for this one: the resolver has to be given a fetch it can use."],
          [["atproto.com"], ATPROTO],
          [["nope.invalid"], undefined],
        ]));
    } finally {
      proto.resolveDns = realResolveDns;
    }
  });
}
