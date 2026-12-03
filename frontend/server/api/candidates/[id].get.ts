const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const NOT_FOUND = 'Candidate not found'

export default defineEventHandler(async (event) => {
  const id = getRouterParam(event, 'id') ?? ''
  // Only canonical UUIDs reach the API, so nothing else can be spliced into the upstream path.
  if (!UUID.test(id)) failWith(404, NOT_FOUND)
  try {
    return await scoutGet(event, `/candidates/${id}`, undefined, [404])
  } catch (err) {
    if (err instanceof UpstreamError) failWith(404, NOT_FOUND)
    throw err
  }
})
