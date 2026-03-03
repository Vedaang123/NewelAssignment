"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Loader2, Send, BookOpen, MessageSquare } from "lucide-react";
import { cn } from "@/lib/utils";

export default function Home() {
  const API_ENDPOINT = process.env.NEXT_PUBLIC_API_ENDPOINT!;

  const [query, setQuery] = useState(
    "Find the names of all alumni with 'Python' and 'Machine Learning' in their skills, and what is their average experience in years?"
  );
  const [context, setContext] = useState<string[]>([]);
  const [answer, setAnswer] = useState(
    "The final grounded answer from the Gemini LLM will be displayed here."
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const runRagChain = async () => {
    if (!query.trim()) {
      setError("Please enter a query before running the RAG chain.");
      return;
    }

    setLoading(true);
    setError("");
    setContext(["Sending query to backend... awaiting retrieval and generation."]);
    setAnswer("Generating final answer...");

    try {
      const res = await fetch(API_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });

      if (!res.ok) {
        const msg = await res.text();
        throw new Error(msg || `Server error: ${res.status}`);
      }

      const result = await res.json();
      setAnswer(result.answer || "No answer returned.");
      setContext(result.context || []);
    } catch {
      setContext([]);
      setAnswer("Connection failed.");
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
            Alumni Retrieval System
          </h1>
          <p className="text-muted-foreground text-sm">
            Query the knowledge base using natural language.
          </p>
        </div>

        {/* Query Card */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg font-semibold">
              Query Alumni Data
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Textarea
              rows={3}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter your natural language query here..."
              className="resize-none"
            />

            <Button
              onClick={runRagChain}
              disabled={loading}
              className={cn(
                "w-full sm:w-auto font-semibold",
                loading && "opacity-80"
              )}
            >
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Executing RAG Chain...
                </>
              ) : (
                <>
                  <Send className="mr-2 h-4 w-4" />
                  Send Query to FastAPI
                </>
              )}
            </Button>

            {error && (
              <div className="text-sm text-destructive border border-destructive/40 rounded-md p-2">
                <p className="font-medium">Error:</p>
                <p>{error}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Results */}
        <div className="grid md:grid-cols-2 gap-8">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <BookOpen className="w-5 h-5" />
                Retrieved Context
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollArea className="h-[350px] rounded-md border p-4">
                {context.length > 0 ? (
                  context.map((chunk, i) => (
                    <div
                      key={i}
                      className="mb-3 p-3 rounded-lg border text-sm"
                    >
                      <p className="font-semibold mb-1">
                        Source {i + 1}
                      </p>
                      <pre className="whitespace-pre-wrap font-mono text-xs leading-relaxed">
                        {chunk}
                      </pre>
                    </div>
                  ))
                ) : (
                  <p className="text-muted-foreground italic">
                    No context yet or backend error.
                  </p>
                )}
              </ScrollArea>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <MessageSquare className="w-5 h-5" />
                Final Answer
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollArea className="h-[350px] rounded-md border p-4">
                <p className="whitespace-pre-wrap leading-relaxed text-sm">
                  {answer}
                </p>
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>
    </main>
  );
}