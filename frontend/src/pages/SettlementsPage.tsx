/**
 * Settlements page — list + suggestions + record form.
 * Reference: AI_CONTEXT.md Section 12.1 (/settlements)
 */
import { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { groupsApi, settlementsApi } from '@/api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useGroupStore } from '@/store/groupStore';
import { EmptyState } from '@/components/ui/empty-state';
import { formatINR, getInitials } from '@/lib/utils';
import { ArrowRight, ArrowLeftRight, Plus, Lightbulb, Trash2 } from 'lucide-react';
import { format } from 'date-fns';
import type { SettlementSuggestion } from '@/types';

export default function SettlementsPage() {
  const queryClient = useQueryClient();
  const [showRecord, setShowRecord] = useState(false);
  const [prefill, setPrefill] = useState<{from: string, to: string, amount: string} | null>(null);

  const { data: groups } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  const { selectedGroupId } = useGroupStore();
  const groupId = selectedGroupId || groups?.[0]?.id;

  const { data: settlements } = useQuery({
    queryKey: ['settlements', groupId],
    queryFn: () => settlementsApi.list(groupId!),
    select: (res) => res.data.data,
    enabled: !!groupId,
  });

  const { data: suggestions } = useQuery({
    queryKey: ['suggestions', groupId],
    queryFn: () => settlementsApi.suggest(groupId!),
    select: (res) => res.data.data,
    enabled: !!groupId,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => settlementsApi.delete(groupId!, id),
    onMutate: async (id) => {
      await queryClient.cancelQueries({ queryKey: ['settlements', groupId] });
      const previousSettlements = queryClient.getQueryData(['settlements', groupId]);
      queryClient.setQueryData(['settlements', groupId], (old: any) =>
        old ? old.filter((s: any) => s.id !== id) : []
      );
      return { previousSettlements };
    },
    onError: (_err, _id, context) => {
      queryClient.setQueryData(['settlements', groupId], context?.previousSettlements);
      toast.error('Failed to delete settlement.');
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['settlements'] });
      queryClient.invalidateQueries({ queryKey: ['balances'] });
      queryClient.invalidateQueries({ queryKey: ['suggestions'] });
    },
    onSuccess: () => toast.success('Settlement deleted.'),
  });

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Settlements</h2>
        <Button onClick={() => setShowRecord(true)}>
          <Plus className="h-4 w-4 mr-2" /> Record Settlement
        </Button>
      </div>

      {/* Suggestions */}
      {suggestions && suggestions.length > 0 && (
        <Card className="border-amber-500/20 bg-amber-500/5">
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2">
              <Lightbulb className="h-4 w-4 text-amber-500" />
              <CardTitle className="text-base">Suggested Settlements</CardTitle>
            </div>
            <CardDescription>Minimum transfers to settle all debts</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {suggestions.map((s: SettlementSuggestion, i: number) => (
                <button
                  key={i}
                  className="w-full flex items-center gap-3 py-2 px-3 rounded-lg bg-background/50 hover:bg-background transition-colors text-left"
                  onClick={() => {
                    setPrefill({ from: s.from_id, to: s.to_id, amount: s.amount });
                    setShowRecord(true);
                  }}
                >
                  <div className="h-7 w-7 rounded-full bg-red-500/10 flex items-center justify-center text-xs font-semibold text-red-500 shrink-0">
                    {getInitials(s.from_name)}
                  </div>
                  <span className="text-sm font-medium">{s.from_name}</span>
                  <ArrowRight className="h-4 w-4 text-muted-foreground" />
                  <div className="h-7 w-7 rounded-full bg-emerald-500/10 flex items-center justify-center text-xs font-semibold text-emerald-500">
                    {getInitials(s.to_name)}
                  </div>
                  <span className="text-sm font-medium">{s.to_name}</span>
                  <span className="ml-auto font-bold text-sm">{formatINR(s.amount)}</span>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Record form */}
      {showRecord && groupId && groups && (
        <RecordSettlementForm
          groupId={groupId}
          members={groups.find(g => g.id === groupId)?.members ?? []}
          prefill={prefill}
          onClose={() => {
            setShowRecord(false);
            setPrefill(null);
          }}
        />
      )}

      {/* Settlement list */}
      {!settlements?.length ? (
        <EmptyState
          icon={<ArrowLeftRight className="h-12 w-12" />}
          title="No settlements yet"
          description="Record a payment when someone settles their debt."
        />
      ) : (
        <div className="space-y-3">
          {settlements.map((s) => (
            <Card key={s.id} className="group hover:border-border transition-colors">
              <CardContent className="py-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-2">
                    <div className="h-8 w-8 rounded-full bg-muted flex items-center justify-center text-xs font-semibold">
                      {getInitials(s.paid_by.name)}
                    </div>
                    <ArrowRight className="h-4 w-4 text-muted-foreground" />
                    <div className="h-8 w-8 rounded-full bg-muted flex items-center justify-center text-xs font-semibold">
                      {getInitials(s.paid_to.name)}
                    </div>
                  </div>
                  <div>
                    <p className="text-sm font-medium">
                      {s.paid_by.name} → {s.paid_to.name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {format(new Date(s.settled_at), 'MMM d, yyyy')}
                      {s.notes && ` · ${s.notes}`}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold text-emerald-500">{formatINR(s.amount)}</span>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="opacity-0 group-hover:opacity-100 text-destructive"
                    onClick={() => deleteMutation.mutate(s.id)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function RecordSettlementForm({
  groupId,
  members,
  prefill,
  onClose,
}: {
  groupId: string;
  members: Array<{ user: { id: string; name: string } }>;
  prefill: {from: string, to: string, amount: string} | null;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [from, setFrom] = useState(prefill?.from ?? members[0]?.user.id ?? '');
  const [to, setTo] = useState(prefill?.to ?? members[1]?.user.id ?? '');
  const [amount, setAmount] = useState(prefill?.amount ?? '');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);

  useEffect(() => {
    if (prefill) {
      setFrom(prefill.from);
      setTo(prefill.to);
      setAmount(prefill.amount);
    }
  }, [prefill]);

  const createMutation = useMutation({
    mutationFn: () =>
      settlementsApi.create(groupId, {
        paid_by_id: from,
        paid_to_id: to,
        amount,
        settled_at: date,
      }),
    onSuccess: () => {
      toast.success('Settlement recorded!');
      queryClient.invalidateQueries({ queryKey: ['settlements'] });
      queryClient.invalidateQueries({ queryKey: ['balances'] });
      queryClient.invalidateQueries({ queryKey: ['suggestions'] });
      onClose();
    },
    onError: () => toast.error('Failed to record settlement.'),
  });

  return (
    <Card className="border-primary/20 animate-fade-in">
      <CardHeader>
        <CardTitle className="text-base">Record Settlement</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate(); }} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">From</Label>
              <Select value={from} onValueChange={setFrom}>
                <SelectTrigger className="h-9">
                  <SelectValue placeholder="Select user" />
                </SelectTrigger>
                <SelectContent>
                  {members.map((m) => (
                    <SelectItem key={m.user.id} value={m.user.id}>{m.user.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1">
              <Label className="text-xs text-muted-foreground">To</Label>
              <Select value={to} onValueChange={setTo}>
                <SelectTrigger className="h-9">
                  <SelectValue placeholder="Select user" />
                </SelectTrigger>
                <SelectContent>
                  {members.map((m) => (
                    <SelectItem key={m.user.id} value={m.user.id}>{m.user.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input
              type="number"
              placeholder="Amount (₹)"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
              min="0.01"
              step="0.01"
            />
            <Input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              required
            />
          </div>
          <div className="flex gap-2">
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? 'Recording...' : 'Record'}
            </Button>
            <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
