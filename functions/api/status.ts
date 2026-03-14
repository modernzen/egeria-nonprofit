/**
 * GET /api/status — Returns current state of all agents.
 */

interface Env {
  DB: D1Database;
}

export const onRequestGet: PagesFunction<Env> = async (context) => {
  try {
    const result = await context.env.DB.prepare(
      'SELECT * FROM agent_states ORDER BY agent'
    ).all();

    return Response.json({
      states: result.results || [],
      system: 'active',
      uptime: Date.now(),
    }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  } catch {
    // If DB isn't initialized, return default idle states
    const defaults = ['orchestrator', 'research', 'policy', 'fundraising', 'events', 'comms'];
    return Response.json({
      states: defaults.map(agent => ({
        agent,
        state: 'idle',
        current_task: '',
        updated_at: new Date().toISOString(),
      })),
      system: 'initializing',
    }, {
      headers: { 'Access-Control-Allow-Origin': '*' },
    });
  }
};
