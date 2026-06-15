import { useState, useMemo } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { expensesApi } from '@/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog';

export function AddExpenseForm({
  groupId,
  members,
  open,
  onOpenChange,
}: {
  groupId: string;
  members: Array<{ user: { id: string; name: string }, joined_at: string, left_at: string | null }>;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const queryClient = useQueryClient();
  const [desc, setDesc] = useState('');
  const [amount, setAmount] = useState('');
  const [currency, setCurrency] = useState('INR');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [paidBy, setPaidBy] = useState(members[0]?.user.id ?? '');
  const [splitType, setSplitType] = useState('equal');
  const [notes, setNotes] = useState('');

  // state for unequal/percentage/share
  const [shares, setShares] = useState<Record<string, string>>({});

  const activeMembers = useMemo(() => {
    return members.filter(m => {
      const joined = new Date(m.joined_at);
      const expDate = new Date(date);
      if (joined > expDate) return false;
      if (m.left_at) {
        const left = new Date(m.left_at);
        if (left < expDate) return false;
      }
      return true;
    });
  }, [members, date]);

  // Make sure paidBy is always valid if possible
  if (!activeMembers.find(m => m.user.id === paidBy) && activeMembers.length > 0) {
    setPaidBy(activeMembers[0].user.id);
  }

  const handleShareChange = (userId: string, val: string) => {
    setShares(prev => ({ ...prev, [userId]: val }));
  };

  const calculateParticipants = () => {
    const total = parseFloat(amount) || 0;
    if (splitType === 'equal') {
      const count = activeMembers.length;
      return activeMembers.map((m, i) => {
        let calc = total / count;
        if (i === 0) calc += total - (calc * count); // naive rounding correction
        return {
          user_id: m.user.id,
          calculated_amount: calc
        };
      });
    }
    
    return activeMembers.map(m => {
      const val = parseFloat(shares[m.user.id]) || 0;
      let calc = 0;
      if (splitType === 'unequal') {
        calc = val;
      } else if (splitType === 'percentage') {
        calc = (val / 100) * total;
      } else if (splitType === 'share') {
        const totalShares = Object.values(shares).reduce((acc, curr) => acc + (parseFloat(curr) || 0), 0) || 1;
        calc = (val / totalShares) * total;
      }
      return {
        user_id: m.user.id,
        share_value: val,
        calculated_amount: calc
      };
    });
  };

  const createMutation = useMutation({
    mutationFn: () => {
      const participants_data = calculateParticipants();
      
      // Basic validation
      const total = parseFloat(amount);
      if (splitType === 'unequal') {
        const sum = participants_data.reduce((acc, curr) => acc + curr.calculated_amount, 0);
        if (Math.abs(sum - total) > 0.01) throw new Error('Unequal split amounts must sum exactly to the total amount.');
      }
      if (splitType === 'percentage') {
        const sum = activeMembers.reduce((acc, m) => acc + (parseFloat(shares[m.user.id]) || 0), 0);
        if (Math.abs(sum - 100) > 0.01) throw new Error('Percentages must sum exactly to 100.');
      }

      return expensesApi.create(groupId, {
        description: desc,
        total_amount: amount,
        paid_by_id: paidBy,
        expense_date: date,
        split_type: splitType,
        original_currency: currency,
        notes: notes || undefined,
        participants_data,
      });
    },
    onSuccess: () => {
      toast.success('Expense added!');
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      queryClient.invalidateQueries({ queryKey: ['balances'] });
      onOpenChange(false);
      
      // Reset form
      setDesc('');
      setAmount('');
      setShares({});
    },
    onError: (err: any) => toast.error(err?.message || 'Failed to add expense.'),
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Add Expense</DialogTitle>
          <DialogDescription>Track a new expense and split it.</DialogDescription>
        </DialogHeader>
        <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate(); }} className="space-y-4 py-4">
          <div className="space-y-2">
            <Label>Description</Label>
            <Input placeholder="What for?" value={desc} onChange={(e) => setDesc(e.target.value)} required />
          </div>
          
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Amount</Label>
              <div className="flex gap-2">
                <Select value={currency} onValueChange={setCurrency}>
                  <SelectTrigger className="w-24 shrink-0"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="INR">INR</SelectItem>
                    <SelectItem value="USD">USD</SelectItem>
                  </SelectContent>
                </Select>
                <Input type="number" placeholder="0.00" value={amount} onChange={(e) => setAmount(e.target.value)} required min="0.01" step="0.01" />
              </div>
              {currency === 'USD' && <p className="text-xs text-muted-foreground">will be converted at ₹86.75/USD</p>}
            </div>
            <div className="space-y-2">
              <Label>Date</Label>
              <Input type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Paid By</Label>
              <Select value={paidBy} onValueChange={setPaidBy} required>
                <SelectTrigger><SelectValue placeholder="Select member" /></SelectTrigger>
                <SelectContent>
                  {activeMembers.map((m) => (
                    <SelectItem key={m.user.id} value={m.user.id}>{m.user.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Split Type</Label>
              <Select value={splitType} onValueChange={(val) => { setSplitType(val); setShares({}); }}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="equal">Equal</SelectItem>
                  <SelectItem value="unequal">Unequal</SelectItem>
                  <SelectItem value="percentage">Percentage</SelectItem>
                  <SelectItem value="share">By Share</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Participants Section */}
          <div className="space-y-2 border rounded-md p-3">
            <Label className="text-xs font-semibold uppercase text-muted-foreground">Split among {activeMembers.length} active members</Label>
            <div className="space-y-2 mt-2">
              {activeMembers.map(m => (
                <div key={m.user.id} className="flex items-center justify-between gap-4">
                  <span className="text-sm">{m.user.name}</span>
                  {splitType === 'equal' ? (
                    <span className="text-sm text-muted-foreground">
                      ~ {amount ? (parseFloat(amount) / activeMembers.length).toFixed(2) : '0.00'}
                    </span>
                  ) : (
                    <div className="flex items-center gap-2 max-w-[120px]">
                      <Input 
                        type="number" 
                        min="0"
                        step={splitType === 'share' ? '1' : '0.01'}
                        placeholder={splitType === 'percentage' ? '%' : splitType === 'share' ? 'shares' : 'amount'}
                        value={shares[m.user.id] || ''}
                        onChange={(e) => handleShareChange(m.user.id, e.target.value)}
                        required
                        className="h-8 text-sm"
                      />
                      {splitType === 'share' && shares[m.user.id] && (
                        <span className="text-xs text-muted-foreground w-12 text-right">
                          ({( (parseFloat(shares[m.user.id]) || 0) / (Object.values(shares).reduce((a,b)=>a+(parseFloat(b)||0),0) || 1) * parseFloat(amount || '0') ).toFixed(0)})
                        </span>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>Notes (Optional)</Label>
            <Input placeholder="Extra context" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>

          <DialogFooter>
            <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? 'Saving...' : 'Save Expense'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
