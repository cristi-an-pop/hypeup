"use client";

import Link from "next/link";
import { Plus } from "@phosphor-icons/react";
import { api } from "@/lib/api";
import { cents, day, eur } from "@/lib/format";
import { useLoad } from "@/lib/hooks";
import { Badge, EventLogo, Waiting } from "./ui";

export function BrandEvents() {
  const { data: events, error, reload } = useLoad(() => api.campaigns(true), "events", 4000);
  const total = (pick: (event: NonNullable<typeof events>[number]) => number) => eur(cents((events ?? []).reduce((sum, event) => sum + pick(event), 0)));
  return <>
    <div className="page-header"><h1>Your events</h1><Link className="button primary" href="/brand/events/new"><Plus size={16} aria-hidden /> New event</Link></div>
    {!events ? <Waiting error={error} retry={reload} /> : events.length ? <div className="stack">
      <section className="panel figures">
        <div className="figure"><strong>{total(event => event.escrowRemainingEur)}</strong><span>held for payouts</span></div>
        <div className="figure"><strong>{total(event => event.budgetEur - event.escrowRemainingEur)}</strong><span>paid for verified videos</span></div>
      </section>
      <div className="cards">{events.map(event => <Link key={event.id} className="panel event-card" href={`/brand/events/${event.id}`}>
        <div className="between"><EventLogo event={event} /><Badge tone={event.status === "OPEN" ? "good" : "muted"}>{event.status === "OPEN" ? "Open" : "Ended"}</Badge></div>
        <div className="stack tight"><h2>{event.title}</h2><p className="muted">Until {day(event.endsAt)}</p></div>
        <div className="figure"><strong>{eur(event.escrowRemainingEur)}</strong><span>held, of {eur(event.budgetEur)}</span></div>
      </Link>)}</div>
    </div> : <div className="panel empty"><p>Create your first event to start getting videos.</p><Link className="button primary" href="/brand/events/new">New event</Link></div>}
  </>;
}
