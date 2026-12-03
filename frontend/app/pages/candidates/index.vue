<script setup lang="ts">
import type { Candidate, Counts } from '~/utils/candidate'
import { formatUtc } from '~/utils/candidate'

const PAGE_SIZE = 50
const route = useRoute()

const one = (value: unknown) => (typeof value === 'string' ? value : '')
const status = computed(() => one(route.query.status))
const propertyType = computed(() => one(route.query.property_type))
const offset = computed(() => Math.max(0, Number.parseInt(one(route.query.offset), 10) || 0))

const query = computed(() => ({
  status: status.value || undefined,
  property_type: propertyType.value || undefined,
  limit: String(PAGE_SIZE),
  offset: String(offset.value),
}))

const { data: rows, pending, error, refresh } = await useFetch<Candidate[]>('/api/candidates', { query })
const { data: counts } = await useFetch<Counts>('/api/candidates/counts')
const statusOptions = computed(() => Object.keys(counts.value?.byStatus ?? {}))

const form = reactive({ status: status.value, propertyType: propertyType.value })
watch([status, propertyType], ([s, p]) => {
  form.status = s
  form.propertyType = p
})

function applyFilters() {
  navigateTo({
    query: {
      status: form.status || undefined,
      property_type: form.propertyType.trim() || undefined,
    },
  })
}

function goToOffset(next: number) {
  navigateTo({ query: { ...route.query, offset: next > 0 ? String(next) : undefined } })
}

const hasNext = computed(() => (rows.value?.length ?? 0) === PAGE_SIZE)
</script>

<template>
  <section>
    <h1>Candidates</h1>

    <form class="filters" @submit.prevent="applyFilters">
      <label>
        Status
        <select v-model="form.status">
          <option value="">All</option>
          <option v-for="option in statusOptions" :key="option" :value="option">{{ option }}</option>
          <option v-if="form.status && !statusOptions.includes(form.status)" :value="form.status">{{ form.status }}</option>
        </select>
      </label>
      <label>
        Property type
        <input v-model="form.propertyType" type="text" placeholder="e.g. commercial">
      </label>
      <button type="submit">Apply</button>
    </form>

    <p v-if="pending">Loading...</p>
    <div v-else-if="error" role="alert">
      Couldn't load candidates.
      <button type="button" @click="refresh()">Retry</button>
    </div>
    <p v-else-if="!rows || rows.length === 0">No candidates match these filters.</p>
    <template v-else>
      <table>
        <thead>
          <tr>
            <th scope="col">Created</th>
            <th scope="col">Status</th>
            <th scope="col">Property type</th>
            <th scope="col">Address</th>
            <th scope="col">Scout</th>
            <th scope="col">Analysed</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.id">
            <td><NuxtLink :to="`/candidates/${row.id}`">{{ formatUtc(row.created_at) }}</NuxtLink></td>
            <td>{{ row.status }}</td>
            <td>{{ row.property_type ?? '-' }}</td>
            <td>{{ row.listing.address ?? '-' }}<template v-if="row.listing.postcode"> ({{ row.listing.postcode }})</template></td>
            <td>{{ row.scout_name ?? '-' }}</td>
            <td>{{ row.analysis ? 'Yes' : 'No' }}</td>
          </tr>
        </tbody>
      </table>
    </template>

    <nav v-if="!pending && !error && (rows?.length || offset > 0)" class="paging" aria-label="Pagination">
      <button type="button" :disabled="offset === 0" @click="goToOffset(Math.max(0, offset - PAGE_SIZE))">Previous</button>
      <span v-if="rows?.length">Rows {{ offset + 1 }}-{{ offset + rows.length }}</span>
      <button type="button" :disabled="!hasNext" @click="goToOffset(offset + PAGE_SIZE)">Next</button>
    </nav>
  </section>
</template>

<style scoped>
.filters { display: flex; gap: 1rem; align-items: flex-end; margin-bottom: 1rem; flex-wrap: wrap; }
.filters label { display: flex; flex-direction: column; gap: 0.25rem; font-size: 0.9rem; }
.paging { display: flex; gap: 1rem; align-items: center; margin-top: 1rem; }
</style>
