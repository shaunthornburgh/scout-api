<script setup lang="ts">
// Status is free text from the API: known values get a colour, anything else stays neutral.
const COLORS: Record<string, 'info' | 'success'> = { new: 'info', approved: 'success' }

const props = defineProps<{ status: string }>()
const color = computed(() => COLORS[props.status] ?? 'neutral')
</script>

<template>
  <UBadge :color="color" variant="subtle">{{ props.status }}</UBadge>
</template>
