import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import api from "@/lib/api";
import type { Article, Ad } from "@/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { toast } from "sonner";

export default function ArticlePage() {
  const { id } = useParams();
  const [article, setArticle] = useState<Article | null>(null);
  const [ads, setAds] = useState<Ad[]>([]);
  const [articleLoading, setArticleLoading] = useState(true);
  const [adsLoading, setAdsLoading] = useState(true);

  // Track dwell start time
  const startTimeRef = useRef<number | null>(null);

  useEffect(() => {
    if (!id) return;

    // Mark start time when this article view begins
    startTimeRef.current = Date.now();

    // Load Article
    const fetchArticle = async () => {
      try {
        const { data: art } = await api.get(`/articles/${id}`);
        setArticle(art);
      } catch {
        toast.error("Failed to load article");
      } finally {
        setArticleLoading(false);
      }
    };
    fetchArticle();

    // Load Ads
    const fetchAds = async () => {
      try {
        const { data: adData } = await api.get("/ads", {
          params: { contextArticleId: id, k: 3 },
        });
        setAds(adData);
      } catch {
        toast.error("Failed to load ads");
      } finally {
        setAdsLoading(false);
      }
    };
    fetchAds();

    // Cleanup: send interaction with dwell
    return () => {
      try {
        if (!id) return;
        const startedAt = startTimeRef.current ?? Date.now();
        const now = Date.now();
        let dwellMs = Math.max(0, now - startedAt);
        // Optional clamp: max 2 hours
        const MAX_MS = 2 * 60 * 60 * 1000;
        if (dwellMs > MAX_MS) dwellMs = MAX_MS;

        // Send only if we have a positive dwell
        // ts is the interaction start time (epoch seconds)
        const ts = Math.floor(startedAt / 1000);

        api
          .post("/interactions", {
            articleId: id,
            ts,
            dwell_ms: dwellMs,
          })
          .catch(() => {
            /* silent fail */
          });
      } catch {
        /* ignore */
      }
    };
  }, [id]);

  if (articleLoading) return <p>Loading article...</p>;
  if (!article) return <p>Article not found.</p>;

  return (
    <div className="grid md:grid-cols-3 gap-6">
      {/* Article Section */}
      <div className="md:col-span-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-2xl">{article.title}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="whitespace-pre-wrap leading-7">{article.content}</p>
            <div className="mt-4 flex gap-2 flex-wrap">
              {article.tags?.map((t) => (
                <span key={t} className="text-xs bg-muted px-2 py-0.5 rounded">
                  {t}
                </span>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Ads Section */}
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Sponsored</h2>
        {adsLoading ? (
          <p className="text-sm text-muted-foreground">Loading ads...</p>
        ) : ads.length === 0 ? (
          <p className="text-sm text-muted-foreground">No ads right now.</p>
        ) : (
          ads.map((ad) => (
            <a
              key={ad.id}
              href={ad.link}
              target="_blank"
              rel="noopener noreferrer"
              className="block border rounded overflow-hidden hover:shadow transition-shadow"
            >
              <div className="relative">
                <img
                  src={ad.image}
                  alt={ad.tags?.[0] || "Ad"}
                  className="w-full h-40 object-cover"
                />
                {/* overlay: light black layer + title */}
                <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-black/25 to-transparent" />
                <div className="absolute inset-0 flex items-end">
                  <div className="p-2 w-full">
                    <h3 className="text-white text-sm font-semibold leading-tight line-clamp-2 drop-shadow">
                      {ad.title}
                    </h3>
                  </div>
                </div>
              </div>
              <div className="p-2">
                <p className="text-xs text-muted-foreground">
                  {ad.tags?.join(", ")}
                </p>
              </div>
            </a>
          ))
        )}
      </div>
    </div>
  );
}
