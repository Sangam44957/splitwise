/**
 * Groups list page.
 * Reference: AI_CONTEXT.md Section 12.1 (/groups)
 */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { groupsApi } from '@/api';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { EmptyState } from '@/components/ui/empty-state';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { getInitials } from '@/lib/utils';
import { Users, Plus, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function GroupsPage() {
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');

  const { data: groups, isLoading } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  const createMutation = useMutation({
    mutationFn: () => groupsApi.create({ name: newName, description: newDesc }),
    onSuccess: () => {
      toast.success('Group created!');
      queryClient.invalidateQueries({ queryKey: ['groups'] });
      setShowCreate(false);
      setNewName('');
      setNewDesc('');
    },
    onError: () => toast.error('Failed to create group.'),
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
        <h2 className="text-2xl font-bold">Groups</h2>
        <Button onClick={() => setShowCreate(true)}>
          <Plus className="h-4 w-4 mr-2" /> New Group
        </Button>
      </div>

      {/* Create form */}
      <Dialog open={showCreate} onOpenChange={setShowCreate}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Create New Group</DialogTitle>
            <DialogDescription>Create a space to split expenses with friends or flatmates.</DialogDescription>
          </DialogHeader>
          <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate(); }} className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>Group Name</Label>
              <Input placeholder="e.g. Goa Trip" value={newName} onChange={(e) => setNewName(e.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Input placeholder="Optional context" value={newDesc} onChange={(e) => setNewDesc(e.target.value)} />
            </div>
            <DialogFooter>
              <Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
              <Button type="submit" disabled={createMutation.isPending}>
                {createMutation.isPending ? 'Creating...' : 'Create Group'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Group list */}
      {!groups?.length ? (
        <EmptyState
          icon={<Users className="h-12 w-12" />}
          title="No groups yet"
          description="Create a group to start splitting expenses with your flatmates."
        />
      ) : (
        <div className="grid gap-4">
          {groups.map((group) => (
            <Link key={group.id} to={`/groups/${group.id}`}>
              <Card className="hover:border-primary/30 transition-colors cursor-pointer group">
                <CardContent className="py-4 flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="h-10 w-10 rounded-xl bg-primary/10 flex items-center justify-center">
                      <Users className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <h3 className="font-semibold">{group.name}</h3>
                      <p className="text-sm text-muted-foreground">
                        {group.member_count} member{group.member_count !== 1 ? 's' : ''} · {group.currency}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    {/* Member avatars */}
                    <div className="flex -space-x-2">
                      {group.members?.slice(0, 4).map((m) => (
                        <div
                          key={m.id}
                          className="h-7 w-7 rounded-full bg-muted border-2 border-background flex items-center justify-center text-[10px] font-semibold"
                          title={m.user.name}
                        >
                          {getInitials(m.user.name)}
                        </div>
                      ))}
                      {(group.members?.length ?? 0) > 4 && (
                        <div className="h-7 w-7 rounded-full bg-muted border-2 border-background flex items-center justify-center text-[10px] font-semibold">
                          +{(group.members?.length ?? 0) - 4}
                        </div>
                      )}
                    </div>
                    <ArrowRight className="h-4 w-4 text-muted-foreground group-hover:text-primary transition-colors" />
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
