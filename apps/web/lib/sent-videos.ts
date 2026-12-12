// No route lists an influencer's own submissions yet, so this browser remembers the ones it sent.
const key = (userId: string) => `hypeup-sent-${userId}`;
export function sentVideos(userId: string): string[] {
  try { return JSON.parse(localStorage.getItem(key(userId)) ?? "[]"); } catch { return []; }
}
export function rememberVideo(userId: string, id: string) {
  localStorage.setItem(key(userId), JSON.stringify([id, ...sentVideos(userId)].slice(0, 50)));
}
