// Files picked in offline mode live in the browser's cache, so they survive a reload and show up in other tabs.
const CACHE = "hypeup-mock-media";
const PREFIX = "/mock-media/";
const opened = new Map<string, string>();

export async function saveMedia(file: File): Promise<string> {
  const url = PREFIX + crypto.randomUUID();
  if (typeof caches !== "undefined") {
    await (await caches.open(CACHE)).put(url, new Response(file, { headers: { "Content-Type": file.type || "video/mp4" } }));
  }
  return url;
}

export async function clearMedia() {
  if (typeof caches !== "undefined") await caches.delete(CACHE);
}

export const isSavedMedia = (url: string) => url.startsWith(PREFIX);
export async function openMedia(url: string): Promise<string> {
  const known = opened.get(url);
  if (known) return known;
  const saved = await (await caches.open(CACHE)).match(url);
  if (!saved) throw new Error("This file is no longer saved in the browser.");
  const local = URL.createObjectURL(await saved.blob());
  opened.set(url, local);
  return local;
}

export function videoLength(file: File): Promise<number> {
  if (typeof document === "undefined") return Promise.resolve(30);
  return new Promise((resolve, reject) => {
    const video = document.createElement("video");
    const url = URL.createObjectURL(file);
    const finish = (done: () => void) => { URL.revokeObjectURL(url); done(); };
    video.preload = "metadata";
    video.onloadedmetadata = () => finish(() => resolve(video.duration));
    video.onerror = () => finish(() => reject(new Error("This file can’t be played as a video. Choose an MP4.")));
    video.src = url;
  });
}
