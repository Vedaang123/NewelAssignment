"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Loader2, Send, BookOpen, MessageSquare, ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";

// 1. Define the interface to match your new Backend Response
interface QueryResponse {
  answer: string;
  sources: string[];
  confidence_score: number;
}

export default function Home() {
  const API_ENDPOINT = process.env.NEXT_PUBLIC_API_ENDPOINT!;

  // 2. Updated default query for the Swiggy Assignment
  const [query, setQuery] = useState(
    "What was Swiggy's revenue growth in the last fiscal year according to the report?"
  );
  const [sources, setSources] = useState<string[]>([]);
  const [confidence, setConfidence] = useState<number | null>(null);
  const [answer, setAnswer] = useState(
    "The grounded answer from the Swiggy Annual Report will appear here."
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const runRagChain = async () => {
    if (!query.trim()) {
      setError("Please enter a query.");
      return;
    }

    setLoading(true);
    setError("");
    setSources([]);
    setConfidence(null);
    setAnswer("Analyzing report...");

    try {
      const res = await fetch(API_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });

      if (!res.ok) throw new Error(`Server error: ${res.status}`);

      const result: QueryResponse = await res.json();
      
      setAnswer(result.answer || "No answer found in the report.");
      setSources(result.sources || []);
      setConfidence(result.confidence_score);
    } catch (err) {
      setAnswer("Failed to connect to the Swiggy RAG backend.");
      setError("Ensure your FastAPI server is running on localhost:8000");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-background text-foreground px-4 py-10">
      <div className="max-w-5xl mx-auto space-y-12">
        {/* Header */}
        <div className="text-center space-y-2">
          <h1 className="text-5xl font-bold tracking-tight">
            Swiggy Intel <span className="text-orange-500">RAG</span>
          </h1>
          <p className="text-muted-foreground text-sm uppercase tracking-widest">
            Official Annual Report Analysis System
          </p>
        </div>

        {/* Query Card */}
        <Card className="border-orange-200/50 shadow-lg">
          <CardHeader>
            <CardTitle className="text-lg font-semibold flex items-center gap-2">
              <MessageSquare className="w-5 h-5 text-orange-500" />
              Ask the Annual Report
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Textarea
              rows={3}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., What are the key risk factors mentioned for 2024?"
              className="resize-none focus-visible:ring-orange-500"
            />

            <div className="flex items-center justify-between">
              <Button
                onClick={runRagChain}
                disabled={loading}
                className={cn(
                  "bg-orange-600 hover:bg-orange-700 text-white font-semibold transition-all",
                  loading && "opacity-80"
                )}
              >
                {loading ? (
                  <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Analyzing PDF...</>
                ) : (
                  <><Send className="mr-2 h-4 w-4" /> Run Financial Query</>
                )}
              </Button>

              {/* Confidence Badge */}
              {confidence !== null && (
                <div className="flex items-center gap-2 px-3 py-1 bg-green-100 text-green-700 rounded-full text-xs font-bold border border-green-200">
                  <ShieldCheck className="w-3 h-3" />
                  {Math.round(confidence * 100)}% Match Confidence
                </div>
              )}
            </div>

            {error && (
              <div className="text-sm text-destructive border border-destructive/40 rounded-md p-2 bg-destructive/5">
                <p>{error}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Results Grid */}
        <div className="grid md:grid-cols-2 gap-8">
          {/* Sources Section */}
          <Card className="border-slate-200">
            <CardHeader className="bg-slate-50/50">
              <CardTitle className="flex items-center gap-2 text-lg">
                <BookOpen className="w-5 h-5 text-blue-600" />
                Verified Sources
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6">
              <ScrollArea className="h-[350px] pr-4">
                {sources.length > 0 ? (
                  sources.map((source, i) => (
                    <div key={i} className="mb-4 p-3 rounded-lg border bg-white shadow-sm text-sm">
                      <p className="text-blue-600 font-bold text-xs mb-1 uppercase tracking-tight">
                        Reference {i + 1}
                      </p>
                      <p className="text-slate-700 leading-relaxed italic">
                        "{source}"
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="text-muted-foreground italic text-sm text-center mt-10">
                    Retrieved text chunks will appear here.
                  </p>
                )}
              </ScrollArea>
            </CardContent>
          </Card>

          {/* Answer Section */}
          <Card className="border-orange-100 bg-orange-50/10">
            <CardHeader className="bg-orange-50/50">
              <CardTitle className="flex items-center gap-2 text-lg">
                <ShieldCheck className="w-5 h-5 text-orange-600" />
                Grounded Answer
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6">
              <ScrollArea className="h-[350px] pr-4">
                <div className="prose prose-sm max-w-none">
                   <p className="whitespace-pre-wrap leading-relaxed text-slate-800 text-base">
                    {answer}
                  </p>
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>
    </main>
  );
}