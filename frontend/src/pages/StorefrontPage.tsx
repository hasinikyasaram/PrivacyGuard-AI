import { useEffect, useState } from 'react'
import { KeyRound, Package, ShieldAlert, ShoppingBag, Star } from 'lucide-react'
import { Badge, Button, Card, CardContent } from '@/components/ui/primitives'
import { ApiError, api } from '@/services/api'
import type { Product } from '@/types'

const CATEGORIES = ['All', 'Bags', 'Lighting', 'Kitchen', 'Audio', 'Outdoors', 'Workspace', 'Home']

export function StorefrontPage({
  onTrafficGenerated,
}: {
  onTrafficGenerated: () => void
}) {
  const [category, setCategory] = useState('All')
  const [products, setProducts] = useState<Product[]>([])
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null)
  const [statusMessage, setStatusMessage] = useState<{
    tone: 'safe' | 'danger' | 'warning'
    text: string
  } | null>(null)
  const [loading, setLoading] = useState(false)

  const loadCatalog = async (cat: string) => {
    setLoading(true)
    try {
      const res = await api.storeProducts(cat)
      setProducts(res.products)
      setStatusMessage({
        tone: 'safe',
        text: `GET /store/products returned 200 OK (${res.count} items) through the PrivacyGuard gateway.`,
      })
      onTrafficGenerated()
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setStatusMessage({
          tone: 'danger',
          text: `HTTP 429 Rate Limited by PrivacyGuard AI! Retry-After: ${err.retryAfter ?? '?'}s.`,
        })
      } else {
        setStatusMessage({
          tone: 'danger',
          text: err instanceof Error ? err.message : 'Store request failed.',
        })
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadCatalog(category)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category])

  const openProduct = async (id: string) => {
    try {
      const res = await api.storeProduct(id)
      setSelectedProduct(res.product)
      setStatusMessage({
        tone: 'safe',
        text: `GET /store/products/${id} allowed (200 OK) and logged as route_category=product_detail.`,
      })
      onTrafficGenerated()
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setStatusMessage({
          tone: 'danger',
          text: `HTTP 429 Rate Limited on product detail! Retry-After: ${err.retryAfter ?? '?'}s.`,
        })
      }
    }
  }

  const testSpoofedBot = async () => {
    try {
      await api.storeInventoryUnauthorizedProbe()
    } catch (err) {
      if (err instanceof ApiError) {
        setStatusMessage({
          tone: 'warning',
          text: `Spoofed X-Authorized-Bot: true header rejected with HTTP ${err.status}. Server verifies credentials only.`,
        })
      }
      onTrafficGenerated()
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">
              Northwind Goods (Demo Store)
            </h1>
            <Badge variant="primary">Protected by PrivacyGuard AI</Badge>
          </div>
          <p className="text-xs text-[color:var(--pgc-bbaebe)]">
            Every click here sends a real request through the protected FastAPI store endpoints.
          </p>
        </div>
        <Button variant="secondary" size="sm" onClick={testSpoofedBot}>
          <KeyRound className="h-3.5 w-3.5" />
          Test Spoofed Bot Header
        </Button>
      </div>

      {statusMessage && (
        <div
          className={`flex items-center gap-2 rounded-lg border px-3.5 py-2.5 text-xs ${
            statusMessage.tone === 'safe'
              ? 'border-[var(--pgc-86cba7)]/30 bg-[var(--pgc-86cba7)]/8 text-[color:var(--pgc-86cba7)]'
              : statusMessage.tone === 'warning'
                ? 'border-[var(--pgc-e6b46d)]/30 bg-[var(--pgc-e6b46d)]/8 text-[color:var(--pgc-e6b46d)]'
                : 'border-[var(--pgc-ef898d)]/35 bg-[var(--pgc-ef898d)]/10 text-[color:var(--pgc-ef898d)]'
          }`}
        >
          <ShieldAlert className="h-4 w-4 shrink-0" />
          <span>{statusMessage.text}</span>
        </div>
      )}

      {/* Category tabs */}
      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setCategory(cat)}
            className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer ${
              category === cat
                ? 'border-[var(--pgc-c7a6e8)] bg-[var(--pgc-c7a6e8)]/15 text-[color:var(--pgc-c7a6e8)]'
                : 'border-[var(--pgc-47394c)] bg-[var(--pgc-2c2432)] text-[color:var(--pgc-bbaebe)] hover:text-[color:var(--pgc-f5edf4)]'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Product Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {loading && products.length === 0 ? (
          <Card className="col-span-full p-8 text-center text-xs text-[color:var(--pgc-bbaebe)]">
            Loading catalog…
          </Card>
        ) : (
          products.map((p) => (
            <Card
              key={p.id}
              className="overflow-hidden transition-colors hover:border-[var(--pgc-c7a6e8)]/50 flex flex-col"
            >
              <div
                className="flex h-28 items-center justify-center border-b border-[var(--pgc-47394c)]"
                style={{
                  background: `radial-gradient(circle at 30% 25%, ${p.accent}28, var(--pgc-19151d) 75%)`,
                }}
              >
                <ShoppingBag className="h-9 w-9" style={{ color: p.accent }} aria-hidden="true" />
              </div>
              <CardContent className="p-4 flex flex-1 flex-col gap-2">
                <div className="flex items-center justify-between text-[10px] text-[color:var(--pgc-bbaebe)]">
                  <span className="uppercase tracking-wider">{p.category}</span>
                  <span className="font-mono-tech">{p.sku}</span>
                </div>
                <h3 className="text-sm font-semibold text-[color:var(--pgc-f5edf4)]">{p.name}</h3>
                <p className="text-xs text-[color:var(--pgc-bbaebe)] line-clamp-2">{p.short_description}</p>
                <div className="mt-auto pt-3 flex items-center justify-between">
                  <div>
                    <div className="font-mono-tech text-sm font-semibold text-[color:var(--pgc-f5edf4)]">
                      ${p.price_usd.toFixed(2)}
                    </div>
                    <div className="flex items-center gap-1 text-[10px] text-[color:var(--pgc-e6b46d)]">
                      <Star className="h-2.5 w-2.5 fill-current" />
                      {p.rating} ({p.reviews_count})
                    </div>
                  </div>
                  <Button variant="secondary" size="sm" onClick={() => openProduct(p.id)}>
                    View
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Product Detail Drawer */}
      {selectedProduct && (
        <Card className="border-[var(--pgc-c7a6e8)]/40 bg-[var(--pgc-231c28)] p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1.5 max-w-2xl">
              <div className="flex items-center gap-2">
                <Package className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" />
                <span className="font-mono-tech text-xs text-[color:var(--pgc-c7a6e8)]">{selectedProduct.sku}</span>
                <Badge variant="safe">In stock</Badge>
              </div>
              <h2 className="text-lg font-semibold text-[color:var(--pgc-f5edf4)]">{selectedProduct.name}</h2>
              <p className="text-xs leading-relaxed text-[color:var(--pgc-ded1df)]">{selectedProduct.description}</p>
            </div>
            <div className="flex flex-col items-end gap-2">
              <span className="font-mono-tech text-xl font-bold text-[color:var(--pgc-f5edf4)]">
                ${selectedProduct.price_usd.toFixed(2)}
              </span>
              <Button variant="ghost" size="sm" onClick={() => setSelectedProduct(null)}>
                Close
              </Button>
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}
