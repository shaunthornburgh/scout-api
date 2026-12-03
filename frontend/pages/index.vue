<script setup lang="ts">
import type { Counts } from '~/utils/candidate'

const { data, pending, error, refresh } = await useFetch<Counts>('/api/candidates/counts')
</script>

<template>
  <section>
    <h1>Candidates overview</h1>
    <p v-if="pending">Loading...</p>
    <div v-else-if="error" role="alert">
      Couldn't load candidates.
      <button type="button" @click="refresh()">Retry</button>
    </div>
    <p v-else-if="!data || data.total === 0">No candidates yet.</p>
    <template v-else>
      <p><strong>{{ data.total }}</strong> candidates in total.</p>
      <table>
        <thead>
          <tr><th scope="col">Status</th><th scope="col">Count</th></tr>
        </thead>
        <tbody>
          <tr v-for="(count, status) in data.byStatus" :key="status">
            <td><NuxtLink :to="{ path: '/candidates', query: { status } }">{{ status }}</NuxtLink></td>
            <td>{{ count }}</td>
          </tr>
        </tbody>
      </table>
    </template>
  </section>
</template>
