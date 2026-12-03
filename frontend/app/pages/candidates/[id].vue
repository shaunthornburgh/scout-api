<script setup lang="ts">
import type { Candidate } from '~/utils/candidate'
import { formatUtc, isHttpUrl } from '~/utils/candidate'

const route = useRoute()
const { data: candidate, pending, error, refresh } = await useFetch<Candidate>(
  () => `/api/candidates/${encodeURIComponent(String(route.params.id))}`,
)
const notFound = computed(() => error.value?.statusCode === 404)
</script>

<template>
  <section class="space-y-6">
    <ULink to="/candidates" class="text-sm text-muted hover:text-highlighted">&larr; All candidates</ULink>

    <div v-if="pending" class="space-y-3" aria-busy="true">
      <p class="text-sm text-muted">Loading...</p>
      <USkeleton class="h-40 w-full" />
    </div>

    <UAlert v-else-if="notFound" role="alert" color="warning" variant="subtle" title="Candidate not found.">
      <template #description>
        <NuxtLink to="/candidates" class="underline">Back to the list</NuxtLink>
      </template>
    </UAlert>

    <UAlert v-else-if="error" role="alert" color="error" variant="subtle" title="Couldn't load this candidate.">
      <template #actions>
        <UButton color="error" variant="outline" size="sm" @click="refresh()">Retry</UButton>
      </template>
    </UAlert>

    <template v-else-if="candidate">
      <div class="flex flex-wrap items-center gap-3">
        <h1 class="text-2xl font-semibold text-highlighted">{{ candidate.listing.address ?? 'Candidate' }}</h1>
        <StatusBadge :status="candidate.status" />
      </div>

      <div class="grid gap-6 lg:grid-cols-2">
        <UCard>
          <template #header><h2 class="font-semibold text-highlighted">Candidate</h2></template>
          <dl class="details">
            <dt>Status</dt><dd><StatusBadge :status="candidate.status" /></dd>
            <dt>Property type</dt><dd>{{ candidate.property_type ?? '-' }}</dd>
            <dt>Scout</dt><dd>{{ candidate.scout_name ?? '-' }}</dd>
            <dt>Notes</dt><dd class="whitespace-pre-wrap">{{ candidate.notes ?? '-' }}</dd>
            <dt>Created</dt><dd>{{ formatUtc(candidate.created_at) }}</dd>
            <dt>Updated</dt><dd>{{ formatUtc(candidate.updated_at) }}</dd>
            <dt>ID</dt><dd><code class="text-xs">{{ candidate.id }}</code></dd>
          </dl>
        </UCard>

        <UCard>
          <template #header><h2 class="font-semibold text-highlighted">Listing</h2></template>
          <dl class="details">
            <dt>Address</dt><dd>{{ candidate.listing.address ?? '-' }}</dd>
            <dt>Postcode</dt><dd>{{ candidate.listing.postcode ?? '-' }}</dd>
            <dt>Source</dt><dd>{{ candidate.listing.source_name ?? '-' }}</dd>
            <dt>Listing status</dt><dd>{{ candidate.listing.status }}</dd>
            <dt>URL</dt>
            <dd>
              <a v-if="isHttpUrl(candidate.listing.url)" :href="candidate.listing.url" target="_blank" rel="noopener noreferrer" class="text-primary hover:underline">{{ candidate.listing.url }}</a>
              <span v-else>{{ candidate.listing.url }}</span>
            </dd>
          </dl>
        </UCard>
      </div>

      <UCard>
        <template #header><h2 class="font-semibold text-highlighted">Analysis</h2></template>
        <p v-if="!candidate.analysis" class="text-muted">No analysis yet.</p>
        <div v-else class="space-y-4">
          <dl class="details">
            <dt>Summary</dt><dd class="whitespace-pre-wrap">{{ candidate.analysis_summary ?? '-' }}</dd>
            <dt>Analyst</dt><dd>{{ candidate.analyst_name ?? '-' }}</dd>
            <dt>Analysed</dt><dd>{{ formatUtc(candidate.analysed_at) }}</dd>
          </dl>
          <pre class="analysis">{{ JSON.stringify(candidate.analysis, null, 2) }}</pre>
        </div>
      </UCard>
    </template>
  </section>
</template>

<style scoped>
.details { display: grid; grid-template-columns: 9rem 1fr; gap: 0.5rem 1rem; font-size: 0.875rem; }
.details dt { color: var(--ui-text-muted); }
.details dd { margin: 0; overflow-wrap: anywhere; }
.analysis { overflow-x: auto; border-radius: 0.5rem; border: 1px solid var(--ui-border); background: var(--ui-bg-elevated); padding: 1rem; font-size: 0.8rem; }
</style>
