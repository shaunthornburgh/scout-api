<template>
  <div class="min-h-screen bg-default text-default">
    <header class="border-b border-default bg-elevated/50">
      <div class="mx-auto flex h-14 max-w-6xl items-center gap-8 px-6">
        <span class="font-semibold text-highlighted">Scout candidates</span>
        <nav aria-label="Main" class="flex gap-1">
          <ULink
            to="/"
            exact
            class="rounded-md px-3 py-1.5 text-sm font-medium"
            active-class="bg-elevated text-highlighted"
            inactive-class="text-muted hover:text-highlighted"
          >Overview</ULink>
          <ULink
            to="/candidates"
            class="rounded-md px-3 py-1.5 text-sm font-medium"
            active-class="bg-elevated text-highlighted"
            inactive-class="text-muted hover:text-highlighted"
          >Candidates</ULink>
        </nav>
      </div>
    </header>
    <main class="mx-auto max-w-6xl px-6 py-8">
      <slot />
    </main>
  </div>
</template>
