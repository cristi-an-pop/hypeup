import { execFile } from "node:child_process";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { API, EVENT, fail, owner, phraseProblem, python, repoRoot } from "../server";

// Takes one part filmed with the camera and makes a clip of every moment where the phrase is said.
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const MAX_BYTES = 60 * 1024 * 1024;

export async function POST(request: Request) {
  const query = new URL(request.url).searchParams;
  const event = query.get("event") ?? "", phrase = query.get("phrase") ?? "", repeated = Number(query.get("repeated") ?? 0);
  if (!EVENT.test(event) || !(repeated >= 0 && repeated < 60)) return fail(400, "BAD_REQUEST", "This part of the video can’t be used.");
  if (!phrase || phraseProblem(phrase)) return fail(400, "BAD_REQUEST", phraseProblem(phrase) || "Which phrase should we listen for?");
  const user = await owner(request, event).catch(() => undefined);
  if (user === undefined) return fail(502, "OFFLINE", "Can’t reach the HypeUp server. Check that it’s running, then try again.");
  if (!user) return fail(403, "FORBIDDEN", "Only the brand that owns this event can make clips for it.");
  const root = repoRoot();
  if (!root) return fail(501, "NOT_AVAILABLE", "Listening for a phrase only works when HypeUp runs from the project folder.");
  const video = Buffer.from(await request.arrayBuffer());
  if (!video.length || video.length > MAX_BYTES) return fail(400, "BAD_REQUEST", "This part of the video can’t be used.");

  const folder = await mkdtemp(join(tmpdir(), "hypeup-live-"));
  try {
    const file = join(folder, "camera.mp4");
    await writeFile(file, video);
    const { output, problem } = await new Promise<{ output: string; problem: string }>(done => {
      execFile(python(root), [
        join(root, "scripts/live-capture/phrase.py"), file, `--phrase=${phrase}`, "--event", event, "--user", user, "--api", API, "--repeated", String(repeated),
      ], { cwd: root, windowsHide: true, timeout: 400_000, env: { ...process.env, PYTHONIOENCODING: "utf-8" } }, (error, stdout, stderr) =>
        done({ output: stdout, problem: error ? stderr.trim().split("\n").at(-1) || error.message : "" }));
    });
    if (problem) return fail(502, "PHRASE_FAILED", problem);
    return Response.json(JSON.parse(output));
  } finally {
    await rm(folder, { recursive: true, force: true });
  }
}
