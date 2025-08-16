import { useEffect, useState } from "react";
import api from "@/lib/api";
import type { Article } from "@/types";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";

type Ad = {
  id: string;
  image: string;
  link: string;
  tags: string[];
};

export default function Home() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [total, setTotal] = useState(0);
  const [limit, setLimit] = useState(10);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);

  // Sponsored ads state
  const [ads, setAds] = useState<Ad[]>([]);
  const [adsLoading, setAdsLoading] = useState(false);

  const fetchArticles = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/articles", {
        params: { limit, offset },
      });
      setArticles(data.data || data);
      setTotal(data.total ?? 0);
    } catch {
      toast.error("Failed to load articles");
    } finally {
      setLoading(false);
    }
  };

  const fetchAds = async () => {
    setAdsLoading(true);
    try {
      // No contextArticleId, no userId → Gen-AI backend returns random fallback until user vectors exist
      const { data } = await api.get("/ads", { params: { k: 4 } });
      setAds(data || []);
    } catch {
      // Don’t toast for ads to avoid noisy UX; silently fail
      setAds([]);
    } finally {
      setAdsLoading(false);
    }
  };

  useEffect(() => {
    fetchArticles();
  }, [limit, offset]);

  useEffect(() => {
    // Fetch ads once on mount (or you could refresh on demand)
    fetchAds();
  }, []);

  return (
    <div className="space-y-4">
      {/* Sponsored section */}
      <div className="pt-2">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-xl font-semibold">Sponsored</h2>
          <Button
            variant="outline"
            size="sm"
            onClick={fetchAds}
            disabled={adsLoading}
            title="Refresh sponsored ads"
          >
            {adsLoading ? "Refreshing…" : "Refresh"}
          </Button>
        </div>

        {adsLoading && (
          <p className="text-sm text-muted-foreground">Loading ads…</p>
        )}
        {!adsLoading && ads.length === 0 && (
          <p className="text-sm text-muted-foreground">
            No sponsored content right now.
          </p>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {ads.map((ad) => (
            <a
              key={ad.id}
              href={ad.link}
              target="_blank"
              rel="noopener noreferrer"
              className="border rounded overflow-hidden hover:shadow"
            >
              <img
                src={ad.image}
                alt={ad.tags?.[0] || "Ad"}
                className="w-full h-40 object-cover"
              />
              <div className="p-2">
                <p className="text-xs text-muted-foreground">
                  {ad.tags?.join(", ")}
                </p>
              </div>
            </a>
          ))}
        </div>
      </div>

      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Latest Articles</h1>
        <div className="flex items-center gap-2">
          <span className="text-sm text-muted-foreground">Page size</span>
          <Input
            className="w-20"
            type="number"
            min={1}
            max={50}
            value={limit}
            onChange={(e) =>
              setLimit(Math.max(1, Math.min(50, Number(e.target.value))))
            }
          />
        </div>
      </div>

      {loading && <p>Loading...</p>}
      {!loading && articles.length === 0 && <p>No articles found.</p>}

      <div className="grid gap-4">
        {articles.map((a) => (
          <Card key={a.id}>
            <CardHeader>
              <CardTitle className="text-lg">{a.title}</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="line-clamp-3 text-sm text-muted-foreground">
                {a.content}
              </p>
              <div className="mt-3">
                <Button asChild size="sm">
                  <Link to={`/article/${a.id}`}>Read</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="flex items-center justify-between pt-4">
        <Button
          variant="outline"
          disabled={offset === 0}
          onClick={() => setOffset(Math.max(0, offset - limit))}
        >
          Previous
        </Button>
        <span className="text-sm text-muted-foreground">
          {total
            ? `Showing ${offset + 1}-${Math.min(
                offset + limit,
                total
              )} of ${total}`
            : ""}
        </span>
        <Button
          variant="outline"
          disabled={!!total && offset + limit >= total}
          onClick={() => setOffset(offset + limit)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}
