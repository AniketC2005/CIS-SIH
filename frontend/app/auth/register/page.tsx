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

const schema = z
  .object({
    username: z
      .string()
      .min(3, "Username must be at least 3 characters")
      .max(32, "Max 32 characters")
      .regex(/^[a-zA-Z0-9_.-]+$/, "Letters, numbers, . _ - only"),
    email: z.string().email("Enter a valid email"),
    password: z.string().min(8, "Password must be at least 8 characters"),
    confirmPassword: z.string(),
  })
  .refine((d) => d.password === d.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState("");

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const pw = watch("password") || "";
  const strength = Math.min(
    100,
    (pw.length >= 8 ? 30 : 0) +
      (/[A-Z]/.test(pw) ? 25 : 0) +
      (/[0-9]/.test(pw) ? 20 : 0) +
      (/[^a-zA-Z0-9]/.test(pw) ? 25 : 0)
  );

  const onSubmit = async (values: FormValues) => {
    setServerError("");
    try {
      await registerUser(values.username, values.email, values.password);
      router.push("/dashboard");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ||
        "Registration failed.";
      setServerError(msg);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-navy-900 px-4 py-8">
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
            <h1 className="text-2xl font-bold gradient-text">Create SecureVault Account</h1>
            <p className="mt-1 text-sm text-slate-400">Passwords are hashed with Argon2id</p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <Input
              label="Username"
              placeholder="alice"
              error={errors.username?.message}
              {...register("username")}
            />
            <Input
              label="Email"
              type="email"
              placeholder="alice@example.com"
              error={errors.email?.message}
              {...register("email")}
            />
            <Input
              label="Password"
              type="password"
              placeholder="At least 8 characters"
              error={errors.password?.message}
              {...register("password")}
            />

            {pw.length > 0 && (
              <div className="space-y-1">
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                  <div
                    className={`h-full transition-all ${
                      strength >= 75
                        ? "bg-emerald-400"
                        : strength >= 50
                        ? "bg-amber-400"
                        : "bg-red-400"
                    }`}
                    style={{ width: `${strength}%` }}
                  />
                </div>
                <p className="text-[11px] text-slate-400">Password strength: {strength}%</p>
              </div>
            )}

            <Input
              label="Confirm Password"
              type="password"
              placeholder="Repeat password"
              error={errors.confirmPassword?.message}
              {...register("confirmPassword")}
            />

            {serverError && (
              <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
                {serverError}
              </div>
            )}

            <Button type="submit" className="w-full" isLoading={isSubmitting}>
              Register &amp; Open Vault
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-slate-400">
            Already registered?{" "}
            <Link href="/auth/login" className="text-cyan-400 hover:underline">
              Sign in
            </Link>
          </p>
        </Card>
      </motion.div>
    </div>
  );
}
