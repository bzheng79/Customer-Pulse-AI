export type RiskLevel = "low" | "medium" | "high";
export type ClientTier = "Enterprise" | "Growth" | "Startup";
export type ActionStatus = "open" | "done" | "cancelled";
export type MessageSource = "slack" | "gmail" | "zoom";

export interface ActionItem {
  id: string;
  task: string;
  owner: string;
  dueDate: string;
  status: ActionStatus;
}

export interface ClientMessage {
  id: string;
  source: MessageSource;
  sender: string;
  content: string;
  timestamp: string;
  threadId?: string;
}

export interface ClientPulse {
  summary: string;
  risks: string[];
  actionItems: ActionItem[];
  sentimentScore: number;
  internalNotes: string;
  updatedAt: string;
  sourceStats: Record<MessageSource, number>;
}

export interface Client {
  id: string;
  name: string;
  owner: string;
  tier: ClientTier;
  risk: RiskLevel;
  sentimentScore: number;
  lastContact: string;
  openActions: number;
  archived: boolean;
  keywords: string[];
  pulse: ClientPulse;
  messages: ClientMessage[];
}

export interface TrendPoint {
  date: string;
  score: number;
}

export const ALERT_KEYWORDS = ["churn", "cancel", "lawsuit", "urgent", "blocked", "delay", "ASAP", "concern", "disappointed", "escalate"];

const genTrend = (base: number, volatility: number, days: number): TrendPoint[] => {
  const points: TrendPoint[] = [];
  const now = new Date();
  let score = base;
  for (let i = days; i >= 0; i--) {
    const d = new Date(now);
    d.setDate(d.getDate() - i);
    score = Math.max(0, Math.min(1, score + (Math.random() - 0.5) * volatility));
    points.push({ date: d.toISOString().split("T")[0], score: Math.round(score * 100) / 100 });
  }
  return points;
};

export const CLIENT_TRENDS: Record<string, TrendPoint[]> = {
  "c1": genTrend(0.85, 0.06, 90),
  "c2": genTrend(0.4, 0.1, 90),
  "c3": genTrend(0.7, 0.08, 90),
  "c4": genTrend(0.55, 0.12, 90),
  "c5": genTrend(0.9, 0.04, 90),
  "c6": genTrend(0.3, 0.15, 90),
};

