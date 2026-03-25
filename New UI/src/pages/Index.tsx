import { useState, useEffect, useCallback } from "react";
import { SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { AppSidebar } from "@/components/AppSidebar";
import { PortfolioOverview } from "@/components/dashboard/PortfolioOverview";
import { ClientDetail } from "@/components/dashboard/ClientDetail";
import { ClientFormDialog } from "@/components/dashboard/ClientFormDialog";
import * as api from "@/services/api";
import { Client, ClientTier, RiskLevel, ActionStatus } from "@/data/mockData";

// Convert API response to Client format
function convertToClient(apiClient: any): Client {
  return {
    id: apiClient.id,
    name: apiClient.name,
    owner: apiClient.owner || "",
    tier: (apiClient.tier === "Enterprise" || apiClient.tier === "Growth" || apiClient.tier === "Startup")
      ? apiClient.tier as ClientTier
      : "Growth" as ClientTier,
    risk: (apiClient.risk === "high" || apiClient.risk === "medium" || apiClient.risk === "low")
      ? apiClient.risk as RiskLevel
      : "low" as RiskLevel,
    sentimentScore: Number(apiClient.sentimentScore) || 0.5,
    lastContact: apiClient.lastContact || "",
    openActions: Number(apiClient.openActions) || 0,
    archived: Boolean(apiClient.archived),
    keywords: apiClient.keywords || [],
    pulse: apiClient.pulse ? {
      summary: apiClient.pulse.summary || "",
      risks: apiClient.pulse.risks || [],
      actionItems: (apiClient.pulse.action_items || apiClient.pulse.actionItems || []).map((item: any, idx: number) => ({
        id: item.id || `a${idx + 1}`,
        task: item.task || "",
        owner: item.owner || "",
        dueDate: item.due_date || item.dueDate || "",
        status: (item.status === "open" || item.status === "done" || item.status === "cancelled")
          ? item.status as ActionStatus
          : "open" as ActionStatus,
      })),
      sentimentScore: Number(apiClient.pulse.sentiment_score || apiClient.pulse.sentimentScore) || 0.5,
      internalNotes: apiClient.pulse.internal_notes || apiClient.pulse.internalNotes || "",
      updatedAt: apiClient.pulse.updated_at || apiClient.pulse.updatedAt || new Date().toISOString(),
      sourceStats: apiClient.pulse.source_stats || apiClient.pulse.sourceStats || { slack: 0, gmail: 0, zoom: 0 },
    } : null,
    messages: (apiClient.messages || []).map((msg: any, idx: number) => ({
      id: msg.id || `m${idx + 1}`,
      source: msg.source || "slack",
      sender: msg.sender || "",
      content: msg.content || msg.content_text || "",
      timestamp: msg.timestamp || "",
      threadId: msg.threadId || msg.thread_id || undefined,
    })),
  };
}

const Index = () => {
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"portfolio" | "client">("portfolio");
  const [selectedClientId, setSelectedClientId] = useState<string | null>(null);
  const [showAddClient, setShowAddClient] = useState(false);

  // Fetch clients from API
  const fetchClients = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const apiClients = await api.getClients();
      setClients(apiClients.map(convertToClient));
    } catch (err) {
      console.error("Failed to fetch clients:", err);
      setError(err instanceof Error ? err.message : "Failed to fetch clients");
    } finally {
      setLoading(false);
    }
  }, []);

  // Initial fetch
  useEffect(() => {
    fetchClients();
  }, [fetchClients]);

  const selectedClient = clients.find((c) => c.id === selectedClientId) || null;

  const handleSelectClient = (id: string) => {
    setSelectedClientId(id);
    setView("client");
  };

  const handleArchive = async (id: string) => {
    try {
      await api.archiveClient(id);
      await fetchClients();
      setView("portfolio");
    } catch (err) {
      console.error("Failed to archive client:", err);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteClient(id);
      await fetchClients();
      setView("portfolio");
    } catch (err) {
      console.error("Failed to delete client:", err);
    }
  };

  const handleUpdateNotes = async (id: string, notes: string) => {
    try {
      await api.updateInternalNotes({ client_id: id, notes });
      // Update local state
      setClients((prev) => prev.map((c) =>
        c.id === id ? { ...c, pulse: { ...c.pulse, internalNotes: notes } } : c
      ));
    } catch (err) {
      console.error("Failed to update notes:", err);
    }
  };

  const handleToggleAction = async (clientId: string, actionId: string) => {
    const client = clients.find((c) => c.id === clientId);
    if (!client || !client.pulse) return;

    const action = client.pulse.actionItems.find((a) => a.id === actionId);
    if (!action) return;

    const newStatus = action.status === "done" ? "open" : "done";

    try {
      await api.updateActionItem({
        client_id: clientId,
        action_id: actionId,
        status: newStatus,
      });

      // Update local state
      setClients((prev) => prev.map((c) =>
        c.id === clientId
          ? {
              ...c,
              pulse: {
                ...c.pulse,
                actionItems: c.pulse.actionItems.map((a) =>
                  a.id === actionId ? { ...a, status: newStatus } : a
                ),
              },
              openActions: c.pulse.actionItems.filter((a) =>
                a.id === actionId ? newStatus === "open" : a.status === "open"
              ).length,
            }
          : c
      ));
    } catch (err) {
      console.error("Failed to update action item:", err);
    }
  };

  const handleAddClient = async (data: { name: string; owner: string; tier: ClientTier; keywords: string[] }) => {
    try {
      await api.createClient({
        name: data.name,
        owner: data.owner,
        tier: data.tier,
        keywords: data.keywords,
      });
      await fetchClients();
      setShowAddClient(false);
    } catch (err) {
      console.error("Failed to create client:", err);
    }
  };

  const handleRefresh = async () => {
    try {
      setLoading(true);
      await api.runPipeline();
      await fetchClients();
    } catch (err) {
      console.error("Failed to run pipeline:", err);
    }
  };

  const handleRefreshClient = async (clientId: string) => {
    try {
      await api.refreshClientPulse(clientId);
      await fetchClients();
    } catch (err) {
      console.error("Failed to refresh client pulse:", err);
    }
  };

  if (loading && clients.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <SidebarProvider>
      <div className="min-h-screen flex w-full">
        <AppSidebar
          clients={clients}
          selectedClientId={selectedClientId}
          view={view}
          onSelectClient={handleSelectClient}
          onSelectPortfolio={() => setView("portfolio")}
          onAddClient={() => setShowAddClient(true)}
        />
        <div className="flex-1 flex flex-col min-w-0">
          <header className="h-14 flex items-center border-b border-border px-4 bg-card shrink-0">
            <SidebarTrigger className="mr-3" />
            <h2 className="text-sm font-medium text-muted-foreground">
              {view === "portfolio" ? "Dashboard" : selectedClient?.name || ""}
            </h2>
            <button
              onClick={handleRefresh}
              className="ml-auto text-sm text-muted-foreground hover:text-foreground"
              disabled={loading}
            >
              {loading ? "Refreshing..." : "Refresh Data"}
            </button>
          </header>
          <main className="flex-1 overflow-auto p-6">
            {error && (
              <div className="bg-destructive/10 border border-destructive text-destructive px-4 py-2 rounded mb-4">
                {error}
              </div>
            )}
            {view === "portfolio" ? (
              <PortfolioOverview clients={clients} onSelectClient={handleSelectClient} />
            ) : selectedClient ? (
              <ClientDetail
                client={selectedClient}
                onBack={() => setView("portfolio")}
                onArchive={handleArchive}
                onDelete={handleDelete}
                onUpdateNotes={handleUpdateNotes}
                onToggleAction={handleToggleAction}
                onRefresh={() => handleRefreshClient(selectedClient.id)}
              />
            ) : null}
          </main>
        </div>
      </div>
      <ClientFormDialog
        open={showAddClient}
        onClose={() => setShowAddClient(false)}
        onSubmit={handleAddClient}
      />
    </SidebarProvider>
  );
};

export default Index;
