const FORWARDED = ['status', 'property_type', 'limit', 'offset'] as const

export default defineEventHandler(async (event) => {
  const incoming = getQuery(event)
  const query: Record<string, string> = { limit: '50' }
  for (const key of FORWARDED) {
    const value = incoming[key]
    if (typeof value === 'string' && value !== '') query[key] = value
  }
  try {
    return await scoutGet(event, '/candidates', query, [422])
  } catch (err) {
    if (err instanceof UpstreamError) failWith(400, 'Invalid filter or paging value')
    throw err
  }
})
