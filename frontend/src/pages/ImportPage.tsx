/**
 * Import CSV page — upload, anomaly review queue, execution.
 * Reference: AI_CONTEXT.md Section 12.1 (/import)
 */
import { useState, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { groupsApi, importsApi } from '@/api';
import { useGroupStore } from '@/store/groupStore';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { cn, severityColor } from '@/lib/utils';
import {
  Upload, FileSpreadsheet, AlertTriangle, CheckCircle2,
  XCircle, ChevronDown, ChevronUp, Download, Play,
} from 'lucide-react';
import type { ImportJob } from '@/types';
import { motion } from 'framer-motion';

function StepTracker({ status }: { status: string }) {
  const steps = [
    { id: 'upload', label: 'Upload' },
    { id: 'processing', label: 'Processing' },
    { id: 'needs_review', label: 'Review Anomalies' },
    { id: 'execute', label: 'Execute' },
    { id: 'completed', label: 'Done' }
  ];

  let currentIndex = 0;
  if (status === 'processing') currentIndex = 1;
  else if (status === 'needs_review') currentIndex = 2;
  else if (status === 'completed') currentIndex = 4;

  return (
    <div className="flex items-center justify-between mb-6 px-2 relative">
      <div className="absolute left-0 right-0 top-4 h-0.5 bg-border -z-10" />
      {steps.map((step, index) => {
        const isActive = index <= currentIndex;
        return (
          <motion.div
            key={step.id}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.1 }}
            className="flex flex-col items-center gap-2 bg-background px-2"
          >
            <div className={cn(
              "h-8 w-8 rounded-full flex items-center justify-center text-sm font-bold border-2 transition-colors",
              isActive ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background text-muted-foreground"
            )}>
              {index + 1}
            </div>
            <span className={cn(
              "text-xs font-medium",
              isActive ? "text-foreground" : "text-muted-foreground"
            )}>
              {step.label}
            </span>
          </motion.div>
        );
      })}
    </div>
  );
}

export default function ImportPage() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [activeJob, setActiveJob] = useState<string | null>(null);

  const { data: groups } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  const { selectedGroupId } = useGroupStore();

  const groupId = selectedGroupId || groups?.[0]?.id;

  const uploadMutation = useMutation({
    mutationFn: (file: File) => importsApi.upload(groupId!, file),
    onSuccess: (res) => {
      const job = res.data.data;
      setActiveJob(job.id);
      toast.success(`Uploaded: ${job.total_rows} rows, ${job.anomaly_count} anomalies found.`);
    },
    onError: () => toast.error('Upload failed.'),
  });

  const handleUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file && groupId) {
      uploadMutation.mutate(file);
    }
  };
  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Import CSV</h2>
      </div>

      {/* Upload zone */}
      <Card className="border-dashed border-2 border-border hover:border-primary/30 transition-colors cursor-pointer" onClick={() => fileRef.current?.click()}>
        <CardContent className="py-12 flex flex-col items-center justify-center text-center">
          <div className="h-14 w-14 rounded-2xl bg-primary/10 flex items-center justify-center mb-4">
            <Upload className="h-7 w-7 text-primary" />
          </div>
          <h3 className="font-semibold mb-1">
            {uploadMutation.isPending ? 'Processing...' : 'Drop your CSV file here'}
          </h3>
          <p className="text-sm text-muted-foreground">
            or click to browse. Supports tab-separated and comma-separated files.
          </p>
          <input ref={fileRef} type="file" accept=".csv,.tsv,.txt" className="hidden" onChange={handleUpload} />
        </CardContent>
      </Card>

      {/* Active job */}
      {activeJob && <ImportJobPanel jobId={activeJob} groupId={groupId!} />}
    </div>
  );
}