export const MOCK_CLIENTS: Client[] = [
  {
    id: "c1",
    name: "Acme Corp",
    owner: "Sarah Chen",
    tier: "Enterprise",
    risk: "low",
    sentimentScore: 0.87,
    lastContact: "2026-03-07",
    openActions: 2,
    archived: false,
    keywords: ["acme", "acmecorp"],
    pulse: {
      summary: "Acme Corp continues to show strong engagement. The Q1 review went well, and the team is excited about the upcoming product launch integration. Minor concerns about API rate limits were raised but quickly resolved.",
      risks: ["API rate limit concerns during peak hours"],
      actionItems: [
        { id: "a1", task: "Send updated API documentation", owner: "Sarah Chen", dueDate: "2026-03-12", status: "open" },
        { id: "a2", task: "Schedule Q2 planning call", owner: "Sarah Chen", dueDate: "2026-03-15", status: "open" },
        { id: "a3", task: "Resolve billing discrepancy", owner: "Finance", dueDate: "2026-03-08", status: "done" },
      ],
      sentimentScore: 0.87,
      internalNotes: "Key champion is VP of Eng (Mark Liu). Keep him in the loop on all major updates. Renewal coming up in June — start prep in April.",
      updatedAt: "2026-03-07T14:30:00Z",
      sourceStats: { slack: 45, gmail: 12, zoom: 3 },
    },
    messages: [
      { id: "m1", source: "slack", sender: "Mark Liu", content: "Hey team, the new dashboard feature is great! Our devs are loving the improved API response times.", timestamp: "2026-03-07T10:15:00Z" },
      { id: "m2", source: "gmail", sender: "Lisa Park", content: "Following up on the billing adjustment request from last week. Can we get an updated invoice?", timestamp: "2026-03-06T16:42:00Z" },
      { id: "m3", source: "zoom", sender: "Mark Liu", content: "Discussed Q1 metrics and roadmap alignment. Team is happy with current direction. Want to explore enterprise SSO.", timestamp: "2026-03-05T11:00:00Z" },
    ],
  },
  {
    id: "c2",
    name: "TechFlow Inc",
    owner: "James Park",
    tier: "Growth",
    risk: "high",
    sentimentScore: 0.35,
    lastContact: "2026-03-06",
    openActions: 5,
    archived: false,
    keywords: ["techflow"],
    pulse: {
      summary: "⚠️ ALERT: Keyword 'cancel' detected in recent communications. TechFlow is experiencing significant frustration with onboarding delays. Multiple escalation emails sent. Immediate attention required to prevent churn.",
      risks: ["Customer mentioned cancellation in Slack", "Onboarding delayed by 3 weeks", "Key stakeholder unresponsive to last 2 follow-ups", "Competitor evaluation mentioned"],
      actionItems: [
        { id: "a4", task: "Emergency call with CTO", owner: "James Park", dueDate: "2026-03-08", status: "open" },
        { id: "a5", task: "Escalate onboarding blocker to engineering", owner: "James Park", dueDate: "2026-03-08", status: "open" },
        { id: "a6", task: "Prepare retention offer", owner: "Sales Lead", dueDate: "2026-03-09", status: "open" },
        { id: "a7", task: "Send apology + timeline update", owner: "James Park", dueDate: "2026-03-08", status: "open" },
        { id: "a8", task: "Weekly check-in cadence", owner: "James Park", dueDate: "2026-03-10", status: "open" },
      ],
      sentimentScore: 0.35,
      internalNotes: "HIGH RISK. CTO (David Kim) is frustrated. They're evaluating Competitor X. Need exec involvement ASAP. Retention offer approved up to 20% discount.",
      updatedAt: "2026-03-06T09:15:00Z",
      sourceStats: { slack: 28, gmail: 22, zoom: 1 },
    },
    messages: [
      { id: "m4", source: "slack", sender: "David Kim", content: "This is unacceptable. We've been waiting 3 weeks for onboarding and still can't access the sandbox. We're seriously considering canceling.", timestamp: "2026-03-06T08:30:00Z" },
      { id: "m5", source: "gmail", sender: "David Kim", content: "I need to escalate this to your management. The delays are impacting our product launch timeline.", timestamp: "2026-03-05T17:20:00Z" },
      { id: "m6", source: "gmail", sender: "Amy Chen", content: "Can someone please provide an updated ETA? Our board meeting is next week.", timestamp: "2026-03-04T14:10:00Z" },
    ],
  },
  {
    id: "c3",
    name: "CloudNine Systems",
    owner: "Maria Santos",
    tier: "Enterprise",
    risk: "medium",
    sentimentScore: 0.62,
    lastContact: "2026-03-05",
    openActions: 3,
    archived: false,
    keywords: ["cloudnine", "c9"],
    pulse: {
      summary: "CloudNine is generally satisfied but has raised concerns about data migration timelines. The integration team is working through some edge cases. Sentiment has dipped from last month.",
      risks: ["Data migration timeline slipping", "Integration edge cases causing delays"],
      actionItems: [
        { id: "a9", task: "Provide migration status update", owner: "Maria Santos", dueDate: "2026-03-10", status: "open" },
        { id: "a10", task: "Fix edge case in CSV import", owner: "Engineering", dueDate: "2026-03-12", status: "open" },
        { id: "a11", task: "Schedule training session", owner: "Maria Santos", dueDate: "2026-03-14", status: "open" },
      ],
      sentimentScore: 0.62,
      internalNotes: "Migration is 70% complete. Main contact is CIO (Rachel Wong). She's pragmatic but expects timely updates.",
      updatedAt: "2026-03-05T16:45:00Z",
      sourceStats: { slack: 32, gmail: 18, zoom: 5 },
    },
    messages: [
      { id: "m7", source: "slack", sender: "Rachel Wong", content: "The migration is taking longer than expected. Can we get a revised timeline?", timestamp: "2026-03-05T14:20:00Z" },
      { id: "m8", source: "zoom", sender: "Rachel Wong", content: "Reviewed migration progress. 70% complete. Need to address CSV import edge cases before final cutover.", timestamp: "2026-03-03T10:00:00Z" },
    ],
  },
  {
    id: "c4",
    name: "DataBridge Analytics",
    owner: "Alex Rivera",
    tier: "Startup",
    risk: "medium",
    sentimentScore: 0.58,
    lastContact: "2026-03-04",
    openActions: 4,
    archived: false,
    keywords: ["databridge"],
    pulse: {
      summary: "DataBridge is in the early stages of adoption. The team is enthusiastic but resource-constrained. They need more hand-holding during setup. Some concerns about pricing at scale.",
      risks: ["Budget concerns at scale", "Limited internal technical resources"],
      actionItems: [
        { id: "a12", task: "Create custom onboarding guide", owner: "Alex Rivera", dueDate: "2026-03-11", status: "open" },
        { id: "a13", task: "Provide pricing projections for growth", owner: "Sales", dueDate: "2026-03-13", status: "open" },
        { id: "a14", task: "Weekly office hours enrollment", owner: "Alex Rivera", dueDate: "2026-03-09", status: "done" },
        { id: "a15", task: "Connect with their dev team lead", owner: "Alex Rivera", dueDate: "2026-03-10", status: "open" },
      ],
      sentimentScore: 0.58,
      internalNotes: "Small but high-potential account. CEO (Priya Sharma) is very hands-on. Could become a great case study.",
      updatedAt: "2026-03-04T11:20:00Z",
      sourceStats: { slack: 15, gmail: 8, zoom: 2 },
    },
    messages: [
      { id: "m9", source: "slack", sender: "Priya Sharma", content: "Love the product so far! Quick question — what happens to pricing when we hit 10k events/day?", timestamp: "2026-03-04T09:45:00Z" },
      { id: "m10", source: "gmail", sender: "Priya Sharma", content: "Attached our technical requirements doc. Would love to discuss feasibility this week.", timestamp: "2026-03-02T15:30:00Z" },
    ],
  },
  {
    id: "c5",
    name: "Pinnacle Health",
    owner: "Sarah Chen",
    tier: "Enterprise",
    risk: "low",
    sentimentScore: 0.92,
    lastContact: "2026-03-07",
    openActions: 1,
    archived: false,
    keywords: ["pinnacle", "pinnaclehealth"],
    pulse: {
      summary: "Pinnacle Health is our strongest advocate. They recently completed their annual review and are expanding usage to 3 new departments. Renewal confirmed with upsell opportunity.",
      risks: [],
      actionItems: [
        { id: "a16", task: "Prepare expansion proposal for 3 departments", owner: "Sarah Chen", dueDate: "2026-03-20", status: "open" },
      ],
      sentimentScore: 0.92,
      internalNotes: "Champion: CTO (Dr. James Liu). Potential case study candidate. Upsell to Enterprise Plus tier in Q2.",
      updatedAt: "2026-03-07T10:00:00Z",
      sourceStats: { slack: 60, gmail: 8, zoom: 6 },
    },
    messages: [
      { id: "m11", source: "slack", sender: "Dr. James Liu", content: "Great news — we got approval to roll out to Radiology, Cardiology, and Oncology departments!", timestamp: "2026-03-07T09:00:00Z" },
      { id: "m12", source: "zoom", sender: "Dr. James Liu", content: "Annual review completed. Very positive. Discussed expansion plans and timeline.", timestamp: "2026-03-06T14:00:00Z" },
    ],
  },
  {
    id: "c6",
    name: "NovaPay Solutions",
    owner: "James Park",
    tier: "Growth",
    risk: "high",
    sentimentScore: 0.28,
    lastContact: "2026-03-03",
    openActions: 6,
    archived: false,
    keywords: ["novapay"],
    pulse: {
      summary: "⚠️ ALERT: Keywords 'escalate' and 'disappointed' detected. NovaPay is experiencing critical issues with payment processing integration. Multiple outages reported. Executive escalation in progress.",
      risks: ["Payment processing integration failures", "3 outages in last 2 weeks", "Exec escalation to our VP of Sales", "Legal team CC'd on last email"],
      actionItems: [
        { id: "a17", task: "Root cause analysis for outages", owner: "Engineering", dueDate: "2026-03-08", status: "open" },
        { id: "a18", task: "VP-level apology call", owner: "VP Sales", dueDate: "2026-03-08", status: "open" },
        { id: "a19", task: "SLA credit calculation", owner: "Finance", dueDate: "2026-03-09", status: "open" },
        { id: "a20", task: "Dedicated support engineer assignment", owner: "James Park", dueDate: "2026-03-08", status: "open" },
        { id: "a21", task: "Daily status update emails", owner: "James Park", dueDate: "2026-03-08", status: "open" },
        { id: "a22", task: "Incident postmortem document", owner: "Engineering", dueDate: "2026-03-12", status: "open" },
      ],
      sentimentScore: 0.28,
      internalNotes: "CRITICAL ACCOUNT. CFO (Tom Martinez) is livid. Legal has been CC'd. Need VP involvement immediately. SLA breach confirmed — expect credit request.",
      updatedAt: "2026-03-03T18:00:00Z",
      sourceStats: { slack: 18, gmail: 35, zoom: 2 },
    },
    messages: [
      { id: "m13", source: "gmail", sender: "Tom Martinez", content: "I'm extremely disappointed with the service level. We've had 3 outages in 2 weeks affecting our payment processing. I'm escalating this to your leadership.", timestamp: "2026-03-03T17:30:00Z" },
      { id: "m14", source: "gmail", sender: "Legal Team", content: "Please refer to section 4.2 of our SLA agreement regarding service availability guarantees.", timestamp: "2026-03-03T16:00:00Z" },
      { id: "m15", source: "slack", sender: "Tom Martinez", content: "Another outage today. This is the third one. We need this resolved ASAP or we'll have to consider alternatives.", timestamp: "2026-03-02T11:15:00Z" },
    ],
  },
];
