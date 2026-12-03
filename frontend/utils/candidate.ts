export interface SeenListing {
  id: number
  url: string
  address: string | null
  postcode: string | null
  source_name: string | null
  status: string
}

export interface Candidate {
  id: string
  seen_listing_id: number
  property_type: string | null
  status: string
  scout_name: string | null
  notes: string | null
  analysis: Record<string, unknown> | null
  analysis_summary: string | null
  analyst_name: string | null
  analysed_at: string | null
  created_at: string
  updated_at: string
  listing: SeenListing
}

export interface Counts {
  total: number
  byStatus: Record<string, number>
}

/** The API sends naive UTC ("2026-11-29T10:00:00.123"); show it as UTC without local conversion. */
export function formatUtc(value: string | null): string {
  if (!value) return '-'
  return `${value.slice(0, 10)} ${value.slice(11, 16)} UTC`
}

/** Listing URLs come from scraped pages, so only http(s) may become a link. */
export function isHttpUrl(value: string | null | undefined): boolean {
  return !!value && /^https?:\/\//i.test(value)
}
