<script setup lang="ts">
import type { Counts } from '~/utils/candidate'

const { data, pending, error, refresh } = await useFetch<Counts>('/api/candidates/counts')
</script>

<template>
  <section class="space-y-6">
    <h1 class="text-2xl font-semibold text-highlighted">Candidates overview</h1>

    <div v-if="pending" class="space-y-4" aria-busy="true">
      <p class="text-sm text-muted">Loading...</p>
      <USkeleton class="h-24 w-full" />
      <USkeleton class="h-32 w-full" />
    </div>

    <UAlert v-else-if="error" role="alert" color="error" variant="subtle" title="Couldn't load candidates.">
      <template #actions>
        <UButton color="error" variant="outline" size="sm" @click="refresh()">Retry</UButton>
      </template>
    </UAlert>

    <p v-else-if="!data || data.total === 0" class="text-muted">No candidates yet.</p>

    <template v-else>
      <UCard>
        <p>
          <span class="text-4xl font-semibold text-highlighted">{{ data.total }}</span>
          <span class="ml-2 text-muted">candidates in total.</span>
        </p>
      </UCard>

      <UCard>
        <template #header>
          <h2 class="font-semibold text-highlighted">By status</h2>
        </template>
        <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <li v-for="(count, status) in data.byStatus" :key="status">
            <NuxtLink
              :to="{ path: '/candidates', query: { status } }"
              class="block rounded-lg border border-default p-4 transition hover:bg-elevated focus-visible:outline-2 focus-visible:outline-primary"
            >
              <StatusBadge :status="String(status)" />
              <span class="mt-2 block text-2xl font-semibold text-highlighted">{{ count }}</span>
            </NuxtLink>
          </li>
        </ul>
      </UCard>
    </template>
  </section>
</template>
