import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Format a number as Indian Rupees.
 * "₹46,845" or "₹46,845 (540 USD × 86.75)"
 */
export function formatINR(amount: string | number): string {
  const num = typeof amount === 'string' ? parseFloat(amount) : amount;
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(num);
}

/**
 * Format currency with original amount display (Section 9.4).
 */
export function formatCurrency(
  totalAmount: string,
  originalAmount?: string | null,
  originalCurrency?: string,
  exchangeRate?: string | null
): string {
  const formatted = formatINR(totalAmount);
  if (originalCurrency && originalCurrency !== 'INR' && originalAmount && exchangeRate) {
    return `${formatted} (${originalAmount} ${originalCurrency} × ${exchangeRate})`;
  }
  return formatted;
}

/**
 * Get initials from a name for avatar fallback.
 */
export function getInitials(name: string): string {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
}

/**
 * Anomaly severity color mapping.
 */
export function severityColor(severity: 'HIGH' | 'MEDIUM' | 'LOW'): string {
  switch (severity) {
    case 'HIGH': return 'text-red-500 bg-red-500/10 border-red-500/20';
    case 'MEDIUM': return 'text-amber-500 bg-amber-500/10 border-amber-500/20';
    case 'LOW': return 'text-blue-500 bg-blue-500/10 border-blue-500/20';
  }
}

/**
 * Balance color — positive is green (owed to you), negative is red (you owe).
 */
export function balanceColor(balance: string | number): string {
  const num = typeof balance === 'string' ? parseFloat(balance) : balance;
  if (num > 0) return 'text-emerald-500';
  if (num < 0) return 'text-red-500';
  return 'text-muted-foreground';
}
