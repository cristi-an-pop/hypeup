"use client";

import { useState, type FormEvent } from "react";
import type { Campaign, ClipMode, EventClip } from "@contracts/types";
import { api, isMock, serverUrl } from "@/lib/api";
import { clock, REASON } from "@/lib/format";
import { useAction, useLoad } from "@/lib/hooks";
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
  const [step, setStep] = useState("");
  const { busy, message, run } = useAction();
  function submit(change: FormEvent) {
    change.preventDefault();
    if (footage) run(async () => {
      setStep("Uploading…");
      const { id } = await api.uploadFootage(event.id, footage);
      setStep("Finding and cutting clips…");
      const made = await api.makeClips(id, mode);
      await reload();
      if (!made.length) throw new Error(mode === "SPONSOR" ? "Your logo wasn’t found in this video, so there are no sponsor clips."
        : "Nothing stood out in this video, so no clips were made.");
    });
  }
  return <div className="stack">
    {event.status === "OPEN" && <LivePanel event={event} />}
    <form className="panel stack" onSubmit={submit}>
      <h2>Make clips from event footage</h2>
      <VideoPicker label="Event recording" hint="MP4" file={footage} onPick={setFootage} />
      <div className="choice" role="radiogroup" aria-label="What to look for">
        <label><input type="radio" name="mode" checked={mode === "HIGHLIGHTS"} onChange={() => setMode("HIGHLIGHTS")} />Highlights<small>The moments people will share</small></label>
        <label><input type="radio" name="mode" checked={mode === "SPONSOR"} onChange={() => setMode("SPONSOR")} />Sponsor<small>Moments where your logo is on screen</small></label>
      </div>
      <div className="row">
        <button className="button primary" disabled={busy || !footage}>{busy ? step : "Make clips"}</button>
        {isMock && <span className="muted">Demo: clips always come from the sample festival video.</span>}
      </div>
      {message && <p className="error" role="alert">{message}</p>}
    </form>
    {clips ? clips.length ? <div className="clips">{newestFirst(clips).map(clip => <ClipCard key={clip.id} clip={clip} editable onChange={reload} />)}</div>
      : <div className="panel empty"><p>Vertical clips show up here as soon as they’re ready.</p></div> : <Waiting error={error} retry={reload} />}
  </div>;
}

/** Titles the ai-worker gives when no AI has looked at the clip. Its reason is then only a placeholder. */
const UNTAGGED = / at \d+:\d\d$/;

export function ClipCard({ clip, editable = false, onChange }: { clip: EventClip; editable?: boolean; onChange?: () => void }) {
  const [hook, setHook] = useState<string>();
  const [showHook, setShowHook] = useState(true);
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
    {editable ? <form className="stack tight" onSubmit={event => {
      event.preventDefault();
      run(async () => { await api.editClip(clip.id, { hookText: text.trim() }); await onChange?.(); setHook(undefined); });
    }}>
      <label>Opening hook<input value={text} maxLength={60} onChange={event => setHook(event.target.value)} placeholder="Text for the first seconds" /></label>
      {changed && <button className="button" disabled={busy}>{busy ? "Rendering…" : "Save hook"}</button>}
      {message && <p className="error" role="alert">{message}</p>}
    </form> : <a className="button" href={serverUrl(clip.clipUrl)} download>Download</a>}
  </article>;
}
