export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: false },
  telemetry: false,
  modules: ['@nuxt/ui'],
  css: ['~/assets/css/main.css'],
  // System fonts only: no build-time Google Fonts download.
  ui: { fonts: false },
  // Server-only: never add these to `public`, or the key would ship to the browser.
  runtimeConfig: {
    scoutApiBase: '',
    scoutApiKey: '',
  },
  app: {
    head: { title: 'Scout candidates', htmlAttrs: { lang: 'en' } },
  },
})
