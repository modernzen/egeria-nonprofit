/**
 * GET /api/stream — Server-Sent Events endpoint for real-time activity updates.
 *
 * Sends events:
 *   - activity: new activity card
 *   - agent_state: agent state change
 *   - thinking: streaming thinking text for an activity
 *   - heartbeat: keepalive every 30s
 */

interface Env {
  DB: D1Database;
}

export const onRequestGet: PagesFunction<Env> = async (context) => {
  const encoder = new TextEncoder();
  let lastId = 0;
  let closed = false;

  const stream = new ReadableStream({
    async start(controller) {
      // Send initial connection event
      controller.enqueue(encoder.encode(`event: heartbeat\ndata: {"connected": true}\n\n`));

      // Poll for new activities every 3 seconds
      const poll = async () => {
        if (closed) return;

        try {
          const result = await context.env.DB.prepare(
            'SELECT * FROM activities WHERE id > ? ORDER BY id ASC LIMIT 10'
          ).bind(lastId).all();

          for (const row of result.results || []) {
            const activity = {
              ...(row as Record<string, unknown>),
              metadata: typeof row.metadata === 'string'
                ? JSON.parse(row.metadata as string)
                : row.metadata,
            };
            controller.enqueue(
              encoder.encode(`event: activity\ndata: ${JSON.stringify(activity)}\n\n`)
            );
            lastId = (row as Record<string, unknown>).id as number;
          }

          // Check agent state changes
          const states = await context.env.DB.prepare(
            'SELECT * FROM agent_states'
          ).all();

          for (const state of states.results || []) {
            controller.enqueue(
              encoder.encode(`event: agent_state\ndata: ${JSON.stringify(state)}\n\n`)
            );
          }
        } catch {
          // DB not ready yet, send heartbeat
        }

        // Heartbeat
        controller.enqueue(encoder.encode(`event: heartbeat\ndata: {}\n\n`));

        // Schedule next poll
        if (!closed) {
          await new Promise(resolve => setTimeout(resolve, 3000));
          await poll();
        }
      };

      // Start polling (don't await — let the stream stay open)
      poll().catch(() => {
        if (!closed) controller.close();
      });
    },
    cancel() {
      closed = true;
    },
  });

  return new Response(stream, {
    headers: {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache',
      'Connection': 'keep-alive',
      'Access-Control-Allow-Origin': '*',
    },
  });
};
