export interface Env {
  DB: D1Database;
  ANTHROPIC_API_KEY: string;
  STRIPE_SECRET_KEY?: string;
  LUMA_API_KEY?: string;
  ENVIRONMENT: string;
}

export interface Activity {
  id: number;
  agent: string;
  type: string;
  title: string;
  narrative: string;
  thinking: string;
  content_preview: string;
  status: string;
  metadata: string;
  created_at: string;
  duration_ms: number;
}

export interface AgentState {
  agent: string;
  state: "idle" | "thinking" | "searching" | "writing" | "sending" | "reviewing";
  current_task: string;
  updated_at: string;
}

export const AGENT_CONFIG = {
  research: {
    name: "Research",
    color: "#4a9eff",
    icon: "🔬",
    description: "Discovers AI alignment papers across arXiv, Semantic Scholar, and OpenAlex",
  },
  policy: {
    name: "Policy",
    color: "#a855f7",
    icon: "📜",
    description: "Drafts policy briefs and governance recommendations",
  },
  fundraising: {
    name: "Fundraising",
    color: "#22c55e",
    icon: "💚",
    description: "Manages donations, donor funnels, and outreach campaigns",
  },
  events: {
    name: "Events",
    color: "#f59e0b",
    icon: "✨",
    description: "Creates and manages events on Lu.ma",
  },
  comms: {
    name: "Communications",
    color: "#ec4899",
    icon: "📡",
    description: "Publishes blog posts, newsletters, and social media",
  },
  orchestrator: {
    name: "Orchestrator",
    color: "#6366f1",
    icon: "🧠",
    description: "Coordinates all agents and routes requests",
  },
} as const;
