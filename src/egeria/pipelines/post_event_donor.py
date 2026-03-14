"""Post-event donor outreach pipeline.

Runs 1 day after an event to enroll attendees in the post-event donor funnel.
"""

from __future__ import annotations

from egeria.orchestrator import run_query


async def run_post_event_outreach(event_id: str) -> str:
    prompt = f"""Run post-event donor outreach for event {event_id}:

1. Pull the guest list from Lu.ma for event {event_id}.
2. For each attendee with an email address:
   a. Add them as a contact (source: "event_attendance").
   b. Enroll them in the "Post-Event" donor funnel.
3. Send a thank-you email to all attendees with:
   - Gratitude for attending
   - A brief recap of what was discussed
   - A link to related research
4. Schedule follow-up steps in the funnel:
   - Day 3: Impact report email
   - Day 7: Recurring donation ask with Stripe link

Report the total number of attendees enrolled and emails sent."""
    return await run_query(prompt)
