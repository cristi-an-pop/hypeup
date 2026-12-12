import { existsSync } from "node:fs";
import { dirname, join } from "node:path";

// Shared by the two /live routes. Both run Python scripts from scripts/live-capture/ on this machine.
export const API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");
export const EVENT = /^[\w-]{1,80}$/;

/** Empty when the phrase is fine, or left out. */
export function phraseProblem(phrase: string) {
  if (!phrase) return "";
  if (phrase.length > 120) return "Use a shorter phrase.";
  return phrase.replace(/[^\p{L}\p{N}]/gu, "").length < 3 ? "Use a longer phrase." : "";
}

export function repoRoot() {
  for (let folder = process.cwd(); ; folder = dirname(folder)) {
    if (existsSync(join(folder, "scripts/live-capture/live_to_event.py"))) return folder;
    if (folder === dirname(folder)) return null;
  }
}

/** The closest .venv above the repo, or the system Python. */
export function python(root: string) {
  const inside = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";
  return [root, dirname(root)].map(folder => join(folder, inside)).find(existsSync) ?? (process.platform === "win32" ? "python" : "python3");
}

export const fail = (status: number, code: string, message: string) => Response.json({ error: { code, message } }, { status });

/** The api decides who is signed in and whether the event is theirs. */
export async function owner(request: Request, event: string) {
  const headers = { Authorization: request.headers.get("authorization") ?? "" };
  const [me, campaign] = await Promise.all([fetch(`${API}/me`, { headers }), fetch(`${API}/campaigns/${encodeURIComponent(event)}`, { headers })]);
  if (!me.ok || !campaign.ok) return null;
  const userId: string = (await me.json()).user.id;
  return (await campaign.json()).brandId === userId ? userId : null;
}
