import { Client } from "@/data/mockData";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Users, TrendingUp, AlertTriangle, CheckCircle2, ArrowUpDown, FileText } from "lucide-react";
import { useState } from "react";
import { exportPortfolioPDF } from "@/utils/pdfExport";

interface Props {
  clients: Client[];
  onSelectClient: (id: string) => void;
}

type SortKey = "name" | "sentiment" | "risk" | "lastContact" | "openActions";

const riskBadge = (risk: string) => {
  const styles: Record<string, string> = {
    high: "bg-danger/10 text-danger border-danger/20",
    medium: "bg-warning/10 text-warning border-warning/20",
    low: "bg-success/10 text-success border-success/20",
  };
  return styles[risk] || "";
};

const tierBadge = (tier: string) => {
  const styles: Record<string, string> = {
    Enterprise: "bg-primary/10 text-primary border-primary/20",
    Growth: "bg-chart-5/10 text-[hsl(262,83%,58%)] border-[hsl(262,83%,58%)]/20",
    Startup: "bg-muted text-muted-foreground border-border",
  };
  return styles[tier] || "";
};

export function PortfolioOverview({ clients, onSelectClient }: Props) {
  const [sortKey, setSortKey] = useState<SortKey>("risk");
  const [sortAsc, setSortAsc] = useState(true);

  const active = clients.filter((c) => !c.archived);
  const avgSentiment = active.reduce((s, c) => s + c.sentimentScore, 0) / active.length;
  const highRisk = active.filter((c) => c.risk === "high").length;
  const totalActions = active.reduce((s, c) => s + c.openActions, 0);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortAsc(!sortAsc);
    else { setSortKey(key); setSortAsc(true); }
  };

  const sorted = [...active].sort((a, b) => {
    const dir = sortAsc ? 1 : -1;
    switch (sortKey) {
      case "name": return a.name.localeCompare(b.name) * dir;
      case "sentiment": return (a.sentimentScore - b.sentimentScore) * dir;
      case "risk": {
        const o: Record<string, number> = { high: 0, medium: 1, low: 2 };
        return (o[a.risk] - o[b.risk]) * dir;
      }
      case "lastContact": {
        const aTime = a.lastContact ? new Date(a.lastContact).getTime() : 0;
        const bTime = b.lastContact ? new Date(b.lastContact).getTime() : 0;
        return (aTime - bTime) * dir;
      }
      case "openActions": return (a.openActions - b.openActions) * dir;
      default: return 0;
    }
  });

  const SortHeader = ({ label, sortKeyVal }: { label: string; sortKeyVal: SortKey }) => (
    <button
      onClick={() => toggleSort(sortKeyVal)}
      className="flex items-center gap-1 hover:text-foreground transition-colors text-xs font-medium uppercase tracking-wider text-muted-foreground"
    >
      {label}
      <ArrowUpDown className="h-3 w-3" />
    </button>
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Portfolio Overview</h1>
          <p className="text-sm text-muted-foreground mt-1">Multi-client health assessment at a glance</p>
        </div>
        <Button variant="outline" size="sm" className="gap-2" onClick={() => exportPortfolioPDF(clients)}>
          <FileText className="h-4 w-4" />
          Export PDF
        </Button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="border-border">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Total Clients</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-foreground">{active.length}</div>
          </CardContent>
        </Card>
        <Card className="border-border">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Avg Sentiment</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-foreground">{Math.round(avgSentiment * 100)}%</div>
            <div className="w-full bg-muted rounded-full h-2 mt-2">
              <div className="bg-primary rounded-full h-2 transition-all" style={{ width: `${avgSentiment * 100}%` }} />
            </div>
          </CardContent>
        </Card>
        <Card className="border-danger/20">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">High Risk</CardTitle>
            <AlertTriangle className="h-4 w-4 text-danger" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-danger">{highRisk}</div>
          </CardContent>
        </Card>
        <Card className="border-border">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Open Actions</CardTitle>
            <CheckCircle2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-foreground">{totalActions}</div>
          </CardContent>
        </Card>
      </div>

      {/* Client Health Matrix */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Client Health Matrix</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto" id="portfolio-table">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-4"><SortHeader label="Client" sortKeyVal="name" /></th>
                  <th className="text-left py-3 px-4 hidden sm:table-cell">Tier</th>
                  <th className="text-left py-3 px-4"><SortHeader label="Sentiment" sortKeyVal="sentiment" /></th>
                  <th className="text-left py-3 px-4"><SortHeader label="Risk" sortKeyVal="risk" /></th>
                  <th className="text-left py-3 px-4 hidden md:table-cell"><SortHeader label="Actions" sortKeyVal="openActions" /></th>
                  <th className="text-left py-3 px-4 hidden lg:table-cell"><SortHeader label="Last Contact" sortKeyVal="lastContact" /></th>
                  <th className="text-left py-3 px-4 hidden lg:table-cell">Owner</th>
                </tr>
              </thead>
              <tbody>
                {sorted.map((client) => (
                  <tr
                    key={client.id}
                    onClick={() => onSelectClient(client.id)}
                    className="border-b border-border/50 hover:bg-muted/50 cursor-pointer transition-colors"
                  >
                    <td className="py-3 px-4">
                      <span className="font-medium text-foreground">{client.name}</span>
                    </td>
                    <td className="py-3 px-4 hidden sm:table-cell">
                      <Badge variant="outline" className={tierBadge(client.tier)}>{client.tier}</Badge>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-3">
                        <div className="w-16 bg-muted rounded-full h-2">
                          <div
                            className={`rounded-full h-2 transition-all ${
                              client.sentimentScore >= 0.7 ? "bg-success" : client.sentimentScore >= 0.5 ? "bg-warning" : "bg-danger"
                            }`}
                            style={{ width: `${client.sentimentScore * 100}%` }}
                          />
                        </div>
                        <span className="text-sm font-mono text-muted-foreground">{Math.round(client.sentimentScore * 100)}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant="outline" className={riskBadge(client.risk)}>
                        {client.risk.toUpperCase()}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 hidden md:table-cell">
                      <span className={`font-mono text-sm ${client.openActions > 3 ? "text-danger font-medium" : "text-muted-foreground"}`}>
                        {client.openActions}
                      </span>
                    </td>
                    <td className="py-3 px-4 hidden lg:table-cell text-sm text-muted-foreground">
                      {client.lastContact ? new Date(client.lastContact).toLocaleDateString() : "N/A"}
                    </td>
                    <td className="py-3 px-4 hidden lg:table-cell text-sm text-muted-foreground">
                      {client.owner}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
