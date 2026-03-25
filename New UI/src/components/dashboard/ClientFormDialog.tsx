import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useState } from "react";
import { ClientTier } from "@/data/mockData";

interface Props {
  open: boolean;
  onClose: () => void;
  onSubmit: (data: { name: string; owner: string; tier: ClientTier; keywords: string[] }) => void;
}

export function ClientFormDialog({ open, onClose, onSubmit }: Props) {
  const [name, setName] = useState("");
  const [owner, setOwner] = useState("");
  const [tier, setTier] = useState<ClientTier>("Growth");
  const [keywords, setKeywords] = useState("");

  const handleSubmit = () => {
    if (!name.trim() || !owner.trim()) return;
    onSubmit({
      name: name.trim(),
      owner: owner.trim(),
      tier,
      keywords: keywords.split(",").map((k) => k.trim()).filter(Boolean),
    });
    setName("");
    setOwner("");
    setTier("Growth");
    setKeywords("");
    onClose();
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Add New Client</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <div>
            <label className="text-sm font-medium text-foreground mb-1.5 block">Client Name *</label>
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g., Acme Corp" />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground mb-1.5 block">Account Owner *</label>
            <Input value={owner} onChange={(e) => setOwner(e.target.value)} placeholder="e.g., Sarah Chen" />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground mb-1.5 block">Tier</label>
            <Select value={tier} onValueChange={(v) => setTier(v as ClientTier)}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="Enterprise">Enterprise</SelectItem>
                <SelectItem value="Growth">Growth</SelectItem>
                <SelectItem value="Startup">Startup</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="text-sm font-medium text-foreground mb-1.5 block">Keywords (comma-separated)</label>
            <Input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="e.g., acme, acmecorp" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={!name.trim() || !owner.trim()}>Add Client</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
