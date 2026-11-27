"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { motion } from "framer-motion";
import { Shield } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

const schema = z.object({
  identifier: z.string().min(3, "Username or email is required"),
  password: z.string().min(1, "Password is required"),
});

type FormValues = z.infer<typeof schema>;

export default function LoginPage() {
  const { login, demoLogin } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState("");
  const [demoLoading, setDemoLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setServerError("");
    try {
      await login(values.identifier, values.password);
      router.push("/dashboard");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ||
        "Login failed. Check your credentials.";
      setServerError(msg);
    }
  };

  const handleDemoLogin = async () => {
    setServerError("");
    setDemoLoading(true);
    try {
      await demoLogin();
      router.push("/dashboard");
    } catch {
      setServerError("Demo login failed. Ensure the Flask backend is running.");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-navy-900 px-4">
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <Card>
          <div className="mb-6 text-center">
            <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-cyan-500">
              <Shield className="h-6 w-6 text-white" />
            </div>
            <h1 className="text-2xl font-bold gradient-text">Welcome back</h1>
            <p className="mt-1 text-sm text-slate-400">Sign in to your SecureVault workspace</p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <Input
              label="Username or Email"
              placeholder="alice"
              error={errors.identifier?.message}
              {...register("identifier")}
            />
            <Input
              label="Password"
              type="password"
              placeholder="••••••••"
              error={errors.password?.message}
              {...register("password")}
            />

            {serverError && (
              <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
                {serverError}
              </div>
            )}

            <Button type="submit" className="w-full" isLoading={isSubmitting}>
              Sign in
            </Button>
          </form>

          <div className="my-4 flex items-center gap-3">
            <div className="h-px flex-1 bg-white/10" />
            <span className="text-[11px] uppercase tracking-wider text-slate-500">or</span>
            <div className="h-px flex-1 bg-white/10" />
          </div>

          <Button
            type="button"
            variant="secondary"
            className="w-full"
            isLoading={demoLoading}
            onClick={handleDemoLogin}
          >
            Demo Login (ESE Quick Access)
          </Button>
          <p className="mt-2 text-center text-[11px] text-slate-500">
            Demo credentials: <span className="font-mono text-slate-300">demo</span> /{" "}
            <span className="font-mono text-slate-300">DemoVault@123</span>
          </p>

          <p className="mt-5 text-center text-xs text-slate-400">
            Don&apos;t have an account?{" "}
            <Link href="/auth/register" className="text-cyan-400 hover:underline">
              Create one
            </Link>
          </p>
        </Card>
      </motion.div>
    </div>
  );
}
