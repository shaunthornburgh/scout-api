export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: false },
  telemetry: false,
  // Server-only: never add these to `public`, or the key would ship to the browser.
  runtimeConfig: {
    scoutApiBase: '',
    scoutApiKey: '',
  },
  app: {
    head: { title: 'Scout candidates', htmlAttrs: { lang: 'en' } },
  },
})
