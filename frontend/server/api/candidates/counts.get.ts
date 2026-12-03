const PAGE = 1000

export default defineEventHandler(async (event) => {
  const byStatus: Record<string, number> = {}
  let total = 0
  for (let offset = 0; ; offset += PAGE) {
    const page = await scoutGet<{ status: string }[]>(event, '/candidates', {
      limit: String(PAGE),
      offset: String(offset),
    })
    for (const { status } of page) byStatus[status] = (byStatus[status] ?? 0) + 1
    total += page.length
    if (page.length < PAGE) break
  }
  const sorted = Object.fromEntries(Object.entries(byStatus).sort(([, a], [, b]) => b - a))
  return { total, byStatus: sorted }
})
