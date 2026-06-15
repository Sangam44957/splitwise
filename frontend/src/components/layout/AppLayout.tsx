/**
 * App sidebar + header layout.
 * Reference: AI_CONTEXT.md Section 12.1 (Layout)
 */
import { useState, useEffect } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/store/authStore';
import { useGroupStore } from '@/store/groupStore';
import { Button } from '@/components/ui/button';
import { cn, getInitials } from '@/lib/utils';
import {
  LayoutDashboard, Users, Receipt, ArrowLeftRight,
  Upload, Activity, Moon, Sun, LogOut, ChevronLeft,
  ChevronRight, Wallet, Search, ChevronDown
} from 'lucide-react';
import { toast } from 'sonner';
import { authApi, groupsApi } from '@/api';
import { CommandMenu } from '@/components/ui/command-menu';
import { useQuery } from '@tanstack/react-query';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/groups', label: 'Groups', icon: Users },
  { to: '/expenses', label: 'Expenses', icon: Receipt },
  { to: '/settlements', label: 'Settlements', icon: ArrowLeftRight },
  { to: '/import', label: 'Import CSV', icon: Upload },
  { to: '/activity', label: 'Activity', icon: Activity },
];

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, theme, toggleTheme, logout, refreshToken } = useAuthStore();
  const { selectedGroupId, setSelectedGroupId } = useGroupStore();

  const { data: groups } = useQuery({
    queryKey: ['groups'],
    queryFn: () => groupsApi.list(),
    select: (res) => res.data.data,
  });

  // Auto-select first group if none selected, or if current selection doesn't belong to this user
  useEffect(() => {
    if (!groups) return;
    if (groups.length === 0) {
      setSelectedGroupId(null);
      return;
    }
    const valid = groups.some((g) => g.id === selectedGroupId);
    if (!valid) {
      setSelectedGroupId(groups[0].id);
    }
  }, [groups, selectedGroupId, setSelectedGroupId]);

  const handleLogout = async () => {
    try {
      if (refreshToken) {
        await authApi.logout(refreshToken);
      }
    } catch {
      // Ignore errors
    }
    setSelectedGroupId(null);
    logout();
    toast.success('Logged out.');
    navigate('/login');
  };

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      {/* Sidebar */}
      <aside className={cn(
        'flex flex-col border-r border-border/50 bg-card/50 backdrop-blur-sm transition-all duration-300',
        collapsed ? 'w-16' : 'w-64'
      )}>
        {/* Logo */}
        <div className="flex items-center h-16 px-4 border-b border-border/50">
          <div className="h-8 w-8 rounded-lg bg-primary flex items-center justify-center flex-shrink-0">
            <Wallet className="h-4 w-4 text-primary-foreground" />
          </div>
          {!collapsed && (
            <span className="ml-3 font-bold text-lg tracking-tight">Splitwise</span>
          )}
        </div>

        {/* Nav */}
        <nav className="flex-1 p-3 space-y-1">
          {navItems.map((item) => {
            const active = location.pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  active
                    ? 'bg-primary/10 text-primary'
                    : 'text-muted-foreground hover:bg-accent hover:text-foreground',
                  collapsed && 'justify-center'
                )}
              >
                <item.icon className="h-4 w-4 flex-shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {/* Footer */}
        <div className="p-3 border-t border-border/50 space-y-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleTheme}
            className={cn('w-full', collapsed ? 'justify-center' : 'justify-start')}
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            {!collapsed && <span className="ml-2">{theme === 'dark' ? 'Light' : 'Dark'} mode</span>}
          </Button>

          <Button
            variant="ghost"
            size="sm"
            onClick={handleLogout}
            className={cn('w-full text-destructive hover:text-destructive', collapsed ? 'justify-center' : 'justify-start')}
          >
            <LogOut className="h-4 w-4" />
            {!collapsed && <span className="ml-2">Logout</span>}
          </Button>

          <Button
            variant="ghost"
            size="icon"
            onClick={() => setCollapsed(!collapsed)}
            className="w-full justify-center mt-2"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </Button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <CommandMenu />
        {/* Header */}
        <header className="sticky top-0 z-10 h-16 border-b border-border/50 bg-background/80 backdrop-blur-md flex items-center px-6 justify-between">
          <div className="flex items-center gap-4">
            <h1 className="text-lg font-semibold capitalize hidden md:block">
              {location.pathname.split('/')[1] || 'Dashboard'}
            </h1>

            {/* Group Context Switcher */}
            {groups && groups.length > 0 && (
              <div className="relative border-l border-border/50 pl-4 ml-4">
                <select
                  value={selectedGroupId || ''}
                  onChange={(e) => setSelectedGroupId(e.target.value)}
                  className="bg-transparent text-sm font-medium focus:outline-none focus:ring-0 cursor-pointer appearance-none pr-6 hover:text-primary transition-colors"
                >
                  {groups.map((g) => (
                    <option key={g.id} value={g.id} className="bg-background text-foreground">
                      {g.name}
                    </option>
                  ))}
                </select>
                <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center">
                  <ChevronDown className="h-4 w-4 text-muted-foreground" />
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center text-sm text-muted-foreground mr-4 border border-border/50 rounded-md px-2 py-1 bg-muted/50 cursor-pointer" onClick={() => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', metaKey: true }))}>
              <Search className="h-4 w-4 mr-2" />
              <span>Search...</span>
              <kbd className="ml-2 font-sans text-xs border border-border/50 rounded px-1 bg-background">⌘K</kbd>
            </div>
            <Link to="/profile" className="flex items-center gap-2 hover:bg-accent hover:text-accent-foreground p-1 pr-3 rounded-full transition-colors cursor-pointer ml-2">
              <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center text-sm font-semibold text-primary">
                {user ? getInitials(user.name) : '??'}
              </div>
              {user && (
                <span className="text-sm font-medium hidden md:block">{user.name}</span>
              )}
            </Link>
          </div>
        </header>

        {/* Page content */}
        <div className="p-6 animate-fade-in">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

