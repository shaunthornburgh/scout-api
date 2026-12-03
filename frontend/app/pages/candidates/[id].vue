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
  <section>
    <p><NuxtLink to="/candidates">&larr; All candidates</NuxtLink></p>

    <p v-if="pending">Loading...</p>
    <div v-else-if="notFound" role="alert">
      Candidate not found. <NuxtLink to="/candidates">Back to the list</NuxtLink>
    </div>
    <div v-else-if="error" role="alert">
      Couldn't load this candidate.
      <button type="button" @click="refresh()">Retry</button>
    </div>
    <template v-else-if="candidate">
      <h1>{{ candidate.listing.address ?? 'Candidate' }}</h1>

      <h2>Candidate</h2>
      <dl>
        <dt>Status</dt><dd>{{ candidate.status }}</dd>
        <dt>Property type</dt><dd>{{ candidate.property_type ?? '-' }}</dd>
        <dt>Scout</dt><dd>{{ candidate.scout_name ?? '-' }}</dd>
        <dt>Notes</dt><dd class="text">{{ candidate.notes ?? '-' }}</dd>
        <dt>Created</dt><dd>{{ formatUtc(candidate.created_at) }}</dd>
        <dt>Updated</dt><dd>{{ formatUtc(candidate.updated_at) }}</dd>
        <dt>ID</dt><dd><code>{{ candidate.id }}</code></dd>
      </dl>

      <h2>Listing</h2>
      <dl>
        <dt>Address</dt><dd>{{ candidate.listing.address ?? '-' }}</dd>
        <dt>Postcode</dt><dd>{{ candidate.listing.postcode ?? '-' }}</dd>
        <dt>Source</dt><dd>{{ candidate.listing.source_name ?? '-' }}</dd>
        <dt>Listing status</dt><dd>{{ candidate.listing.status }}</dd>
        <dt>URL</dt>
        <dd>
          <a v-if="isHttpUrl(candidate.listing.url)" :href="candidate.listing.url" target="_blank" rel="noopener noreferrer">{{ candidate.listing.url }}</a>
          <span v-else>{{ candidate.listing.url }}</span>
        </dd>
      </dl>

      <h2>Analysis</h2>
      <p v-if="!candidate.analysis">No analysis yet.</p>
      <template v-else>
        <dl>
          <dt>Summary</dt><dd class="text">{{ candidate.analysis_summary ?? '-' }}</dd>
          <dt>Analyst</dt><dd>{{ candidate.analyst_name ?? '-' }}</dd>
          <dt>Analysed</dt><dd>{{ formatUtc(candidate.analysed_at) }}</dd>
        </dl>
        <pre>{{ JSON.stringify(candidate.analysis, null, 2) }}</pre>
      </template>
    </template>
  </section>
</template>

<style scoped>
dl { display: grid; grid-template-columns: 10rem 1fr; gap: 0.35rem 1rem; background: #fff; padding: 1rem; border: 1px solid #e5e5e5; }
dt { font-weight: 600; }
dd { margin: 0; overflow-wrap: anywhere; }
.text { white-space: pre-wrap; }
pre { background: #fff; border: 1px solid #e5e5e5; padding: 1rem; overflow-x: auto; }
</style>
