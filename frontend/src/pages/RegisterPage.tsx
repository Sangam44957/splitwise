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
import { Wallet, Eye, EyeOff, CheckCircle2 } from 'lucide-react';
import { motion } from 'framer-motion';

export default function RegisterPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const navigate = useNavigate();
  const { setTokens, setUser } = useAuthStore();

  const registerMutation = useMutation({
    mutationFn: () => authApi.register({ email, name, password }),
    onSuccess: (res) => {
      const { user, tokens } = res.data.data;
      setTokens(tokens.access, tokens.refresh);
      setUser(user);
      toast.success('Account created!');
      navigate('/dashboard');
    },
    onError: () => {
      toast.error('Registration failed. Email may already be taken.');
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (password !== confirmPassword) {
      toast.error('Passwords do not match.');
      return;
    }
    registerMutation.mutate();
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
                <CardTitle className="text-2xl font-bold">Create account</CardTitle>
                <CardDescription>Start managing shared expenses</CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleSubmit} className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="reg-name">Name</Label>
                    <Input
                      id="reg-name"
                      placeholder="Your name"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="reg-email">Email</Label>
                    <Input
                      id="reg-email"
                      type="email"
                      placeholder="you@example.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="reg-password">Password</Label>
                    <div className="relative">
                      <Input
                        id="reg-password"
                        type={showPassword ? 'text' : 'password'}
                        placeholder="Min 8 characters"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                        minLength={8}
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
                  <div className="space-y-2">
                    <Label htmlFor="reg-confirm-password">Confirm Password</Label>
                    <div className="relative">
                      <Input
                        id="reg-confirm-password"
                        type={showPassword ? 'text' : 'password'}
                        placeholder="Min 8 characters"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        required
                        minLength={8}
                        className="pr-10"
                      />
                    </div>
                  </div>
                  <Button
                    type="submit"
                    className="w-full mt-2"
                    disabled={registerMutation.isPending}
                  >
                    {registerMutation.isPending ? 'Creating...' : 'Create account'}
                  </Button>
                </form>
                <div className="mt-6 text-center text-sm text-muted-foreground">
                  Already have an account?{' '}
                  <Link to="/login" className="text-primary hover:underline font-medium">
                    Sign in
                  </Link>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>
      </div>
    </div>
  );
}
