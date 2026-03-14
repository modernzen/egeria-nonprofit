/**
 * GET /api/activities — Returns recent activity log entries.
 * Query params: ?agent=research&limit=50&offset=0
 */

interface Env {
  DB: D1Database;
}

export const onRequestGet: PagesFunction<Env> = async (context) => {
  const url = new URL(context.request.url);
  const agent = url.searchParams.get('agent');
  const limit = Math.min(parseInt(url.searchParams.get('limit') || '50'), 200);
  const offset = parseInt(url.searchParams.get('offset') || '0');

  let query = 'SELECT * FROM activities';
  const params: unknown[] = [];

  if (agent) {
    query += ' WHERE agent = ?';
    params.push(agent);
  }

  query += ' ORDER BY created_at DESC LIMIT ? OFFSET ?';
  params.push(limit, offset);

  try {
    const result = await context.env.DB.prepare(query).bind(...params).all();

    // Parse metadata JSON for each activity
    const activities = (result.results || []).map((row: Record<string, unknown>) => ({
      ...row,
      metadata: typeof row.metadata === 'string' ? JSON.parse(row.metadata as string) : row.metadata,
    }));

    return Response.json({
      activities,
      total: result.results?.length || 0,
    }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  } catch (err) {
    return Response.json({
      activities: [],
      total: 0,
      error: 'Database not initialized. Activities will appear once agents begin working.',
    }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  }
};
