/**
 * Group detail page — members, balances, explain balance drawer.
 * Reference: AI_CONTEXT.md Section 12.1 (/groups/:id)
 */
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { groupsApi, balancesApi, expensesApi } from '@/api';
import { useGroupStore } from '@/store/groupStore';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { formatINR, balanceColor, cn, getInitials } from '@/lib/utils';
import {
  Users, ArrowLeft, Receipt,
  TrendingUp, TrendingDown, ChevronsRight, ChevronRight, UserPlus, Trash2
} from 'lucide-react';
import { format } from 'date-fns';
import { useState, useEffect } from 'react';
import type { LedgerEntry, GroupMembership } from '@/types';
import { toast } from 'sonner';
import { motion, AnimatePresence } from 'framer-motion';

export default function GroupDetailPage() {
  const { groupId } = useParams<{ groupId: string }>();
  const [explainUser, setExplainUser] = useState<string | null>(null);
  const [showManageMembers, setShowManageMembers] = useState(false);
  const [newMemberId, setNewMemberId] = useState('');
  
  const { setSelectedGroupId } = useGroupStore();
  const queryClient = useQueryClient();

  useEffect(() => {
    if (groupId) {
      setSelectedGroupId(groupId);
    }
  }, [groupId, setSelectedGroupId]);

  const { data: group } = useQuery({
    queryKey: ['group', groupId],
    queryFn: () => groupsApi.get(groupId!),
    select: (res) => res.data.data,
    enabled: !!groupId,
  });

  const { data: balances } = useQuery({
    queryKey: ['balances', groupId],
    queryFn: () => balancesApi.getAll(groupId!),
    select: (res) => res.data.data,
    enabled: !!groupId,
  });

  const { data: recentExpenses } = useQuery({
    queryKey: ['expenses', groupId],
    queryFn: () => expensesApi.list(groupId!),
    select: (res) => res.data.data?.slice(0, 5),
    enabled: !!groupId,
  });

  const { data: explanation } = useQuery({
    queryKey: ['explain', groupId, explainUser],
    queryFn: () => balancesApi.explain(groupId!, explainUser!),
    select: (res) => res.data.data,
    enabled: !!groupId && !!explainUser,
  });

  const addMemberMutation = useMutation({
    mutationFn: () => groupsApi.addMember(groupId!, { user_id: newMemberId, joined_at: new Date().toISOString().split('T')[0] }),
    onSuccess: () => {
      toast.success('Member added');
      queryClient.invalidateQueries({ queryKey: ['group', groupId] });
      setNewMemberId('');
    },
    onError: () => toast.error('Failed to add member')
  });

  const removeMemberMutation = useMutation({
    mutationFn: (userId: string) => groupsApi.removeMember(groupId!, userId),
    onSuccess: () => {
      toast.success('Member removed');
      queryClient.invalidateQueries({ queryKey: ['group', groupId] });
    },
    onError: () => toast.error('Failed to remove member')
  });

  if (!group) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-8 w-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-5xl space-y-6 relative">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" asChild>
          <Link to="/groups"><ArrowLeft className="h-4 w-4" /></Link>
        </Button>
        <div>
          <h2 className="text-2xl font-bold">{group.name}</h2>
          <p className="text-sm text-muted-foreground">
            {group.description} · {group.currency} · {group.member_count} members
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Members & Balances */}
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Member Balances</CardTitle>
              <CardDescription>Click a member to see balance breakdown</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2">
              {balances?.map((b) => (
                <button
                  key={b.user_id}
                  className={cn(
                    'w-full flex items-center justify-between p-3 rounded-lg hover:bg-accent transition-colors text-left',
                    explainUser === b.user_id && 'bg-accent'
                  )}
                  onClick={() => setExplainUser(explainUser === b.user_id ? null : b.user_id)}
                >
                  <div className="flex items-center gap-3">
                    <div className="h-9 w-9 rounded-full bg-primary/10 flex items-center justify-center text-sm font-semibold text-primary">
                      {getInitials(b.user_name)}
                    </div>
                    <div>
                      <p className="font-medium text-sm">{b.user_name}</p>
                      <p className="text-xs text-muted-foreground">
                        {parseFloat(b.balance) > 0 ? 'is owed' : parseFloat(b.balance) < 0 ? 'owes' : 'settled'}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={cn('font-bold', balanceColor(b.balance))}>
                      {formatINR(b.balance)}
                    </span>
                    <ChevronRight className="h-4 w-4 text-muted-foreground" />
                  </div>
                </button>
              ))}
              {!balances?.length && (
                <p className="text-sm text-muted-foreground py-4 text-center">No balances yet — add some expenses!</p>
              )}
            </CardContent>
          </Card>

          {/* Balance explanation drawer */}
          <AnimatePresence>
            {explanation && explainUser && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                className="overflow-hidden"
              >
                <Card className="border-primary/20">
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <ChevronsRight className="h-4 w-4 text-primary" />
                  Balance Breakdown
                </CardTitle>
                <CardDescription>
                  Net: <span className={balanceColor(explanation.net_balance)}>
                    {formatINR(explanation.net_balance)}
                  </span>
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {explanation.entries.map((entry: LedgerEntry, i: number) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.05 }}
                      className="flex items-center justify-between py-2 border-b border-border/50 last:border-0"
                    >
                      <div className="flex items-center gap-3">
                        {entry.type === 'paid_for_others' || entry.type === 'received' ? (
                          <TrendingUp className="h-4 w-4 text-emerald-500" />
                        ) : (
                          <TrendingDown className="h-4 w-4 text-red-500" />
                        )}
                        <div>
                          <p className="text-sm font-medium">{entry.description}</p>
                          <p className="text-[10px] text-muted-foreground">{entry.date}</p>
                        </div>
                      </div>
                      <span className={cn(
                        'text-sm font-semibold',
                        parseFloat(entry.amount) >= 0 ? 'text-emerald-500' : 'text-red-500'
                      )}>
                        {parseFloat(entry.amount) >= 0 ? '+' : ''}{formatINR(entry.amount)}
                      </span>
                    </motion.div>
                  ))}
                  {!explanation.entries.length && (
                    <p className="text-sm text-muted-foreground text-center py-4">No entries yet</p>
                  )}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>

        {/* Right: Recent expenses + members list */}
        <div className="space-y-4">
          {/* Members */}
          <Card>
            <CardHeader className="pb-3 flex flex-row items-center justify-between">
              <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                <Users className="h-4 w-4" /> Members
              </CardTitle>
              <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => setShowManageMembers(!showManageMembers)}>
                <UserPlus className="h-3 w-3" />
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {showManageMembers && (
                <div className="flex gap-2 mb-4 animate-fade-in">
                  <Input 
                    placeholder="User ID (UUID)" 
                    value={newMemberId} 
                    onChange={e => setNewMemberId(e.target.value)} 
                    className="h-8 text-xs"
                  />
                  <Button size="sm" className="h-8" onClick={() => addMemberMutation.mutate()} disabled={!newMemberId || addMemberMutation.isPending}>Add</Button>
                </div>
              )}
              {group.members?.map((m: GroupMembership) => (
                <div key={m.id} className="flex items-center justify-between group">
                  <div className="flex items-center gap-2">
                    <div className="h-7 w-7 rounded-full bg-muted flex items-center justify-center text-[10px] font-semibold">
                      {getInitials(m.user.name)}
                    </div>
                    <span className="text-sm">{m.user.name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={cn(
                      'text-[10px] px-1.5 py-0.5 rounded',
                      m.left_at ? 'bg-red-500/10 text-red-500' : 'bg-emerald-500/10 text-emerald-500'
                    )}>
                      {m.left_at ? `Left ${format(new Date(m.left_at), 'MMM d')}` : 'Active'}
                    </span>
                    {showManageMembers && !m.left_at && (
                      <Button 
                        variant="ghost" 
                        size="icon" 
                        className="h-6 w-6 text-destructive hover:bg-destructive/10 hover:text-destructive opacity-0 group-hover:opacity-100 transition-opacity"
                        onClick={() => removeMemberMutation.mutate(m.user.id)}
                      >
                        <Trash2 className="h-3 w-3" />
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* Recent expenses */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                <Receipt className="h-4 w-4" /> Recent Expenses
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {recentExpenses?.map((exp) => (
                <div key={exp.id} className="flex items-center justify-between py-1">
                  <div>
                    <p className="text-sm font-medium">{exp.description}</p>
                    <p className="text-[10px] text-muted-foreground">
                      {exp.paid_by.name} · {format(new Date(exp.expense_date), 'MMM d')}
                    </p>
                  </div>
                  <span className="text-sm font-semibold">{formatINR(exp.total_amount)}</span>
                </div>
              ))}
              {!recentExpenses?.length && (
                <p className="text-sm text-muted-foreground text-center py-4">No expenses yet</p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
