<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { Candidate, Counts } from '~/utils/candidate'
import { formatUtc } from '~/utils/candidate'

const PAGE_SIZE = 50
// USelect items can't use an empty-string value, so "All" is a sentinel translated at the query boundary.
const ALL = '__all__'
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

const form = reactive({ status: status.value || ALL, propertyType: propertyType.value })
watch([status, propertyType], ([s, p]) => {
  form.status = s || ALL
  form.propertyType = p
})

const statusItems = computed(() => {
  const known = Object.keys(counts.value?.byStatus ?? {})
  const values = form.status !== ALL && !known.includes(form.status) ? [...known, form.status] : known
  return [{ label: 'All', value: ALL }, ...values.map((value) => ({ label: value, value }))]
})

function applyFilters() {
  navigateTo({
    query: {
      status: form.status === ALL ? undefined : form.status,
      property_type: form.propertyType.trim() || undefined,
    },
  })
}

function goToOffset(next: number) {
  navigateTo({ query: { ...route.query, offset: next > 0 ? String(next) : undefined } })
}

const hasNext = computed(() => (rows.value?.length ?? 0) === PAGE_SIZE)

const columns: TableColumn<Candidate>[] = [
  { accessorKey: 'created_at', header: 'Created' },
  { accessorKey: 'status', header: 'Status' },
  { accessorKey: 'property_type', header: 'Property type' },
  { id: 'address', header: 'Address' },
  { accessorKey: 'scout_name', header: 'Scout' },
  { id: 'analysed', header: 'Analysed' },
]
</script>

<template>
  <section class="space-y-6">
    <h1 class="text-2xl font-semibold text-highlighted">Candidates</h1>

    <UCard>
      <form class="flex flex-wrap items-end gap-4" @submit.prevent="applyFilters">
        <UFormField label="Status" name="status" class="w-48">
          <USelect v-model="form.status" :items="statusItems" class="w-full">
            <!-- Text markers instead of Nuxt UI's default Lucide icons, so nothing is fetched from Iconify. -->
            <template #trailing>
              <span aria-hidden="true" class="text-xs text-muted">▾</span>
            </template>
            <template #item="{ item }">
              <span class="flex w-full items-center justify-between gap-2">
                <span>{{ item.label }}</span>
                <span v-if="item.value === form.status" aria-hidden="true" class="text-xs">✓</span>
              </span>
            </template>
          </USelect>
        </UFormField>
        <UFormField label="Property type" name="property_type" class="w-56">
          <UInput v-model="form.propertyType" placeholder="e.g. commercial" class="w-full" />
        </UFormField>
        <UButton type="submit">Apply</UButton>
      </form>
    </UCard>

    <div v-if="pending" class="space-y-3" aria-busy="true">
      <p class="text-sm text-muted">Loading...</p>
      <USkeleton class="h-64 w-full" />
    </div>

    <UAlert v-else-if="error" role="alert" color="error" variant="subtle" title="Couldn't load candidates.">
      <template #actions>
        <UButton color="error" variant="outline" size="sm" @click="refresh()">Retry</UButton>
      </template>
    </UAlert>

    <p v-else-if="!rows || rows.length === 0" class="text-muted">No candidates match these filters.</p>

    <UCard v-else :ui="{ body: 'p-0 sm:p-0' }">
      <UTable :data="rows" :columns="columns">
        <template #created_at-cell="{ row }">
          <NuxtLink :to="`/candidates/${row.original.id}`" class="font-medium text-primary hover:underline">
            {{ formatUtc(row.original.created_at) }}
          </NuxtLink>
        </template>
        <template #status-cell="{ row }">
          <StatusBadge :status="row.original.status" />
        </template>
        <template #property_type-cell="{ row }">{{ row.original.property_type ?? '-' }}</template>
        <template #address-cell="{ row }">
          {{ row.original.listing.address ?? '-' }}<span v-if="row.original.listing.postcode" class="text-muted"> ({{ row.original.listing.postcode }})</span>
        </template>
        <template #scout_name-cell="{ row }">{{ row.original.scout_name ?? '-' }}</template>
        <template #analysed-cell="{ row }">{{ row.original.analysis ? 'Yes' : 'No' }}</template>
      </UTable>
    </UCard>

    <nav v-if="!pending && !error && (rows?.length || offset > 0)" class="paging flex items-center gap-4" aria-label="Pagination">
      <UButton color="neutral" variant="outline" :disabled="offset === 0" @click="goToOffset(Math.max(0, offset - PAGE_SIZE))">Previous</UButton>
      <span v-if="rows?.length" class="text-sm text-muted">Rows {{ offset + 1 }}-{{ offset + rows.length }}</span>
      <UButton color="neutral" variant="outline" :disabled="!hasNext" @click="goToOffset(offset + PAGE_SIZE)">Next</UButton>
    </nav>
  </section>
</template>
