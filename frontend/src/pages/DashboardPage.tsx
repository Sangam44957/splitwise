/**
 * Dashboard — balance overview with chart.
 * Reference: AI_CONTEXT.md Section 12.1 (/dashboard)
 */
import { useQuery } from '@tanstack/react-query';
import { groupsApi, balancesApi } from '@/api';
import { useAuthStore } from '@/store/authStore';
import { useGroupStore } from '@/store/groupStore';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { EmptyState } from '@/components/ui/empty-state';
import { formatINR, balanceColor, cn } from '@/lib/utils';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { Users, TrendingUp, TrendingDown, Scale, Plus, ArrowRight, Receipt, Upload } from 'lucide-react';
import { Link } from 'react-router-dom';
import { ExchangeRatesWidget } from '@/components/features/ExchangeRatesWidget';

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);

  const { data: groupsData, isLoading: groupsLoading } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  const { selectedGroupId } = useGroupStore();

  const firstGroupId = selectedGroupId || groupsData?.[0]?.id;

  const { data: balances } = useQuery({
    queryKey: ['balances', firstGroupId],
    queryFn: () => balancesApi.getAll(firstGroupId!),
    select: (res) => res.data.data,
    enabled: !!firstGroupId,
  });

  const myBalance = balances?.find((b) => b.user_id === user?.id);
  const totalOwed = balances
    ?.filter((b) => parseFloat(b.balance) > 0)
    .reduce((sum, b) => sum + parseFloat(b.balance), 0) ?? 0;
  const totalOwing = balances
    ?.filter((b) => parseFloat(b.balance) < 0)
    .reduce((sum, b) => sum + Math.abs(parseFloat(b.balance)), 0) ?? 0;

  const chartData = balances?.map((b) => ({
    name: b.user_name,
    balance: parseFloat(b.balance),
  })) ?? [];

  if (groupsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-8 w-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!groupsData?.length) {
    return (
      <EmptyState
        icon={<Users className="h-12 w-12" />}
        title="No groups yet"
        description="Create your first group to start tracking shared expenses."
        action={
          <Button asChild>
            <Link to="/groups"><Plus className="h-4 w-4 mr-2" /> Create group</Link>
          </Button>
        }
      />
    );
  }

  return (
    <div className="space-y-6 max-w-6xl">
      {/* Welcome */}
      <div>
        <h2 className="text-2xl font-bold">Welcome, {user?.name} 👋</h2>
        <p className="text-muted-foreground mt-1">
          Here's your expense summary for{' '}
          <span className="font-medium text-foreground">
            {groupsData?.find(g => g.id === firstGroupId)?.name || groupsData[0].name}
          </span>
        </p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="border-border/50">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Your Balance</CardTitle>
            <Scale className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className={cn('text-2xl font-bold', balanceColor(myBalance?.balance ?? '0'))}>
              {formatINR(myBalance?.balance ?? '0')}
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {parseFloat(myBalance?.balance ?? '0') > 0
                ? 'Others owe you'
                : parseFloat(myBalance?.balance ?? '0') < 0
                  ? 'You owe others'
                  : 'All settled up!'}
            </p>
          </CardContent>
        </Card>

        <Card className="border-border/50">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Total Owed</CardTitle>
            <TrendingUp className="h-4 w-4 text-emerald-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-emerald-500">{formatINR(totalOwed)}</div>
            <p className="text-xs text-muted-foreground mt-1">By group members</p>
          </CardContent>
        </Card>

        <Card className="border-border/50">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Total Owing</CardTitle>
            <TrendingDown className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-500">{formatINR(totalOwing)}</div>
            <p className="text-xs text-muted-foreground mt-1">To group members</p>
          </CardContent>
        </Card>
      </div>

      {/* Balance chart */}
      <Card className="border-border/50">
        <CardHeader>
          <CardTitle className="text-base">Member Balances</CardTitle>
          <CardDescription>Positive = owed, Negative = owes</CardDescription>
        </CardHeader>
        <CardContent>
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={chartData} layout="vertical" margin={{ left: 20 }}>
                <XAxis type="number" tickFormatter={(v) => `₹${v.toLocaleString()}`} />
                <YAxis type="category" dataKey="name" width={80} />
                <Tooltip
                  formatter={(value: number) => [formatINR(value), 'Balance']}
                  contentStyle={{
                    background: 'hsl(var(--card))',
                    border: '1px solid hsl(var(--border))',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="balance" radius={[0, 4, 4, 0]}>
                  {chartData.map((entry, i) => (
                    <Cell
                      key={i}
                      fill={entry.balance >= 0 ? 'hsl(152, 69%, 48%)' : 'hsl(0, 84%, 60%)'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-muted-foreground py-8 text-center">No balance data yet</p>
          )}
        </CardContent>
      </Card>

      {/* Bottom section: Quick actions & Exchange rates */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-4">
          <h3 className="text-sm font-medium text-muted-foreground mb-3">Quick Actions</h3>
          <div className="flex gap-3">
            <Button asChild variant="outline">
              <Link to="/expenses">
                <Receipt className="h-4 w-4 mr-2" /> View Expenses
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/settlements">
                <ArrowRight className="h-4 w-4 mr-2" /> Settle Up
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/import">
                <Upload className="h-4 w-4 mr-2" /> Import CSV
              </Link>
            </Button>
          </div>
        </div>
        
        <div className="md:col-span-1">
          <ExchangeRatesWidget />
        </div>
      </div>
    </div>
  );
}


