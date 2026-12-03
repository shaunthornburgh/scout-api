<template>
  <div class="shell">
    <header>
      <nav aria-label="Main">
        <NuxtLink to="/">Overview</NuxtLink>
        <NuxtLink to="/candidates">Candidates</NuxtLink>
      </nav>
    </header>
    <main>
      <slot />
    </main>
  </div>
</template>

<style>
body { margin: 0; font-family: system-ui, sans-serif; color: #1a1a1a; background: #fafafa; }
table { border-collapse: collapse; width: 100%; background: #fff; }
th, td { text-align: left; padding: 0.5rem 0.75rem; border-bottom: 1px solid #e5e5e5; vertical-align: top; }
th { font-weight: 600; background: #f3f3f3; }
[role='alert'] { padding: 0.75rem; border: 1px solid #d33; background: #fff1f1; color: #8a1010; }
button { cursor: pointer; }
</style>

<style scoped>
.shell { max-width: 72rem; margin: 0 auto; padding: 1rem 1.5rem 3rem; }
nav { display: flex; gap: 1.25rem; padding: 0.5rem 0 1rem; border-bottom: 1px solid #ddd; margin-bottom: 1.5rem; }
nav a { color: inherit; text-decoration: none; font-weight: 600; }
nav a.router-link-exact-active { text-decoration: underline; }
</style>
