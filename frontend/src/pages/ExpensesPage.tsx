/**
 * Expenses page — list expenses with add form.
 * Reference: AI_CONTEXT.md Section 12.1 (/expenses)
 */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { groupsApi, expensesApi } from '@/api';
import { useGroupStore } from '@/store/groupStore';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { EmptyState } from '@/components/ui/empty-state';
import { formatCurrency } from '@/lib/utils';
import { Receipt, Plus, Calendar, User2, Trash2 } from 'lucide-react';
import { format } from 'date-fns';
import { AddExpenseForm } from '@/components/features/expenses/AddExpenseForm';

export default function ExpensesPage() {
  const queryClient = useQueryClient();
  const [showAdd, setShowAdd] = useState(false);

  const { data: groups } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  const { selectedGroupId } = useGroupStore();
  const groupId = selectedGroupId || groups?.[0]?.id;

  const { data: expenses, isLoading } = useQuery({
    queryKey: ['expenses', groupId],
    queryFn: () => expensesApi.list(groupId!),
    select: (res) => res.data.data,
    enabled: !!groupId,
  });

  const deleteMutation = useMutation({
    mutationFn: (expenseId: string) => expensesApi.delete(groupId!, expenseId),
    onMutate: async (expenseId) => {
      await queryClient.cancelQueries({ queryKey: ['expenses', groupId] });
      const previousExpenses = queryClient.getQueryData(['expenses', groupId]);
      queryClient.setQueryData(['expenses', groupId], (old: any) => 
        old ? old.filter((e: any) => e.id !== expenseId) : []
      );
      return { previousExpenses };
    },
    onError: (_err, _newTodo, context) => {
      queryClient.setQueryData(['expenses', groupId], context?.previousExpenses);
      toast.error('Failed to delete expense.');
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      queryClient.invalidateQueries({ queryKey: ['balances'] });
    },
    onSuccess: () => toast.success('Expense deleted.'),
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-8 w-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Expenses</h2>
          <p className="text-sm text-muted-foreground mt-1">
            {groups?.find(g => g.id === groupId)?.name && `Group: ${groups.find(g => g.id === groupId)?.name}`}
          </p>
        </div>
        <Button onClick={() => setShowAdd(true)}>
          <Plus className="h-4 w-4 mr-2" /> Add Expense
        </Button>
      </div>

      {/* Add expense form */}
      {groupId && (
        <AddExpenseForm
          groupId={groupId}
          members={groups?.[0]?.members ?? []}
          open={showAdd}
          onOpenChange={setShowAdd}
        />
      )}

      {/* Expense list */}
      {!expenses?.length ? (
        <EmptyState
          icon={<Receipt className="h-12 w-12" />}
          title="No expenses yet"
          description="Add your first expense or import from CSV."
        />
      ) : (
        <div className="space-y-3">
          {expenses.map((expense) => (
            <Card key={expense.id} className="group hover:border-border transition-colors">
              <CardContent className="py-4 flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="h-10 w-10 rounded-xl bg-primary/10 flex items-center justify-center">
                    <Receipt className="h-5 w-5 text-primary" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-sm">{expense.description}</h3>
                    <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <User2 className="h-3 w-3" />
                        {expense.paid_by.name}
                      </span>
                      <span className="flex items-center gap-1">
                        <Calendar className="h-3 w-3" />
                        {format(new Date(expense.expense_date), 'MMM d, yyyy')}
                      </span>
                      <span className="px-1.5 py-0.5 rounded bg-muted text-[10px] font-medium uppercase">
                        {expense.split_type}
                      </span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <p className="font-bold">
                      {formatCurrency(
                        expense.total_amount,
                        expense.original_amount,
                        expense.original_currency,
                        expense.exchange_rate,
                      )}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {expense.participants.length} participant{expense.participants.length !== 1 ? 's' : ''}
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="opacity-0 group-hover:opacity-100 transition-opacity text-destructive"
                    onClick={(e) => {
                      e.preventDefault();
                      deleteMutation.mutate(expense.id);
                    }}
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

