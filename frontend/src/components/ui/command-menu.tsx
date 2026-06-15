import * as React from 'react';
import { useNavigate } from 'react-router-dom';
import { Command } from 'cmdk';
import { useAuthStore } from '@/store/authStore';
import {
  LayoutDashboard, Users, Receipt, ArrowLeftRight,
  Upload, Activity, LogOut, Sun, Moon, Search
} from 'lucide-react';

export function CommandMenu() {
  const [open, setOpen] = React.useState(false);
  const navigate = useNavigate();
  const { theme, toggleTheme, logout } = useAuthStore();

  React.useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setOpen((open) => !open);
      }
    };
    document.addEventListener('keydown', down);
    return () => document.removeEventListener('keydown', down);
  }, []);

  const runCommand = React.useCallback((command: () => void) => {
    setOpen(false);
    command();
  }, []);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-background/80 backdrop-blur-sm">
      <div className="fixed left-[50%] top-[20%] z-50 w-full max-w-lg translate-x-[-50%] p-4">
        <Command
          className="flex h-full w-full flex-col overflow-hidden rounded-xl border bg-popover text-popover-foreground shadow-2xl"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="flex items-center border-b px-3" cmdk-input-wrapper="">
            <Search className="mr-2 h-4 w-4 shrink-0 opacity-50" />
            <Command.Input
              autoFocus
              placeholder="Type a command or search..."
              className="flex h-11 w-full rounded-md bg-transparent py-3 text-sm outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50"
            />
          </div>
          <Command.List className="max-h-[300px] overflow-y-auto overflow-x-hidden p-2">
            <Command.Empty className="py-6 text-center text-sm">No results found.</Command.Empty>
            <Command.Group heading="Navigation" className="px-2 text-xs font-medium text-muted-foreground">
              <Command.Item
                onSelect={() => runCommand(() => navigate('/dashboard'))}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <LayoutDashboard className="mr-2 h-4 w-4" /> Dashboard
              </Command.Item>
              <Command.Item
                onSelect={() => runCommand(() => navigate('/groups'))}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <Users className="mr-2 h-4 w-4" /> Groups
              </Command.Item>
              <Command.Item
                onSelect={() => runCommand(() => navigate('/expenses'))}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <Receipt className="mr-2 h-4 w-4" /> Expenses
              </Command.Item>
              <Command.Item
                onSelect={() => runCommand(() => navigate('/settlements'))}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <ArrowLeftRight className="mr-2 h-4 w-4" /> Settlements
              </Command.Item>
              <Command.Item
                onSelect={() => runCommand(() => navigate('/import'))}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <Upload className="mr-2 h-4 w-4" /> Import CSV
              </Command.Item>
              <Command.Item
                onSelect={() => runCommand(() => navigate('/activity'))}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <Activity className="mr-2 h-4 w-4" /> Activity
              </Command.Item>
            </Command.Group>
            <Command.Group heading="Settings" className="px-2 text-xs font-medium text-muted-foreground mt-4">
              <Command.Item
                onSelect={() => runCommand(toggleTheme)}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                {theme === 'dark' ? <Sun className="mr-2 h-4 w-4" /> : <Moon className="mr-2 h-4 w-4" />}
                Toggle {theme === 'dark' ? 'Light' : 'Dark'} Mode
              </Command.Item>
              <Command.Item
                onSelect={() => runCommand(() => {
                  logout();
                  navigate('/login');
                })}
                className="relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none aria-selected:bg-accent aria-selected:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 mt-1"
              >
                <LogOut className="mr-2 h-4 w-4" /> Logout
              </Command.Item>
            </Command.Group>
          </Command.List>
        </Command>
      </div>
      {/* Backdrop click to close */}
      <div className="absolute inset-0 z-[-1]" onClick={() => setOpen(false)} />
    </div>
  );
}
