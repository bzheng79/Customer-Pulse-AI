import { Client, ALERT_KEYWORDS } from "@/data/mockData";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  AlertTriangle, Clock, FileText, MessageSquare, Mail, Video,
  RefreshCw, ChevronDown, ChevronUp, Edit2, Save, Trash2, Archive,
} from "lucide-react";
import { useState, useEffect } from "react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";
import * as api from "@/services/api";
import { exportClientBriefPDF } from "@/utils/pdfExport";

interface Props {
  client: Client;
  onBack: () => void;
  onArchive: (id: string) => void;
  onDelete: (id: string) => void;
  onUpdateNotes: (id: string, notes: string) => void;
  onToggleAction: (clientId: string, actionId: string) => void;
  onRefresh?: () => void;
}

const sourceIcon = (source: string) => {
  switch (source) {
    case "slack": return <MessageSquare className="h-4 w-4 text-primary" />;
    case "gmail": return <Mail className="h-4 w-4 text-danger" />;
    case "zoom": return <Video className="h-4 w-4 text-primary" />;
    default: return <MessageSquare className="h-4 w-4 text-muted-foreground" />;
  }
};

const riskColor = (risk: string) => {
  switch (risk) {
    case "high": return "bg-danger/10 text-danger border-danger/20";
    case "medium": return "bg-warning/10 text-warning border-warning/20";
    case "low": return "bg-success/10 text-success border-success/20";
    default: return "";
  }
};

