/**
 * GET /api/papers — Returns discovered research papers.
 * Query params: ?source=arxiv&limit=50
 */

interface Env {
  DB: D1Database;
}

export const onRequestGet: PagesFunction<Env> = async (context) => {
  const url = new URL(context.request.url);
  const source = url.searchParams.get('source');
  const limit = Math.min(parseInt(url.searchParams.get('limit') || '50'), 200);

  let query = 'SELECT * FROM papers';
  const params: unknown[] = [];

  if (source) {
    query += ' WHERE source = ?';
    params.push(source);
  }

  query += ' ORDER BY discovered_at DESC LIMIT ?';
  params.push(limit);

  try {
    const result = await context.env.DB.prepare(query).bind(...params).all();

    const papers = (result.results || []).map((row: Record<string, unknown>) => ({
      ...row,
      authors: typeof row.authors === 'string' ? JSON.parse(row.authors as string) : row.authors,
      categories: typeof row.categories === 'string' ? JSON.parse(row.categories as string) : row.categories,
    }));

    return Response.json({ papers, total: papers.length }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  } catch {
    return Response.json({ papers: [], total: 0 }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  }
};