function ImportJobPanel({ jobId }: { jobId: string; groupId: string }) {
  const queryClient = useQueryClient();
  const [expandedAnomaly, setExpandedAnomaly] = useState<string | null>(null);

  const { data: job } = useQuery({
    queryKey: ['import-job', jobId],
    queryFn: () => importsApi.getJob(jobId),
    select: (res) => res.data.data,
    refetchInterval: (query) => {
      const data = query.state.data as ImportJob | undefined;
      return data?.status === 'processing' ? 2000 : false;
    },
  });

  const { data: anomalies } = useQuery({
    queryKey: ['anomalies', jobId],
    queryFn: () => importsApi.getAnomalies(jobId),
    select: (res) => res.data.data,
    enabled: !!job && job.anomaly_count > 0,
  });

  const resolveMutation = useMutation({
    mutationFn: ({ anomalyId, action }: { anomalyId: string; action: string }) =>
      importsApi.resolveAnomaly(jobId, anomalyId, {
        action,
        approved_action: action === 'approved' ? undefined : undefined,
      }),
    onSuccess: () => {
      toast.success('Anomaly resolved.');
      queryClient.invalidateQueries({ queryKey: ['anomalies', jobId] });
      queryClient.invalidateQueries({ queryKey: ['import-job', jobId] });
    },
  });

  const executeMutation = useMutation({
    mutationFn: () => importsApi.execute(jobId),
    onSuccess: () => {
      toast.success('Import completed!');
      queryClient.invalidateQueries({ queryKey: ['import-job', jobId] });
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      queryClient.invalidateQueries({ queryKey: ['balances'] });
    },
    onError: () => toast.error('Execution failed. Resolve all anomalies first.'),
  });

  if (!job) return null;

  const statusColors: Record<string, string> = {
    pending: 'text-muted-foreground',
    processing: 'text-blue-500',
    needs_review: 'text-amber-500',
    completed: 'text-emerald-500',
    failed: 'text-red-500',
  };

  const pendingCount = anomalies?.filter((a) => a.status === 'pending').length ?? 0;

  return (
    <div className="space-y-4 animate-fade-in">
      <StepTracker status={job.status} />

      {/* Job status */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <FileSpreadsheet className="h-5 w-5 text-muted-foreground" />
              <div>
                <CardTitle className="text-base">{job.file_name}</CardTitle>
                <CardDescription>{job.total_rows} rows</CardDescription>
              </div>
            </div>
            <span className={cn('text-sm font-semibold capitalize', statusColors[job.status])}>
              {job.status.replace('_', ' ')}
            </span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-4 gap-4 text-center">
            <div>
              <p className="text-2xl font-bold">{job.total_rows}</p>
              <p className="text-xs text-muted-foreground">Total rows</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-amber-500">{job.anomaly_count}</p>
              <p className="text-xs text-muted-foreground">Anomalies</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-emerald-500">{job.imported_count}</p>
              <p className="text-xs text-muted-foreground">Imported</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-red-500">{job.rejected_count}</p>
              <p className="text-xs text-muted-foreground">Rejected</p>
            </div>
          </div>

          {job.status === 'needs_review' && pendingCount === 0 && (
            <div className="mt-4 flex gap-2">
              <Button onClick={() => executeMutation.mutate()} disabled={executeMutation.isPending}>
                <Play className="h-4 w-4 mr-2" />
                {executeMutation.isPending ? 'Executing...' : 'Execute Import'}
              </Button>
            </div>
          )}

          {job.status === 'completed' && (
            <div className="mt-4">
              <Button variant="outline" onClick={() => {
                importsApi.downloadReport(jobId).then((res) => {
                  const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = `import_report_${jobId}.json`;
                  a.click();
                  URL.revokeObjectURL(url);
                });
              }}>
                <Download className="h-4 w-4 mr-2" /> Download Report
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Anomaly list */}
      {anomalies && anomalies.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-500" />
              Anomalies ({pendingCount} pending)
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {anomalies.map((anomaly) => (
              <div key={anomaly.id} className={cn(
                'rounded-lg border p-3',
                anomaly.status === 'pending' ? 'border-border' : 'border-border/50 opacity-70'
              )}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className={cn(
                      'px-2 py-0.5 rounded-full text-[10px] font-bold border',
                      severityColor(anomaly.severity)
                    )}>
                      {anomaly.severity}
                    </span>
                    <span className="text-sm font-medium">
                      Row {anomaly.row_number}: {anomaly.anomaly_type.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    {anomaly.status === 'pending' ? (
                      <>
                        <Button
                          size="sm"
                          variant="outline"
                          className="h-7 text-xs text-emerald-500 hover:text-emerald-500"
                          onClick={() => resolveMutation.mutate({ anomalyId: anomaly.id, action: 'approved' })}
                        >
                          <CheckCircle2 className="h-3 w-3 mr-1" /> Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="h-7 text-xs text-red-500 hover:text-red-500"
                          onClick={() => resolveMutation.mutate({ anomalyId: anomaly.id, action: 'rejected' })}
                        >
                          <XCircle className="h-3 w-3 mr-1" /> Reject
                        </Button>
                      </>
                    ) : (
                      <span className={cn(
                        'text-xs font-medium capitalize',
                        anomaly.status === 'approved' ? 'text-emerald-500' : 'text-red-500'
                      )}>
                        {anomaly.status}
                      </span>
                    )}
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7"
                      onClick={() => setExpandedAnomaly(expandedAnomaly === anomaly.id ? null : anomaly.id)}
                    >
                      {expandedAnomaly === anomaly.id
                        ? <ChevronUp className="h-3 w-3" />
                        : <ChevronDown className="h-3 w-3" />}
                    </Button>
                  </div>
                </div>

                {/* Expanded details */}
                {expandedAnomaly === anomaly.id && (
                  <div className="mt-3 p-3 rounded bg-muted/50 text-xs space-y-1 animate-fade-in">
                    <p><span className="font-semibold">Suggested:</span> {anomaly.suggested_action.replace(/_/g, ' ')}</p>
                    {anomaly.raw_row && (
                      <div className="mt-2">
                        <p className="font-semibold mb-1">Raw data:</p>
                        <pre className="overflow-x-auto text-[10px]">
                          {JSON.stringify(anomaly.raw_row, null, 2)}
                        </pre>
                      </div>
                    )}
                    {anomaly.details && Object.keys(anomaly.details).length > 0 && (
                      <div className="mt-2">
                        <p className="font-semibold mb-1">Details:</p>
                        <pre className="overflow-x-auto text-[10px]">
                          {JSON.stringify(anomaly.details, null, 2)}
                        </pre>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
