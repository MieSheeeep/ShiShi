<script setup>
defineProps({
  size: { type: Number, default: 26 },
  animated: { type: Boolean, default: true },
})
</script>

<template>
  <svg
    class="chef-emblem" :class="{ 'is-animated': animated }"
    :width="size" :height="size" viewBox="0 0 48 48"
    fill="none" stroke="currentColor" stroke-width="1.75"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"
  >
    <g class="emblem-steam" stroke-width="1.25">
      <path d="M15 17c-3.1-3.4 3-4.8.8-8.3" />
      <path d="M24 15c3.3-3.5-3.2-5.7-.2-9.5" />
      <path d="M33 17c-2.6-3 3.9-4.7 1.9-8.1" />
    </g>
    <path d="M10.7 27.8c-4.2-2.9-7.7-1.4-6 1.5 1 1.7 3.5 2.5 7 2.5m25.4-4.2c4.3-2.7 7.9-1.4 6.2 1.6-1 1.6-3.6 2.5-7 2.5" />
    <path d="M10.7 27.4c.8 10 4.4 15 13.4 15 9.1 0 12.4-5.3 13.1-15.2Z" fill="currentColor" fill-opacity=".09" />
    <path d="M10 27.4c2.9-3.7 7.6-5.7 14-5.8 6.5 0 11.3 1.9 14 5.5-8.6 1.3-19 1.5-28 .3Z" />
    <path d="M21 21.5c-.8-3.2 6.7-3.7 6-.2" fill="#d8a85c" stroke="#d8a85c" />
    <path d="M15.8 34.7c.9 2.1 2.2 3.4 4.1 4" stroke-width="1.15" opacity=".55" />
  </svg>
</template>

<style scoped>
.chef-emblem { display: inline-block; flex: none; vertical-align: middle; }
.emblem-steam path { opacity: .62; }
.is-animated .emblem-steam path { animation: emblem-steam-rise 2.8s ease-in-out infinite; }
.is-animated .emblem-steam path:nth-child(2) { animation-delay: -.94s; }
.is-animated .emblem-steam path:nth-child(3) { animation-delay: -1.88s; }

@keyframes emblem-steam-rise {
  0% { opacity: 0; transform: translateY(2px); }
  35% { opacity: .75; }
  100% { opacity: 0; transform: translateY(-5px); }
}

@media (prefers-reduced-motion: reduce) {
  .is-animated .emblem-steam path { animation: none; }
}
</style>
