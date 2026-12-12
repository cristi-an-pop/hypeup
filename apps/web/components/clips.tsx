"use client";

import { useEffect, useState, type FormEvent } from "react";
import type { Campaign, ClipMode, EventClip } from "@contracts/types";
import { api, isMock, serverUrl } from "@/lib/api";
import { clock, REASON } from "@/lib/format";
import { useAction, useLoad } from "@/lib/hooks";
import { tiktokLive } from "@/lib/live";
import { clipVideo, dismiss, useJobs, type Job } from "@/lib/processing";
import { LivePanel } from "./live";
import { Badge, VideoPicker, Waiting } from "./ui";

/** Newest footage first, so clips from a running live land on top. Clips of one video keep their ranking. */
function newestFirst(clips: EventClip[]) {
  const batches = new Map<string, EventClip[]>();
  for (const clip of clips) batches.set(clip.footageId, [...batches.get(clip.footageId) ?? [], clip]);
  return [...batches.values()].reverse().flat();
}

export function ClipsTab({ event }: { event: Campaign }) {
  const { data: clips, error, reload } = useLoad(() => api.clips(event.id), event.id, 3000);
  const [footage, setFootage] = useState<File>();
  const [mode, setMode] = useState<ClipMode>("HIGHLIGHTS");
  const { data: tiktok, reload: reloadLive } = useLoad(() => isMock ? Promise.resolve(null) : tiktokLive.status(event.id), event.id, isMock ? 0 : 2000);
  const own = useJobs().filter(job => job.event === event.id);
  const jobs: Job[] = tiktok?.processing ? [...own, { id: 0, event: event.id, name: `TikTok Live, ${tiktok.processing}`, step: "Finding clips in it…" }] : own;
  const working = jobs.filter(job => !job.result).length;
  // A card that goes away makes room for its clips, so fetch them right then.
  useEffect(() => { reload(); }, [working, reload]);
  function submit(change: FormEvent) {
    change.preventDefault();
    if (!footage) return;
    clipVideo(event.id, footage, mode);
    setFootage(undefined);
  }
  return <div className="stack">
    {event.status === "OPEN" && <LivePanel event={event} tiktok={tiktok} reload={reloadLive} processing={working > 0} />}
    <form className="panel stack" onSubmit={submit}>
      <h2>Make clips from event footage</h2>
      <VideoPicker label="Event recording" hint="MP4" file={footage} onPick={setFootage} />
      <div className="choice" role="radiogroup" aria-label="What to look for">
        <label><input type="radio" name="mode" checked={mode === "HIGHLIGHTS"} onChange={() => setMode("HIGHLIGHTS")} />Highlights<small>The moments people will share</small></label>
        <label><input type="radio" name="mode" checked={mode === "SPONSOR"} onChange={() => setMode("SPONSOR")} />Sponsor<small>Moments where your logo is on screen</small></label>
      </div>
      <div className="row">
        <button className="button primary" disabled={!footage}>Make clips</button>
        {isMock && <span className="muted">Demo: clips always come from the sample festival video.</span>}
      </div>
    </form>
    {clips || jobs.length ? clips?.length || jobs.length ? <div className="clips">{jobs.map(job => <JobCard key={job.id} job={job} />)}{newestFirst(clips ?? []).map(clip => <ClipCard key={clip.id} clip={clip} editable onChange={reload} />)}</div>
      : <div className="panel empty"><p>Vertical clips show up here as soon as they’re ready.</p></div> : <Waiting error={error} retry={reload} />}
  </div>;
}

/** Holds the place of clips that are still being made. */
function JobCard({ job: { id, name, step, result } }: { job: Job }) {
  return <article className="panel clip">
    <div className="clip-stage working">{result ? <p role={result.failed ? "alert" : "status"}>{result.text}</p>
      : <p role="status"><span className="spinner" aria-hidden />{step}</p>}</div>
    <div className="stack tight">
      <div className="row"><Badge tone={!result ? "busy" : result.failed ? "bad" : "muted"}>{!result ? "Processing" : result.failed ? "Didn’t work" : "No clips"}</Badge></div>
      <h3 className="file-name">{name}</h3>
    </div>
    {result && <button className="button" onClick={() => dismiss(id)}>OK</button>}
  </article>;
}

/** Titles the ai-worker gives when no AI has looked at the clip. Its reason is then only a placeholder. */
const UNTAGGED = / at \d+:\d\d$/;

export function ClipCard({ clip, editable = false, onChange }: { clip: EventClip; editable?: boolean; onChange?: () => void }) {
  const [hook, setHook] = useState<string>();
  const [showHook, setShowHook] = useState(true);
  const [writing, setWriting] = useState(false);
  const { busy, message, run } = useAction();
  const text = hook ?? clip.hookText ?? "";
  const changed = text.trim() !== (clip.hookText ?? "");
  return <article className="panel clip">
    <div className="clip-stage">
      <video src={serverUrl(clip.clipUrl)} controls playsInline preload="metadata" aria-label={clip.title} onTimeUpdate={event => setShowHook(event.currentTarget.currentTime < 3)} />
      {/* The ai-worker burns the hook into the file. Offline it is drawn on top instead. */}
      {isMock && showHook && clip.hookText && <span className="hook">{clip.hookText}</span>}
    </div>
    <div className="stack tight">
      <div className="row">{!UNTAGGED.test(clip.title) && <Badge tone={clip.reasonTag === "SPONSOR_VISIBLE" ? "good" : "muted"}>{REASON[clip.reasonTag]}</Badge>}<span className="muted">{clock(clip.startSec)}–{clock(clip.endSec)}</span></div>
      <h3>{clip.title}</h3>
      {clip.reason && <p className="muted"><strong>Why this clip:</strong> {clip.reason}</p>}
    </div>
    {editable ? !writing && !clip.hookText ? <button className="button" onClick={() => setWriting(true)}>Add text to the video</button> : <form className="stack tight" onSubmit={event => {
      event.preventDefault();
      run(async () => { await api.editClip(clip.id, { hookText: text.trim() }); await onChange?.(); setHook(undefined); setWriting(false); });
    }}>
      <label>Text in the first seconds<input value={text} maxLength={60} onChange={event => setHook(event.target.value)} placeholder="Leave empty for no text" /></label>
      {changed && <button className="button" disabled={busy}>{busy ? "Rendering…" : "Save"}</button>}
      {message && <p className="error" role="alert">{message}</p>}
    </form> : <a className="button" href={serverUrl(clip.clipUrl)} download>Download</a>}
  </article>;
}
