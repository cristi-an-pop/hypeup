"use client";

import { useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import type { EventClip } from "@contracts/types";
import { clock } from "@/lib/format";
import { clamp, collectTimelineBrandSpans } from "@/lib/xray";

export interface ClipTimelineProps {
  durationSec: number;
  currentTimeSec: number;
  clips: EventClip[];
  selectedClipId?: string;
  disabled?: boolean;
  onSeek: (sec: number) => void;
  onSelectClip: (clip: EventClip) => void;
  onCommitTrim: (clipId: string, startSec: number, endSec: number) => void;
  onCreateAt: (startSec: number) => void;
}

type DragState = {
  clipId: string;
  edge: "start" | "end" | "move";
  originX: number;
  origStart: number;
  origEnd: number;
  startSec: number;
  endSec: number;
};

const MIN_SPAN = 3;
const MAX_SPAN = 60;

export function ClipTimeline({
  durationSec,
  currentTimeSec,
  clips,
  selectedClipId,
  disabled = false,
  onSeek,
  onSelectClip,
  onCommitTrim,
  onCreateAt,
}: ClipTimelineProps) {
  const safeDuration = Math.max(durationSec, ...clips.map(c => c.endSec), 10);
  const trackRef = useRef<HTMLDivElement>(null);
  const [scrubbing, setScrubbing] = useState(false);
  const [drag, setDrag] = useState<DragState | null>(null);

  const brandSpans = useMemo(() => collectTimelineBrandSpans(clips), [clips]);

  const ticks = useMemo(() => {
    const count = 6;
    const step = safeDuration / count;
    return Array.from({ length: count + 1 }, (_, i) => ({
      sec: Math.min(safeDuration, i * step),
      pct: (i / count) * 100,
    }));
  }, [safeDuration]);

  const toSeconds = (clientX: number) => {
    const rect = trackRef.current?.getBoundingClientRect();
    if (!rect || rect.width <= 0) return 0;
    const ratio = clamp((clientX - rect.left) / rect.width, 0, 1);
    return Math.round(ratio * safeDuration * 100) / 100;
  };

  function handleRulerDown(event: ReactPointerEvent<HTMLDivElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    setScrubbing(true);
    onSeek(toSeconds(event.clientX));
  }

  function handleRulerMove(event: ReactPointerEvent<HTMLDivElement>) {
    if (!scrubbing) return;
    onSeek(toSeconds(event.clientX));
  }

  function handleRulerUp(event: ReactPointerEvent<HTMLDivElement>) {
    if (!scrubbing) return;
    setScrubbing(false);
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  }

  function startDrag(event: ReactPointerEvent<HTMLElement>, clip: EventClip, edge: DragState["edge"]) {
    if (disabled) return;
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    onSelectClip(clip);
    setDrag({
      clipId: clip.id,
      edge,
      originX: event.clientX,
      origStart: clip.startSec,
      origEnd: clip.endSec,
      startSec: clip.startSec,
      endSec: clip.endSec,
    });
  }

  function moveDrag(event: ReactPointerEvent<HTMLElement>) {
    if (!drag) return;
    const rect = trackRef.current?.getBoundingClientRect();
    if (!rect || rect.width <= 0) return;
    const deltaSec = ((event.clientX - drag.originX) / rect.width) * safeDuration;
    let nextStart = drag.origStart;
    let nextEnd = drag.origEnd;

    if (drag.edge === "start") {
      const minStart = Math.max(0, drag.origEnd - MAX_SPAN);
      const maxStart = Math.max(0, drag.origEnd - MIN_SPAN);
      nextStart = clamp(drag.origStart + deltaSec, minStart, maxStart);
    } else if (drag.edge === "end") {
      const minEnd = Math.min(safeDuration, drag.origStart + MIN_SPAN);
      const maxEnd = Math.min(safeDuration, drag.origStart + MAX_SPAN);
      nextEnd = clamp(drag.origEnd + deltaSec, minEnd, maxEnd);
    } else {
      const span = drag.origEnd - drag.origStart;
      nextStart = clamp(drag.origStart + deltaSec, 0, Math.max(0, safeDuration - span));
      nextEnd = nextStart + span;
    }

    setDrag(prev => prev ? {
      ...prev,
      startSec: Math.round(nextStart * 100) / 100,
      endSec: Math.round(nextEnd * 100) / 100,
    } : null);
  }

  function finishDrag(event: ReactPointerEvent<HTMLElement>) {
    if (!drag) return;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    const { clipId, origStart, origEnd, startSec, endSec } = drag;
    setDrag(null);
    if (Math.abs(startSec - origStart) > 0.08 || Math.abs(endSec - origEnd) > 0.08) {
      onCommitTrim(clipId, startSec, endSec);
    }
  }

  const playheadPct = clamp((currentTimeSec / safeDuration) * 100, 0, 100);

  return (
    <section className="panel studio-timeline" aria-label="Source timeline">
      <div className="between timeline-head">
        <span className="muted">
          Source timeline · {clock(currentTimeSec)} / {clock(safeDuration)}
        </span>
        <span className="muted">Drag clip edges to trim (3–60 s) · Double-click empty lane to add clip</span>
      </div>

      <div ref={trackRef} className="timeline-tracks">
        <div
          className="timeline-ruler"
          role="slider"
          aria-label="Playhead position"
          aria-valuemin={0}
          aria-valuemax={Math.round(safeDuration)}
          aria-valuenow={Math.round(currentTimeSec)}
          tabIndex={0}
          onKeyDown={e => {
            if (e.key === "ArrowLeft") { e.preventDefault(); onSeek(Math.max(0, currentTimeSec - 1)); }
            if (e.key === "ArrowRight") { e.preventDefault(); onSeek(Math.min(safeDuration, currentTimeSec + 1)); }
          }}
          onPointerDown={handleRulerDown}
          onPointerMove={handleRulerMove}
          onPointerUp={handleRulerUp}
        >
          {ticks.map((tick, idx) => (
            <span key={idx} className="timeline-tick" style={{ left: `${tick.pct}%` }}>
              {clock(tick.sec)}
            </span>
          ))}
        </div>

        <div className="timeline-lane timeline-brands" aria-label="Detected brands">
          <span className="lane-label">Brands</span>
          {brandSpans.map((span, idx) => {
            const left = clamp((span.startSec / safeDuration) * 100, 0, 100);
            const width = clamp(((span.endSec - span.startSec) / safeDuration) * 100, 0.8, 100 - left);
            return (
              <button
                key={`${span.label}-${idx}`}
                type="button"
                className={span.isCompetitor ? "brand-span rival" : "brand-span"}
                style={{ left: `${left}%`, width: `${width}%` }}
                title={`${span.label} (${span.startSec.toFixed(1)}s–${span.endSec.toFixed(1)}s)`}
                onClick={() => onSeek(span.startSec)}
              >
                <span>{span.label}</span>
              </button>
            );
          })}
        </div>

        <div
          className="timeline-lane timeline-clips"
          aria-label="Clip segments"
          onDoubleClick={event => {
            if (disabled || event.target !== event.currentTarget) return;
            onCreateAt(toSeconds(event.clientX));
          }}
        >
          <span className="lane-label">Clips</span>
          {clips.map(clip => {
            const activeDrag = drag?.clipId === clip.id ? drag : null;
            const start = activeDrag ? activeDrag.startSec : clip.startSec;
            const end = activeDrag ? activeDrag.endSec : clip.endSec;
            const left = clamp((start / safeDuration) * 100, 0, 99);
            const width = clamp(((end - start) / safeDuration) * 100, 2, 100 - left);
            const isSelected = clip.id === selectedClipId;
            return (
              <div
                key={clip.id}
                className={`timeline-clip ${isSelected ? "selected" : ""} ${clip.origin === "MANUAL" ? "manual" : ""}`.trim()}
                style={{ left: `${left}%`, width: `${width}%` }}
                title={`${clip.title} (${start.toFixed(1)}s–${end.toFixed(1)}s)`}
                onPointerDown={e => startDrag(e, clip, "move")}
                onPointerMove={moveDrag}
                onPointerUp={finishDrag}
                onPointerCancel={finishDrag}
              >
                <span
                  className="trim-handle start"
                  aria-label={`Trim start of ${clip.title}`}
                  onPointerDown={e => startDrag(e, clip, "start")}
                  onPointerMove={moveDrag}
                  onPointerUp={finishDrag}
                  onPointerCancel={finishDrag}
                />
                <span className="timeline-clip-label">
                  {clip.title} · {(end - start).toFixed(1)}s
                </span>
                <span
                  className="trim-handle end"
                  aria-label={`Trim end of ${clip.title}`}
                  onPointerDown={e => startDrag(e, clip, "end")}
                  onPointerMove={moveDrag}
                  onPointerUp={finishDrag}
                  onPointerCancel={finishDrag}
                />
              </div>
            );
          })}
        </div>

        <div className="timeline-playhead" style={{ left: `${playheadPct}%` }} aria-hidden="true" />
      </div>
    </section>
  );
}
