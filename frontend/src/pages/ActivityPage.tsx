/**
 * Activity feed page.
 * Reference: AI_CONTEXT.md Section 12.1 (/activity)
 */
import { useQuery } from '@tanstack/react-query';
import { groupsApi } from '@/api';
import { useGroupStore } from '@/store/groupStore';
import { EmptyState } from '@/components/ui/empty-state';
import { Activity, Receipt, UserPlus, UserMinus, ArrowLeftRight, Upload, Pencil, Trash2 } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { motion, AnimatePresence } from 'framer-motion';

const actionIcons: Record<string, typeof Receipt> = {
  created_group: Activity,
  added_expense: Receipt,
  updated_expense: Pencil,
  deleted_expense: Trash2,
  added_member: UserPlus,
  removed_member: UserMinus,
  updated_member: Pencil,
  settled_debt: ArrowLeftRight,
  deleted_settlement: Trash2,
  imported_csv: Upload,
};

const actionLabels: Record<string, string> = {
  created_group: 'created the group',
  added_expense: 'added an expense',
  updated_expense: 'updated an expense',
  deleted_expense: 'deleted an expense',
  added_member: 'added a member',
  removed_member: 'removed a member',
  updated_member: 'updated membership',
  settled_debt: 'recorded a settlement',
  deleted_settlement: 'deleted a settlement',
  imported_csv: 'imported a CSV file',
};

export default function ActivityPage() {
  const { data: groups } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  const { selectedGroupId } = useGroupStore();

  const groupId = selectedGroupId || groups?.[0]?.id;

  const { data: activity, isLoading } = useQuery({
    queryKey: ['activity', groupId],
    queryFn: () => groupsApi.getActivity(groupId!),
    select: (res) => res.data.data,
    enabled: !!groupId,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-8 w-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h2 className="text-2xl font-bold">Activity</h2>

      {!activity?.length ? (
        <EmptyState
          icon={<Activity className="h-12 w-12" />}
          title="No activity yet"
          description="Actions like adding expenses and settling debts will show up here."
        />
      ) : (
        <div className="relative">
          {/* Timeline line */}
          <div className="absolute left-5 top-0 bottom-0 w-px bg-border" />

          <div className="space-y-1">
            <AnimatePresence>
              {activity.map((entry, index) => {
                const Icon = actionIcons[entry.action] ?? Activity;
                return (
                  <motion.div
                    key={entry.id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.05 }}
                    className="flex items-start gap-4 pl-1"
                  >
                  <div className="relative z-10 h-10 w-10 rounded-full bg-card border border-border flex items-center justify-center flex-shrink-0">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </div>
                  <div className="flex-1 py-2">
                    <p className="text-sm">
                      <span className="font-semibold">{entry.actor.name}</span>{' '}
                      <span className="text-muted-foreground">
                        {actionLabels[entry.action] ?? entry.action}
                      </span>
                    </p>
                    {entry.metadata && (
                      <p className="text-xs text-muted-foreground mt-0.5">
                        {(entry.metadata as Record<string, string>).description ??
                         (entry.metadata as Record<string, string>).member_name ??
                         (entry.metadata as Record<string, string>).file_name ?? ''}
                        {(entry.metadata as Record<string, string>).amount &&
                          ` · ₹${(entry.metadata as Record<string, string>).amount}`}
                      </p>
                    )}
                    <p className="text-[10px] text-muted-foreground/50 mt-0.5">
                      {formatDistanceToNow(new Date(entry.created_at), { addSuffix: true })}
                    </p>
                  </div>
                  </motion.div>
                );
              })}
            </AnimatePresence>
          </div>
        </div>
      )}
    </div>
  );
}
