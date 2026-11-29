<script setup>
defineProps({
  src: { type: String, required: true },
  alt: { type: String, default: '' },
  size: {
    type: String,
    default: 'md',
    validator: value => ['xs', 'sm', 'md', 'lg'].includes(value),
  },
  steam: { type: Boolean, default: false },
})
</script>

<template>
  <div class="craft-illus-wrap" :class="'is-' + size">
    <div class="craft-illus-motion" :class="{ 'has-steam': steam }">
      <img class="craft-illustration" :src="src" :alt="alt" />
      <svg v-if="steam" class="illustration-steam" viewBox="0 0 60 40" aria-hidden="true">
        <path d="M14 35c-8-9 7-12 .5-22" />
        <path d="M30 31c7-9-7-13-.8-24" />
        <path d="M46 36c-6.5-7 7-12 2.1-21" />
      </svg>
    </div>
  </div>
</template>

<style scoped>
.craft-illus-wrap { width: min(100%, 10rem); }
.craft-illus-wrap.is-xs { width: min(100%, 3rem); }
.craft-illus-wrap.is-sm { width: min(100%, 6rem); }
.craft-illus-wrap.is-lg { width: min(100%, 15rem); }
.craft-illus-motion {
  position: relative;
  animation: craft-illus-float 4.6s ease-in-out infinite;
}
.craft-illus-motion.has-steam { padding-top: 16%; }
.craft-illustration {
  display: block;
  width: 100%;
  height: auto;
  mix-blend-mode: multiply;
  transition: transform .45s cubic-bezier(.34, 1.56, .64, 1);
}
@media (hover: hover) {
  .craft-illus-wrap:hover .craft-illustration { transform: translateY(-3px) rotate(-2.5deg) scale(1.025); }
}
.illustration-steam {
  position: absolute;
  top: 0;
  left: 35%;
  width: 30%;
  overflow: visible;
  pointer-events: none;
  fill: none;
  stroke: #9e7956;
  stroke-width: 1.15;
  stroke-linecap: round;
}
.illustration-steam path { opacity: .42; animation: craft-illus-steam 3.9s ease-out infinite; }
.illustration-steam path:nth-child(2) { animation-delay: -1.3s; }
.illustration-steam path:nth-child(3) { animation-delay: -2.6s; }

@keyframes craft-illus-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-3px); }
}
@keyframes craft-illus-steam {
  0% { opacity: 0; transform: translateY(3px); }
  30% { opacity: .55; }
  100% { opacity: 0; transform: translate(2px, -7px); }
}
@media (prefers-reduced-motion: reduce) {
  .craft-illus-motion, .illustration-steam path { animation: none; }
  .craft-illus-wrap:hover .craft-illustration { transform: none; }
  .craft-illustration { transition: none; }
}
</style>
