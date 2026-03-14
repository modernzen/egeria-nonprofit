/**
 * POST /api/ingest — Receives activity logs from the Python agent backend.
 *
 * This endpoint is called by the Python orchestrator (or pipelines) to push
 * agent activities into D1 for the Observatory frontend to display.
 *
 * Body: { agent, type, title, narrative, thinking?, content_preview?, status?, duration_ms?, metadata? }
 * Header: Authorization: Bearer <INGEST_TOKEN>
 */

interface Env {
  DB: D1Database;
  INGEST_TOKEN: string;
}

export const onRequestPost: PagesFunction<Env> = async (context) => {
  // Validate auth token
  const auth = context.request.headers.get('Authorization');
  const token = auth?.replace('Bearer ', '');

  if (context.env.INGEST_TOKEN && token !== context.env.INGEST_TOKEN) {
    return Response.json({ error: 'Unauthorized' }, { status: 401 });
  }

  const body = await context.request.json() as Record<string, unknown>;

  const {
    agent = 'orchestrator',
    type = 'action',
    title = '',
    narrative = '',
    thinking = '',
    content_preview = '',
    status = 'completed',
    duration_ms = 0,
    metadata = {},
  } = body;

  try {
    // Insert activity
    const result = await context.env.DB.prepare(
      `INSERT INTO activities (agent, type, title, narrative, thinking, content_preview, status, metadata, duration_ms)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`
    ).bind(
      agent, type, title, narrative, thinking, content_preview, status,
      JSON.stringify(metadata), duration_ms
    ).run();

    // Update agent state
    const stateMap: Record<string, string> = {
      discovery: 'searching',
      content: 'writing',
      outreach: 'sending',
      policy: 'reviewing',
      event: 'writing',
      routing: 'thinking',
    };

    const newState = status === 'completed' ? 'idle' : (stateMap[type as string] || 'thinking');

    await context.env.DB.prepare(
      `UPDATE agent_states SET state = ?, current_task = ?, updated_at = datetime('now') WHERE agent = ?`
    ).bind(newState, status === 'completed' ? '' : title, agent).run();

    return Response.json({
      success: true,
      activity_id: result.meta?.last_row_id,
    }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  } catch (err) {
    return Response.json({
      error: 'Failed to ingest activity',
      details: String(err),
    }, {
      status: 500,
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  }
};
