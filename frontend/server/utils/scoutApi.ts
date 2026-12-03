import type { H3Event } from 'h3'

const UNAVAILABLE = 'Scout API unavailable'

/** Thrown only for upstream statuses the caller listed in `expected` (e.g. 404, 422). */
export class UpstreamError extends Error {
  constructor(public status: number) {
    super(`Upstream returned ${status}`)
  }
}

export function failWith(statusCode: number, message: string): never {
  throw createError({ statusCode, statusMessage: message, data: { message } })
}

/**
 * GET a Scout API path with the server-held key. Statuses in `expected` surface as
 * UpstreamError for the route to map; every other failure becomes a generic 502 so
 * upstream details (and the key) never reach the browser.
 */
export async function scoutGet<T>(
  event: H3Event,
  path: string,
  query?: Record<string, string>,
  expected: number[] = [],
): Promise<T> {
  const { scoutApiBase, scoutApiKey } = useRuntimeConfig(event)
  try {
    return await $fetch<T>(path, {
      baseURL: scoutApiBase,
      query,
      headers: { 'X-API-Key': scoutApiKey },
      timeout: 10_000,
      retry: 0,
    })
  } catch (err: unknown) {
    const status = (err as { response?: { status?: number } }).response?.status
    if (status !== undefined && expected.includes(status)) throw new UpstreamError(status)
    console.error(`[scoutApi] GET ${path} failed: ${status ?? 'network error'}`)
    failWith(502, UNAVAILABLE)
  }
}