export function ClientDetail({ client, onBack, onArchive, onDelete, onUpdateNotes, onToggleAction, onRefresh }: Props) {
  const [summaryOpen, setSummaryOpen] = useState(true);
  const [editingNotes, setEditingNotes] = useState(false);
  const [notes, setNotes] = useState(client.pulse?.internalNotes || "");
  const [trendWindow, setTrendWindow] = useState<7 | 30 | 90>(30);
  const [trendData, setTrendData] = useState<{ date: string; score: number }[]>([]);
  const [manualText, setManualText] = useState("");
  const [manualSender, setManualSender] = useState("");
  const [manualSource, setManualSource] = useState("slack");
  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Fetch trend data from API
  useEffect(() => {
    async function fetchTrend() {
      try {
        const trend = await api.getClientTrend(client.id, trendWindow);
        // Fix date format for JavaScript Date parsing
        const fixedTrend = trend.map((item: { date: string; score: number }) => ({
          ...item,
          date: item.date.includes('T') ? item.date : item.date + 'T12:00:00'
        }));
        setTrendData(fixedTrend);
      } catch (err) {
        console.error("Failed to fetch trend:", err);
        // Fall back to empty data
        setTrendData([]);
      }
    }
    fetchTrend();
  }, [client.id, trendWindow]);

  // Update notes when client changes
  useEffect(() => {
    setNotes(client.pulse?.internalNotes || "");
  }, [client.pulse?.internalNotes]);

  const hasAlertKeywords = client.messages?.some((m) =>
    ALERT_KEYWORDS.some((kw) => m.content?.toLowerCase().includes(kw.toLowerCase()))
  ) || false;

  const handleRefresh = () => {
    if (onRefresh) {
      onRefresh();
    }
  };

  const handleSubmitMessage = async () => {
    if (!manualText.trim()) return;

    setSubmitting(true);
    try {
      await api.addManualMessage({
        client_id: client.id,
        source: manualSource as any,
        sender: manualSender || "Manual Entry",
        content: manualText,
      });
      setManualText("");
      setManualSender("");
      // Trigger refresh
      if (onRefresh) {
        onRefresh();
      }
    } catch (err) {
      console.error("Failed to add message:", err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-foreground">{client.name}</h1>
            <Badge variant="outline" className={riskColor(client.risk)}>
              {client.risk.toUpperCase()} RISK
            </Badge>
            {hasAlertKeywords && (
              <Badge variant="outline" className="bg-danger text-danger-foreground border-danger animate-pulse-glow">
                <AlertTriangle className="h-3 w-3 mr-1" /> ALERT
              </Badge>
            )}
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            {client.tier} • Owner: {client.owner} • Last updated: {client.pulse?.updatedAt ? new Date(client.pulse.updatedAt).toLocaleString() : "Never"}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" className="gap-1.5" onClick={handleRefresh}>
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </Button>
          <Button variant="outline" size="sm" className="gap-1.5" onClick={() => exportClientBriefPDF(client)}>
            <FileText className="h-3.5 w-3.5" /> Meeting Brief PDF
          </Button>
          <Button variant="outline" size="sm" className="gap-1.5" onClick={() => onArchive(client.id)}>
            <Archive className="h-3.5 w-3.5" />
          </Button>
          {!deleteConfirm ? (
            <Button variant="outline" size="sm" className="gap-1.5 text-danger hover:bg-danger/10" onClick={() => setDeleteConfirm(true)}>
              <Trash2 className="h-3.5 w-3.5" />
            </Button>
          ) : (
            <Button variant="destructive" size="sm" onClick={() => { onDelete(client.id); setDeleteConfirm(false); }}>
              Confirm Delete
            </Button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="pulse" className="w-full">
        <TabsList className="bg-muted">
          <TabsTrigger value="pulse">Current Pulse</TabsTrigger>
          <TabsTrigger value="trend">Trend & History</TabsTrigger>
          <TabsTrigger value="ingest">Manual Ingestion</TabsTrigger>
        </TabsList>

        {/* Current Pulse Tab */}
        <TabsContent value="pulse" className="space-y-4 mt-4">
          {/* AI Summary */}
          <Card>
            <CardHeader className="cursor-pointer" onClick={() => setSummaryOpen(!summaryOpen)}>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">AI Summary</CardTitle>
                {summaryOpen ? <ChevronUp className="h-4 w-4 text-muted-foreground" /> : <ChevronDown className="h-4 w-4 text-muted-foreground" />}
              </div>
            </CardHeader>
            {summaryOpen && (
              <CardContent>
                <p className="text-sm text-foreground leading-relaxed">
                  {client.pulse?.summary || "No pulse data available. Add messages to generate a pulse."}
                </p>
                <div className="flex gap-4 mt-4 text-xs text-muted-foreground">
                  <span>Slack: {client.pulse?.sourceStats?.slack || 0} msgs</span>
                  <span>Gmail: {client.pulse?.sourceStats?.gmail || 0} msgs</span>
                  <span>Zoom: {client.pulse?.sourceStats?.zoom || 0} calls</span>
                </div>
              </CardContent>
            )}
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Risks */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-warning" /> Risk Markers
                </CardTitle>
              </CardHeader>
              <CardContent>
                {!client.pulse?.risks || client.pulse.risks.length === 0 ? (
                  <p className="text-sm text-success">No active risks identified.</p>
                ) : (
                  <ul className="space-y-2">
                    {client.pulse.risks.map((risk, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm">
                        <div className="h-1.5 w-1.5 rounded-full bg-danger mt-2 shrink-0" />
                        <span className="text-foreground">{risk}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>

            {/* Action Items */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <Clock className="h-4 w-4 text-primary" /> Action Items
                </CardTitle>
              </CardHeader>
              <CardContent>
                {!client.pulse?.actionItems || client.pulse.actionItems.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No action items yet.</p>
                ) : (
                  <ul className="space-y-3">
                    {client.pulse.actionItems.map((item) => (
                      <li key={item.id} className="flex items-start gap-3">
                        <Checkbox
                          checked={item.status === "done"}
                          onCheckedChange={() => onToggleAction(client.id, item.id)}
                          className="mt-0.5"
                        />
                        <div className="min-w-0 flex-1">
                          <p className={`text-sm ${item.status === "done" ? "line-through text-muted-foreground" : "text-foreground"}`}>
                            {item.task}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {item.owner || "Unassigned"} • Due: {item.dueDate ? new Date(item.dueDate).toLocaleDateString() : "No due date"}
                          </p>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Internal Notes */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">Internal Notes</CardTitle>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    if (editingNotes) onUpdateNotes(client.id, notes);
                    setEditingNotes(!editingNotes);
                  }}
                >
                  {editingNotes ? <Save className="h-4 w-4" /> : <Edit2 className="h-4 w-4" />}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {editingNotes ? (
                <Textarea value={notes} onChange={(e) => setNotes(e.target.value)} className="min-h-[100px]" />
              ) : (
                <p className="text-sm text-foreground whitespace-pre-wrap">{notes || "No internal notes yet."}</p>
              )}
            </CardContent>
          </Card>

          {/* Recent Messages */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Recent Messages</CardTitle>
            </CardHeader>
            <CardContent>
              {!client.messages || client.messages.length === 0 ? (
                <p className="text-sm text-muted-foreground">No messages yet. Add messages manually or run the pipeline.</p>
              ) : (
                <div className="space-y-4">
                  {client.messages.map((msg) => (
                    <div key={msg.id} className="flex gap-3 p-3 rounded-lg bg-muted/50">
                      <div className="shrink-0 mt-0.5">{sourceIcon(msg.source)}</div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-sm font-medium text-foreground">{msg.sender}</span>
                          <Badge variant="outline" className="text-[10px] px-1.5 py-0">{msg.source}</Badge>
                          <span className="text-xs text-muted-foreground ml-auto">
                            {msg.timestamp ? new Date(msg.timestamp).toLocaleString() : ""}
                          </span>
                        </div>
                        <p className="text-sm text-muted-foreground">{msg.content}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Trend & History Tab */}
        <TabsContent value="trend" className="space-y-4 mt-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">Sentiment Trend</CardTitle>
                <div className="flex gap-1">
                  {([7, 30, 90] as const).map((w) => (
                    <Button
                      key={w}
                      variant={trendWindow === w ? "default" : "outline"}
                      size="sm"
                      onClick={() => setTrendWindow(w)}
                      className="text-xs h-7 px-3"
                    >
                      {w}D
                    </Button>
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="h-[300px]">
                {trendData.length === 0 ? (
                  <div className="flex items-center justify-center h-full text-muted-foreground">
                    No trend data available yet.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                      <XAxis
                        dataKey="date"
                        tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
                        tickFormatter={(v) => {
                          // Handle both "YYYY-MM-DD" and "YYYY-MM-DDTHH:MM:SS" formats
                          const dateStr = v.includes('T') ? v : v + 'T12:00:00';
                          const d = new Date(dateStr);
                          return isNaN(d.getTime()) ? v : d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
                        }}
                      />
                      <YAxis
                        domain={[0, 1]}
                        tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
                        tickFormatter={(v) => `${Math.round(v * 100)}%`}
                      />
                      <Tooltip
                        contentStyle={{
                          background: "hsl(var(--card))",
                          border: "1px solid hsl(var(--border))",
                          borderRadius: "8px",
                          fontSize: "12px",
                        }}
                        formatter={(value: number) => [`${Math.round(value * 100)}%`, "Sentiment"]}
                      />
                      <ReferenceLine y={0.5} stroke="hsl(var(--warning))" strokeDasharray="3 3" label={{ value: "Warning", fill: "hsl(var(--warning))", fontSize: 11 }} />
                      <Line
                        type="monotone"
                        dataKey="score"
                        stroke="hsl(var(--primary))"
                        strokeWidth={2}
                        dot={false}
                        activeDot={{ r: 4, fill: "hsl(var(--primary))" }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Manual Ingestion Tab */}
        <TabsContent value="ingest" className="space-y-4 mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Add Context Manually</CardTitle>
              <p className="text-sm text-muted-foreground">
                Paste a message, phone call notes, or any context to include in the next pulse analysis.
              </p>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-4">
                <div className="flex-1">
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Source</label>
                  <Select value={manualSource} onValueChange={setManualSource}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="slack">Slack</SelectItem>
                      <SelectItem value="gmail">Gmail</SelectItem>
                      <SelectItem value="zoom">Zoom</SelectItem>
                      <SelectItem value="phone">Phone Call</SelectItem>
                      <SelectItem value="other">Other</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="flex-1">
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Sender</label>
                  <Input
                    placeholder="e.g., John Smith"
                    value={manualSender}
                    onChange={(e) => setManualSender(e.target.value)}
                  />
                </div>
              </div>
              <div>
                <label className="text-sm font-medium text-foreground mb-1.5 block">Message Content</label>
                <Textarea
                  placeholder="Paste or type the message content here..."
                  value={manualText}
                  onChange={(e) => setManualText(e.target.value)}
                  className="min-h-[150px]"
                />
              </div>
              <Button
                className="gap-2"
                disabled={!manualText.trim() || submitting}
                onClick={handleSubmitMessage}
              >
                <MessageSquare className="h-4 w-4" />
                {submitting ? "Submitting..." : "Submit for Analysis"}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
