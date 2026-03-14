/**
 * GET /api/reviews — List policy briefs pending human review.
 * POST /api/reviews — Approve or reject a policy brief.
 */

interface Env {
  DB: D1Database;
}

export const onRequestGet: PagesFunction<Env> = async (context) => {
  try {
    const result = await context.env.DB.prepare(
      `SELECT * FROM policy_briefs WHERE status = 'pending_review' ORDER BY created_at DESC`
    ).all();

    const briefs = (result.results || []).map((row: Record<string, unknown>) => ({
      ...row,
      source_paper_ids: typeof row.source_paper_ids === 'string'
        ? JSON.parse(row.source_paper_ids as string) : row.source_paper_ids,
    }));

    return Response.json({ briefs }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  } catch {
    return Response.json({ briefs: [] }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  }
};

export const onRequestPost: PagesFunction<Env> = async (context) => {
  const body = await context.request.json() as Record<string, unknown>;
  const { brief_id, action, reviewer_notes = '' } = body;

  if (!brief_id || !['approve', 'reject'].includes(action as string)) {
    return Response.json({ error: 'Invalid request. Need brief_id and action (approve|reject).' }, { status: 400 });
  }

  const newStatus = action === 'approve' ? 'approved' : 'rejected';

  try {
    await context.env.DB.prepare(
      `UPDATE policy_briefs SET status = ?, reviewer_notes = ?, reviewed_at = datetime('now') WHERE id = ?`
    ).bind(newStatus, reviewer_notes, brief_id).run();

    // Log the review action as an activity
    await context.env.DB.prepare(
      `INSERT INTO activities (agent, type, title, narrative, status) VALUES (?, ?, ?, ?, ?)`
    ).bind(
      'policy',
      'review',
      `Policy brief ${action}d`,
      `A human reviewer has ${action}d the policy brief "${brief_id}". ${reviewer_notes ? `Notes: ${reviewer_notes}` : ''}`,
      'completed'
    ).run();

    return Response.json({ success: true, status: newStatus }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  } catch (err) {
    return Response.json({ error: String(err) }, {
      status: 500,
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  }
};
