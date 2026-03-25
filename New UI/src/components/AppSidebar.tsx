import { Search, LayoutDashboard, Users, Archive, Plus, Activity } from "lucide-react";
import { useState } from "react";
import { Client } from "@/data/mockData";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarFooter,
  SidebarSeparator,
} from "@/components/ui/sidebar";

interface AppSidebarProps {
  clients: Client[];
  selectedClientId: string | null;
  view: "portfolio" | "client";
  onSelectClient: (id: string) => void;
  onSelectPortfolio: () => void;
  onAddClient: () => void;
}

const riskColor = (risk: string) => {
  switch (risk) {
    case "high": return "bg-danger text-danger-foreground";
    case "medium": return "bg-warning text-warning-foreground";
    case "low": return "bg-success text-success-foreground";
    default: return "bg-muted text-muted-foreground";
  }
};

export function AppSidebar({ clients, selectedClientId, view, onSelectClient, onSelectPortfolio, onAddClient }: AppSidebarProps) {
  const [search, setSearch] = useState("");

  const activeClients = clients.filter((c) => !c.archived);
  const archivedClients = clients.filter((c) => c.archived);

  const filtered = activeClients
    .filter((c) => c.name.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => {
      const riskOrder = { high: 0, medium: 1, low: 2 };
      return riskOrder[a.risk] - riskOrder[b.risk];
    });

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader className="p-4">
        <div className="flex items-center gap-2 group-data-[collapsible=icon]:justify-center">
          <Activity className="h-6 w-6 text-sidebar-primary shrink-0" />
          <span className="font-bold text-lg text-sidebar-accent-foreground group-data-[collapsible=icon]:hidden">
            Pulse AI
          </span>
        </div>
        <div className="relative mt-3 group-data-[collapsible=icon]:hidden">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-sidebar-foreground/50" />
          <Input
            placeholder="Search clients..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-8 bg-sidebar-accent border-sidebar-border text-sidebar-accent-foreground placeholder:text-sidebar-foreground/40 h-9"
          />
        </div>
      </SidebarHeader>

      <SidebarContent className="scrollbar-thin">
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={view === "portfolio"}
                  onClick={onSelectPortfolio}
                  tooltip="Portfolio Overview"
                >
                  <LayoutDashboard className="h-4 w-4" />
                  <span>Portfolio Overview</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarSeparator />

        <SidebarGroup>
          <SidebarGroupLabel className="flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <Users className="h-3.5 w-3.5" />
              Clients ({filtered.length})
            </span>
            <button
              onClick={onAddClient}
              className="rounded p-0.5 hover:bg-sidebar-accent transition-colors group-data-[collapsible=icon]:hidden"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
          </SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {filtered.map((client) => (
                <SidebarMenuItem key={client.id}>
                  <SidebarMenuButton
                    isActive={selectedClientId === client.id && view === "client"}
                    onClick={() => onSelectClient(client.id)}
                    tooltip={client.name}
                    className="flex items-center justify-between"
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <div className={`h-2 w-2 rounded-full shrink-0 ${riskColor(client.risk)}`} />
                      <span className="truncate">{client.name}</span>
                    </div>
                    <Badge
                      variant="outline"
                      className={`text-[10px] px-1.5 py-0 shrink-0 border-0 group-data-[collapsible=icon]:hidden ${riskColor(client.risk)}`}
                    >
                      {Math.round(client.sentimentScore * 100)}
                    </Badge>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>

        {archivedClients.length > 0 && (
          <>
            <SidebarSeparator />
            <SidebarGroup>
              <SidebarGroupLabel>
                <Archive className="h-3.5 w-3.5 mr-1.5" />
                Archived ({archivedClients.length})
              </SidebarGroupLabel>
              <SidebarGroupContent>
                <SidebarMenu>
                  {archivedClients.map((client) => (
                    <SidebarMenuItem key={client.id}>
                      <SidebarMenuButton
                        onClick={() => onSelectClient(client.id)}
                        tooltip={client.name}
                        className="opacity-50"
                      >
                        <span className="truncate">{client.name}</span>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  ))}
                </SidebarMenu>
              </SidebarGroupContent>
            </SidebarGroup>
          </>
        )}
      </SidebarContent>

      <SidebarFooter className="group-data-[collapsible=icon]:hidden">
        <div className="text-xs text-sidebar-foreground/40 px-2 py-1">
          Phase-1 Prototype • v0.1
        </div>
      </SidebarFooter>
    </Sidebar>
  );
}
