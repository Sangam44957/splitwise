import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { toast } from 'sonner';
import { authApi } from '@/api';
import { useAuthStore } from '@/store/authStore';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Wallet, Users, Eye, EyeOff, CheckCircle2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const DEMO_USERS = [
  { name: 'Aisha', email: 'aisha@splitwise.dev' },
  { name: 'Rohan', email: 'rohan@splitwise.dev' },
  { name: 'Priya', email: 'priya@splitwise.dev' },
  { name: 'Meera', email: 'meera@splitwise.dev' },
  { name: 'Dev', email: 'dev@splitwise.dev' },
  { name: 'Sam', email: 'sam@splitwise.dev' },
];

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showDemo, setShowDemo] = useState(false);
  const navigate = useNavigate();
  const { setTokens, setUser } = useAuthStore();

  const loginMutation = useMutation({
    mutationFn: (credentials?: {email: string, password: string}) => 
      authApi.login(credentials || { email, password }),
    onSuccess: (res) => {
      const { user, tokens } = res.data.data;
      setTokens(tokens.access, tokens.refresh);
      setUser(user);
      toast.success(`Welcome back, ${user.name}!`);
      navigate('/dashboard');
    },
    onError: () => {
      toast.error('Invalid email or password.');
    },
  });

  const handleDemoLogin = (demoEmail: string) => {
    setEmail(demoEmail);
    setPassword('SplitTest@123');
    loginMutation.mutate({ email: demoEmail, password: 'SplitTest@123' });
  };

  return (
    <div className="min-h-screen flex font-sans bg-slate-50 dark:bg-zinc-950">
      {/* Left Panel (Branding) */}
      <div className="hidden md:flex w-[40%] bg-primary flex-col justify-between p-12 text-primary-foreground">
        <div>
          <div className="flex items-center gap-3 mb-12">
            <div className="h-10 w-10 rounded-xl bg-white/20 flex items-center justify-center">
              <Wallet className="h-6 w-6 text-white" />
            </div>
            <span className="text-2xl font-bold tracking-tight">SplitEase</span>
          </div>
          <h1 className="text-4xl font-bold leading-tight mb-4">
            Split expenses.<br />Not friendships.
          </h1>
          <p className="text-primary-foreground/80 text-lg mb-12">
            The easiest way to track, share, and settle expenses with your flatmates.
          </p>
          <div className="space-y-6">
            <div className="flex items-start gap-3">
              <CheckCircle2 className="h-6 w-6 text-primary-foreground/80 shrink-0" />
              <div>
                <h3 className="font-semibold">Track everything</h3>
                <p className="text-primary-foreground/80 text-sm">Every expense, fully traceable.</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <CheckCircle2 className="h-6 w-6 text-primary-foreground/80 shrink-0" />
              <div>
                <h3 className="font-semibold">Settle up simply</h3>
                <p className="text-primary-foreground/80 text-sm">Get the minimum transactions to settle.</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <CheckCircle2 className="h-6 w-6 text-primary-foreground/80 shrink-0" />
              <div>
                <h3 className="font-semibold">Smart imports</h3>
                <p className="text-primary-foreground/80 text-sm">Import your old spreadsheets easily.</p>
              </div>
            </div>
          </div>
        </div>
        <div className="text-primary-foreground/60 text-sm">
          © {new Date().getFullYear()} SplitEase Inc.
        </div>
      </div>

      {/* Right Panel (Form) */}
      <div className="w-full md:w-[60%] flex items-center justify-center p-4">
        <div className="w-full max-w-md space-y-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
          >
            <Card className="border-border shadow-xl">
              <CardHeader className="text-center pb-6">
                <div className="md:hidden mx-auto mb-4 h-12 w-12 rounded-xl bg-primary/10 flex items-center justify-center">
                  <Wallet className="h-6 w-6 text-primary" />
                </div>
                <CardTitle className="text-2xl font-bold">Welcome back</CardTitle>
                <CardDescription>Sign in to manage your shared expenses</CardDescription>
              </CardHeader>
              <CardContent>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    loginMutation.mutate({ email, password });
                  }}
                  className="space-y-4"
                >
                  <div className="space-y-2">
                    <Label htmlFor="login-email">Email</Label>
                    <Input
                      id="login-email"
                      type="email"
                      placeholder="aisha@splitwise.dev"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Label htmlFor="login-password">Password</Label>
                      <a href="#" className="text-sm font-medium text-primary hover:underline">
                        Forgot password?
                      </a>
                    </div>
                    <div className="relative">
                      <Input
                        id="login-password"
                        type={showPassword ? 'text' : 'password'}
                        placeholder="••••••••"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                        className="pr-10"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      >
                        {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                    </div>
                  </div>
                  <Button
                    type="submit"
                    className="w-full mt-2"
                    disabled={loginMutation.isPending}
                  >
                    {loginMutation.isPending ? 'Signing in...' : 'Sign in'}
                  </Button>
                </form>
                <div className="mt-6 text-center text-sm text-muted-foreground">
                  Don't have an account?{' '}
                  <Link to="/register" className="text-primary hover:underline font-medium">
                    Sign up
                  </Link>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Demo Users Switcher */}
          <div className="text-center">
            <button
              type="button"
              onClick={() => setShowDemo(!showDemo)}
              className="text-sm text-muted-foreground hover:text-primary transition-colors"
            >
              Try demo account &rarr;
            </button>
            <AnimatePresence>
              {showDemo && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="overflow-hidden mt-4 text-left"
                >
                  <Card className="border-primary/20 bg-primary/5 shadow-inner">
                    <CardHeader className="pb-3">
                      <CardTitle className="text-sm font-medium flex items-center gap-2">
                        <Users className="h-4 w-4 text-primary" />
                        Quick Demo Access
                      </CardTitle>
                      <CardDescription className="text-xs">
                        Click a user to instantly log in and test multi-user flows.
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="grid grid-cols-3 gap-2">
                        {DEMO_USERS.map((user) => (
                          <Button
                            key={user.email}
                            variant="outline"
                            size="sm"
                            className="h-8 text-xs bg-background hover:bg-primary/10 hover:text-primary transition-colors"
                            onClick={() => handleDemoLogin(user.email)}
                            disabled={loginMutation.isPending}
                          >
                            {user.name}
                          </Button>
                        ))}
                      </div>
                      <p className="text-[10px] text-muted-foreground text-center mt-3">
                        Password: <code className="bg-background px-1 rounded border">SplitTest@123</code>
                      </p>
                    </CardContent>
                  </Card>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  );
}
