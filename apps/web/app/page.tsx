import Link from "next/link";
import { ArrowRight, BookOpen, Brain, Search, Zap, Shield, GitBranch } from "lucide-react";

const features = [
  {
    icon: Brain,
    title: "RAG-Powered Chat",
    description: "Ask questions about your papers and get grounded answers with source citations.",
  },
  {
    icon: Search,
    title: "Semantic Search",
    description: "Find relevant passages across all your papers using vector similarity search.",
  },
  {
    icon: BookOpen,
    title: "Auto Summaries",
    description: "Get structured summaries with key findings, methodology, and contributions.",
  },
  {
    icon: GitBranch,
    title: "Literature Reviews",
    description: "Generate comprehensive literature reviews synthesizing multiple papers.",
  },
  {
    icon: Zap,
    title: "Streaming Responses",
    description: "Real-time streaming answers with live source highlighting.",
  },
  {
    icon: Shield,
    title: "Citation Extraction",
    description: "Automatically extract and organize all references from your papers.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background">
      {/* Nav */}
      <nav className="border-b border-border/50 bg-background/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="mx-auto max-w-6xl px-6 flex h-16 items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
              <BookOpen className="h-4 w-4 text-primary-foreground" />
            </div>
            <span className="font-bold text-lg">ResearchAI</span>
          </div>
          <div className="flex items-center gap-3">
            <Link
              href="/auth/login"
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              Sign in
            </Link>
            <Link
              href="/auth/register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
            >
              Get started <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="mx-auto max-w-6xl px-6 pt-24 pb-16 text-center">
        <div className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-4 py-1.5 text-sm text-primary mb-6">
          <Zap className="h-3.5 w-3.5" />
          Powered by RAG + Local LLM
        </div>
        <h1 className="text-5xl font-bold tracking-tight sm:text-6xl lg:text-7xl">
          Your AI Research
          <br />
          <span className="text-primary">Copilot</span>
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-muted-foreground">
          Upload research papers and instantly chat with them, generate summaries,
          extract citations, and synthesize literature reviews — all powered by
          local AI with full source transparency.
        </p>
        <div className="mt-8 flex items-center justify-center gap-4">
          <Link
            href="/auth/register"
            className="inline-flex items-center gap-2 rounded-xl bg-primary px-6 py-3 text-base font-semibold text-primary-foreground hover:bg-primary/90 transition-all hover:scale-105 shadow-lg shadow-primary/25"
          >
            Start for free <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            href="/auth/login"
            className="inline-flex items-center gap-2 rounded-xl border border-border px-6 py-3 text-base font-medium hover:bg-accent transition-colors"
          >
            Sign in
          </Link>
        </div>
      </section>

      {/* Features */}
      <section className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-center text-3xl font-bold mb-12">
          Everything you need for research
        </h2>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((feature) => (
            <div
              key={feature.title}
              className="rounded-xl border border-border bg-card p-6 hover:border-primary/50 hover:shadow-md transition-all"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 mb-4">
                <feature.icon className="h-5 w-5 text-primary" />
              </div>
              <h3 className="font-semibold mb-2">{feature.title}</h3>
              <p className="text-sm text-muted-foreground">{feature.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="mx-auto max-w-6xl px-6 py-16">
        <div className="rounded-2xl bg-primary/10 border border-primary/20 p-12 text-center">
          <h2 className="text-3xl font-bold mb-4">Ready to accelerate your research?</h2>
          <p className="text-muted-foreground mb-8">
            Join researchers using AI to understand papers faster.
          </p>
          <Link
            href="/auth/register"
            className="inline-flex items-center gap-2 rounded-xl bg-primary px-8 py-3 text-base font-semibold text-primary-foreground hover:bg-primary/90 transition-all"
          >
            Get started free <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      <footer className="border-t border-border py-8 text-center text-sm text-muted-foreground">
        © 2025 ResearchAI. Built with Next.js, FastAPI, and local LLMs.
      </footer>
    </div>
  );
}
