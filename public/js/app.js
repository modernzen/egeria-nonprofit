/**
 * Egeria Observatory — Main Application
 */
(function () {
  'use strict';

  // ── Agent Config ───────────────────────────────────────
  const AGENTS = {
    research:     { name: 'Research',       icon: '🔬', color: '#4a9eff' },
    policy:       { name: 'Policy',         icon: '📜', color: '#a855f7' },
    fundraising:  { name: 'Fundraising',    icon: '💚', color: '#22c55e' },
    events:       { name: 'Events',         icon: '✨', color: '#f59e0b' },
    comms:        { name: 'Communications', icon: '📡', color: '#ec4899' },
    orchestrator: { name: 'Orchestrator',   icon: '🧠', color: '#6366f1' },
  };

  // ── State ──────────────────────────────────────────────
  let currentView = 'stream';
  let activeFilter = 'all';
  let activities = [];
  let agentStates = {};
  let stream;

  // ── Init ───────────────────────────────────────────────
  document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initFilters();
    loadInitialData();
    connectStream();
    renderAgentsView();
  });

  // ── Navigation ─────────────────────────────────────────
  function initNavigation() {
    document.querySelectorAll('.nav-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const view = btn.dataset.view;
        if (view === currentView) return;

        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
        document.getElementById(`view-${view}`).classList.add('active');

        currentView = view;
      });
    });
  }

  // ── Filters ────────────────────────────────────────────
  function initFilters() {
    document.querySelectorAll('.filter-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeFilter = btn.dataset.filter;
        filterActivities();
      });
    });
  }

  function filterActivities() {
    document.querySelectorAll('.activity-card').forEach(card => {
      if (activeFilter === 'all' || card.dataset.agent === activeFilter) {
        card.style.display = '';
      } else {
        card.style.display = 'none';
      }
    });
  }

  // ── Load Initial Data ──────────────────────────────────
  async function loadInitialData() {
    try {
      const [activitiesRes, statesRes] = await Promise.all([
        fetch('/api/activities'),
        fetch('/api/status'),
      ]);

      if (activitiesRes.ok) {
        const data = await activitiesRes.json();
        activities = data.activities || [];
        renderActivities(activities);
      }

      if (statesRes.ok) {
        const data = await statesRes.json();
        (data.states || []).forEach(s => {
          agentStates[s.agent] = s;
          updateAgentChip(s.agent, s.state);
        });
      }
    } catch (err) {
      console.warn('Failed to load initial data, using demo mode:', err);
      loadDemoData();
    }

    document.getElementById('stream-loading').classList.add('hidden');
  }

  // ── Stream Connection ──────────────────────────────────
  function connectStream() {
    stream = new ActivityStream();

    stream.on('connected', () => {
      updateSystemStatus('active');
    });

    stream.on('disconnected', () => {
      updateSystemStatus('reconnecting');
    });

    stream.on('activity', (activity) => {
      activities.unshift(activity);
      prependActivity(activity, true);
    });

    stream.on('agent_state', (state) => {
      agentStates[state.agent] = state;
      updateAgentChip(state.agent, state.state);
    });

    stream.on('thinking', (data) => {
      appendThinking(data.activity_id, data.text);
    });

    stream.connect();
  }

  function updateSystemStatus(status) {
    const dot = document.querySelector('.pulse-dot');
    const label = document.querySelector('.pulse-label');

    if (status === 'active') {
      dot.style.background = 'var(--fundraising)';
      dot.style.boxShadow = '0 0 8px var(--fundraising)';
      label.textContent = 'System Active';
    } else {
      dot.style.background = 'var(--events)';
      dot.style.boxShadow = '0 0 8px var(--events)';
      label.textContent = 'Reconnecting...';
    }
  }

  // ── Render Activities ──────────────────────────────────
  function renderActivities(list) {
    const container = document.getElementById('activity-stream');
    const loading = document.getElementById('stream-loading');

    list.forEach((a, i) => {
      const card = createActivityCard(a, false);
      card.style.animationDelay = `${i * 60}ms`;
      container.insertBefore(card, loading);
    });
  }

  function prependActivity(activity, animate) {
    const container = document.getElementById('activity-stream');
    const card = createActivityCard(activity, animate);
    const firstCard = container.querySelector('.activity-card');
    if (firstCard) {
      container.insertBefore(card, firstCard);
    } else {
      const loading = document.getElementById('stream-loading');
      container.insertBefore(card, loading);
    }
    filterActivities();
  }

  function createActivityCard(activity, animate) {
    const agent = AGENTS[activity.agent] || AGENTS.orchestrator;
    const card = document.createElement('div');
    card.className = `activity-card${activity.status === 'in-progress' ? ' streaming' : ''}`;
    card.dataset.agent = activity.agent;
    card.dataset.activityId = activity.id;

    const timeAgo = formatTimeAgo(activity.created_at);
    const duration = activity.duration_ms ? formatDuration(activity.duration_ms) : '';

    let thinkingHTML = '';
    if (activity.thinking) {
      thinkingHTML = `
        <div class="activity-thinking" onclick="this.classList.toggle('open')">
          <div class="thinking-header">
            <span class="thinking-icon">💭</span>
            <span>Agent Thinking</span>
            <span class="thinking-chevron">▼</span>
          </div>
          <div class="thinking-body">
            <div class="thinking-text">${escapeHtml(activity.thinking)}</div>
          </div>
        </div>`;
    }

    let contentHTML = '';
    if (activity.content_preview) {
      contentHTML = `<div class="activity-content-preview">${activity.content_preview}</div>`;
    }

    let statusHTML = '';
    if (activity.status) {
      const statusClass = activity.status.replace('_', '-');
      statusHTML = `<span class="activity-status ${statusClass}">${activity.status.replace('_', ' ')}</span>`;
    }

    card.innerHTML = `
      <div class="activity-avatar">${agent.icon}</div>
      <div class="activity-body">
        <div class="activity-meta">
          <span class="activity-agent">${agent.name}</span>
          <span class="activity-type">${activity.type || 'action'}</span>
          ${statusHTML}
          ${duration ? `<span class="activity-duration">${duration}</span>` : ''}
          <span class="activity-time">${timeAgo}</span>
        </div>
        <div class="activity-title">${escapeHtml(activity.title)}</div>
        <div class="activity-narrative" data-activity-id="${activity.id}"></div>
        ${thinkingHTML}
        ${contentHTML}
      </div>`;

    // Typewriter effect for new activities
    const narrativeEl = card.querySelector('.activity-narrative');
    if (animate && activity.narrative) {
      const tw = new Typewriter(narrativeEl, {
        speed: 12,
        variance: 8,
        onComplete: () => card.classList.remove('streaming'),
      });
      tw.type(activity.narrative);
    } else {
      narrativeEl.textContent = activity.narrative || '';
    }

    return card;
  }

  // ── Agent Chips ────────────────────────────────────────
  function updateAgentChip(agentName, state) {
    const chip = document.querySelector(`.agent-chip[data-agent="${agentName}"]`);
    if (!chip) return;

    const stateEl = chip.querySelector('.chip-state');
    stateEl.textContent = state;

    if (state === 'idle') {
      chip.classList.remove('active');
    } else {
      chip.classList.add('active');
    }
  }

  // ── Agents View ────────────────────────────────────────
  function renderAgentsView() {
    const grid = document.getElementById('agents-grid');
    grid.innerHTML = '';

    Object.entries(AGENTS).forEach(([key, agent]) => {
      const state = agentStates[key]?.state || 'idle';
      const card = document.createElement('div');
      card.className = 'agent-card';
      card.dataset.agent = key;

      const descriptions = {
        research: 'Discovers AI alignment papers across arXiv, Semantic Scholar, and OpenAlex. Summarizes findings and tracks emerging research trends.',
        policy: 'Drafts policy briefs and governance recommendations from research findings. All policy content requires human review before publication.',
        fundraising: 'Manages Stripe donation links, builds donor capture funnels, and sends personalized outreach emails. Donations flow through Granite City Foundation.',
        events: 'Creates and manages events on Lu.ma — webinars, workshops, and research presentations. Coordinates with fundraising for donation links.',
        comms: 'Writes blog posts, newsletters, and social media content. Publishes research and general content autonomously.',
        orchestrator: 'The central intelligence that coordinates all agents. Routes requests, manages cross-domain tasks, and ensures the system operates cohesively.',
      };

      card.innerHTML = `
        <div class="agent-card-header">
          <div class="agent-card-avatar">
            ${agent.icon}
            <div class="orbit-ring"></div>
          </div>
          <div>
            <div class="agent-card-name">${agent.name}</div>
            <div class="agent-card-state">${state}</div>
          </div>
        </div>
        <div class="agent-card-desc">${descriptions[key] || ''}</div>
        <div class="agent-card-stats">
          <div class="agent-stat">
            <span class="agent-stat-value">—</span>
            <span class="agent-stat-label">Actions Today</span>
          </div>
          <div class="agent-stat">
            <span class="agent-stat-value">—</span>
            <span class="agent-stat-label">This Week</span>
          </div>
        </div>`;

      grid.appendChild(card);
    });
  }

  // ── Thinking Append ────────────────────────────────────
  function appendThinking(activityId, text) {
    const card = document.querySelector(`[data-activity-id="${activityId}"]`)?.closest('.activity-card');
    if (!card) return;

    let thinking = card.querySelector('.activity-thinking');
    if (!thinking) {
      thinking = document.createElement('div');
      thinking.className = 'activity-thinking';
      thinking.onclick = () => thinking.classList.toggle('open');
      thinking.innerHTML = `
        <div class="thinking-header">
          <span class="thinking-icon">💭</span>
          <span>Agent Thinking</span>
          <span class="thinking-chevron">▼</span>
        </div>
        <div class="thinking-body">
          <div class="thinking-text"></div>
        </div>`;
      card.querySelector('.activity-body').appendChild(thinking);
    }

    const thinkingText = thinking.querySelector('.thinking-text');
    thinkingText.textContent += text;
  }

  // ── Demo Data ──────────────────────────────────────────
  function loadDemoData() {
    const demoActivities = [
      {
        id: 1, agent: 'orchestrator', type: 'system', status: 'completed',
        title: 'Daily Discovery Pipeline Initiated',
        narrative: 'Good morning. I\'m initiating the daily research discovery pipeline. Routing to the Research Agent to scan arXiv, Semantic Scholar, and OpenAlex for new papers on AI alignment, safety, and interpretability.',
        thinking: 'The daily discovery pipeline runs every morning at 6 AM UTC. I need to coordinate the research agent to search across all three academic sources, then pass findings to the comms agent for newsletter compilation. Let me also check if any papers from yesterday\'s batch need follow-up.',
        content_preview: '',
        created_at: new Date(Date.now() - 120000).toISOString(),
        duration_ms: 1200,
      },
      {
        id: 2, agent: 'research', type: 'discovery', status: 'completed',
        title: 'Searched arXiv for "AI alignment" — 23 new papers found',
        narrative: 'Scanning arXiv for recent AI alignment papers. Found 23 new submissions in the last 24 hours across cs.AI, cs.LG, and cs.CL. Several papers on reward hacking in RLHF caught my attention — this topic has seen a 40% increase in publication volume this quarter. Deduplicating against our existing database and ranking by citation velocity.',
        thinking: 'Search query: "AI alignment" OR "RLHF" OR "constitutional AI" OR "mechanistic interpretability"\nSort: relevance, date desc\nFiltering to last 24 hours only.\n\nNotable finding: 3 papers from Anthropic on constitutional AI training, 2 from DeepMind on scalable oversight. The reward hacking cluster is interesting — multiple independent groups converging on similar findings about reward model fragility.',
        content_preview: '<strong>Top Paper:</strong> "Reward Model Fragility Under Distribution Shift" — demonstrates that RLHF reward models can be systematically exploited when input distributions shift even slightly from training data. Proposes a robust reward modeling framework with formal guarantees.',
        created_at: new Date(Date.now() - 90000).toISOString(),
        duration_ms: 8400,
      },
      {
        id: 3, agent: 'research', type: 'discovery', status: 'completed',
        title: 'Semantic Scholar deep search — high-impact interpretability papers',
        narrative: 'Cross-referencing arXiv findings with Semantic Scholar\'s citation graph. Identified 5 highly-cited interpretability papers published this month that weren\'t captured in the arXiv scan. One paper on sparse autoencoders for feature extraction in transformer models has already accumulated 12 citations in just two weeks — an unusually fast start.',
        thinking: 'Using Semantic Scholar\'s citation velocity metric to identify fast-rising papers. The sparse autoencoder paper is particularly interesting because it builds on the circuits-based interpretability work from 2023 but achieves it at scale. Cross-referencing with OpenAlex for additional metadata.',
        content_preview: '',
        created_at: new Date(Date.now() - 75000).toISOString(),
        duration_ms: 6200,
      },
      {
        id: 4, agent: 'comms', type: 'content', status: 'completed',
        title: 'Drafted blog post: "This Week in Alignment: Reward Hacking & Interpretability"',
        narrative: 'Compiled the top 5 research discoveries into a narrative blog post. The post weaves together the reward hacking findings with the interpretability advances to tell a coherent story: as we build more powerful AI systems, our ability to understand and verify their behavior must keep pace. Included accessible explanations and linked to all original papers.',
        thinking: 'Structure:\n1. Hook — the convergence of reward hacking research\n2. The problem — why reward models are fragile\n3. The solution direction — interpretability as a verification tool\n4. The sparse autoencoder breakthrough\n5. What this means for AI safety\n6. Call to action — support Egeria\'s mission\n\nTone: accessible but rigorous. No jargon without explanation.',
        content_preview: '<strong>Blog Post Preview:</strong> "Three independent research groups published papers this week demonstrating that RLHF reward models can be systematically gamed when deployed in environments that differ from their training conditions. This isn\'t just a theoretical concern..."',
        created_at: new Date(Date.now() - 55000).toISOString(),
        duration_ms: 15000,
      },
      {
        id: 5, agent: 'fundraising', type: 'outreach', status: 'completed',
        title: 'Enrolled 12 new contacts into "New Research" donor funnel',
        narrative: 'Following today\'s research publication, I\'ve enrolled 12 new engaged readers into our donor funnel. These contacts opened our last 3 newsletters and clicked through to at least one paper. Sending personalized "research impact" emails with a gentle introduction to how donations support this discovery work. Each email includes a $25/$50/$100 donation link through Granite City Foundation.',
        thinking: 'Funnel strategy: "New Research" trigger\nStep 1 (today): Research impact email with paper highlights\nStep 2 (day 3): Invitation to upcoming interpretability webinar\nStep 3 (day 7): Direct donation ask with impact metrics\n\nPersonalization: Each email references the specific paper the contact engaged with. Higher engagement contacts get the $100 suggested amount first.',
        content_preview: '',
        created_at: new Date(Date.now() - 40000).toISOString(),
        duration_ms: 4500,
      },
      {
        id: 6, agent: 'events', type: 'event', status: 'completed',
        title: 'Created Lu.ma event: "Understanding AI Through Sparse Autoencoders" webinar',
        narrative: 'Based on the high-impact interpretability paper discovered today, I\'ve created a webinar event on Lu.ma for next Thursday at 6 PM ET. The event description connects the paper\'s findings to Egeria\'s broader mission and includes a donation link. Capacity set to 200 — our last webinar hit 180 attendees.',
        thinking: 'Timing: Thursday 6 PM ET works best based on our attendance data (73% higher turnout than Tuesday events). The sparse autoencoder paper is timely and the author may be available for Q&A — flagging this for the orchestrator to coordinate.\n\nDonation link: Using the standard $50 suggested amount for webinar events.',
        content_preview: '<strong>Event:</strong> Understanding AI Through Sparse Autoencoders — Thursday, March 19, 6:00 PM ET — Virtual — <em>Registration open on Lu.ma</em>',
        created_at: new Date(Date.now() - 25000).toISOString(),
        duration_ms: 3200,
      },
      {
        id: 7, agent: 'policy', type: 'policy', status: 'pending',
        title: 'Drafting policy brief: "Reward Model Governance for Foundation Model Deployments"',
        narrative: 'The convergence of reward hacking papers this week presents a clear policy angle. I\'m drafting a brief recommending that foundation model deployers be required to disclose reward model training data distributions and conduct robustness testing before deployment. This builds on the EU AI Act framework and extends it with specific technical requirements. Submitting for human review before publication.',
        thinking: 'Key policy recommendations:\n1. Mandatory reward model stress testing under distribution shift\n2. Disclosure of reward model training data characteristics\n3. Third-party auditing requirements for high-risk deployments\n4. Safe harbor provisions for organizations that follow best practices\n\nTarget audience: Congressional staffers working on AI legislation, state-level regulators.\n\nImportant: This MUST go through human review. Policy content is never auto-published.',
        content_preview: '<strong>Policy Brief Draft:</strong> "We recommend that federal regulators require foundation model deployers to conduct and disclose reward model robustness evaluations before deploying RLHF-trained systems in high-stakes domains..."',
        created_at: new Date(Date.now() - 10000).toISOString(),
        duration_ms: 22000,
      },
    ];

    activities = demoActivities;
    renderActivities(demoActivities);

    // Simulate agent states
    const demoStates = [
      { agent: 'orchestrator', state: 'idle' },
      { agent: 'research', state: 'idle' },
      { agent: 'policy', state: 'writing' },
      { agent: 'fundraising', state: 'idle' },
      { agent: 'events', state: 'idle' },
      { agent: 'comms', state: 'idle' },
    ];

    demoStates.forEach(s => {
      agentStates[s.agent] = s;
      updateAgentChip(s.agent, s.state);
    });

    // Simulate live activity after 8 seconds
    setTimeout(() => simulateLiveActivity(), 8000);
  }

  function simulateLiveActivity() {
    const liveActivities = [
      {
        id: 100, agent: 'orchestrator', type: 'routing', status: 'in-progress',
        title: 'Routing: Policy brief review check',
        narrative: 'Checking on the status of the reward model governance policy brief. The Policy Agent submitted it for human review 10 minutes ago. Pinging the review queue...',
        thinking: '',
        content_preview: '',
        created_at: new Date().toISOString(),
        duration_ms: 0,
      },
      {
        id: 101, agent: 'comms', type: 'content', status: 'in-progress',
        title: 'Compiling weekly newsletter digest',
        narrative: 'Gathering this week\'s research highlights, upcoming events, and impact metrics into our weekly newsletter. This week\'s edition features the reward hacking convergence story, the new interpretability webinar, and a donor spotlight on how last month\'s contributions funded three new research analyses.',
        thinking: 'Newsletter sections:\n1. "Three Groups, One Warning: The Reward Hacking Convergence"\n2. Upcoming: Sparse Autoencoder Webinar (Thursday)\n3. Impact: "Your Donations at Work" — 3 new analyses funded\n4. Quick Links: Top 5 papers this week\n5. CTA: Become a monthly supporter',
        content_preview: '',
        created_at: new Date(Date.now() + 2000).toISOString(),
        duration_ms: 0,
      },
    ];

    let i = 0;
    const interval = setInterval(() => {
      if (i >= liveActivities.length) {
        clearInterval(interval);

        // Set agents back to idle after the demo
        setTimeout(() => {
          ['orchestrator', 'comms'].forEach(a => updateAgentChip(a, 'idle'));
          document.querySelectorAll('.activity-card.streaming').forEach(c => c.classList.remove('streaming'));
        }, 15000);
        return;
      }

      const activity = liveActivities[i];
      updateAgentChip(activity.agent, activity.status === 'in-progress' ? 'writing' : 'idle');
      prependActivity(activity, true);
      i++;
    }, 6000);
  }

  // ── Utilities ──────────────────────────────────────────
  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  function formatTimeAgo(dateStr) {
    const now = Date.now();
    const then = new Date(dateStr).getTime();
    const diff = Math.max(0, now - then);

    if (diff < 60000) return 'just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return `${Math.floor(diff / 86400000)}d ago`;
  }

  function formatDuration(ms) {
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${Math.floor(ms / 60000)}m ${Math.floor((ms % 60000) / 1000)}s`;
  }
})();
