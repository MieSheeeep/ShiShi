<script setup>
defineProps({
  scene: { type: String, default: 'pot' },
  state: { type: String, default: 'idle' },
  cue: { type: String, default: '' },
})
</script>

<template>
  <svg class="kitchen-artwork" :class="['scene-' + scene, 'heat-' + state, cue && 'cue-' + cue]"
    viewBox="0 0 160 112" fill="none" aria-hidden="true" focusable="false">
    <g v-if="scene === 'seal'">
      <ellipse cx="80" cy="94" rx="43" ry="6" fill="#966539" opacity=".18"/>
      <g class="seal-mark" stroke="#a54836" stroke-width="2.2">
        <path d="m48 72 12-8 47 1 8 8-3 21-11 5-43-2-9-8Z" stroke-dasharray="3 2"/>
        <path d="m61 79 14 9 23-15" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="m41 66-8-4m82 1 7-6m-7 35 9 5" stroke-linecap="round"/>
      </g>
      <g class="seal-handle" stroke="#623b28" stroke-width="1.8" stroke-linejoin="round">
        <path d="M59 53h42l8 8-4 11H55l-4-11Z" fill="#bd754f"/>
        <path d="M68 53v-8c-5-3-8-9-7-16 1-10 9-16 20-16 12 0 19 7 19 17 0 7-2 12-8 16v7Z" fill="#dcaa6e"/>
        <path d="M58 63h43M69 29c1-5 5-8 10-8" stroke="#86532e" stroke-linecap="round"/>
      </g>
    </g>
    <g v-else>
      <ellipse cx="81" cy="99" rx="64" ry="5" fill="#b48048" opacity=".21"/>
      <g v-if="scene === 'kitchen'" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7">
        <path d="M14 30c1-2 6-2 7 1l11 36-6 2-14-35Z" fill="#d4a367" stroke="#794c33"/>
        <path d="M18 67c5-7 12-9 17-3 5 6 4 17-2 23-7 5-16-8-15-20Z" fill="#c58952" stroke="#794c33"/>
        <path d="M21 72c0 6 4 9 7 10M17 35l8 24" stroke="#875434"/>
        <path d="M122 94c1-8 9-12 16-8 3-6 9-6 13-3-2 9-11 15-24 15Z" fill="#677e4b" stroke="#314c39"/>
        <path d="m125 96 22-10" stroke="#314c39"/>
        <path d="M123 91c7-3 12 1 11 6s-12 7-18 2c-3-3-1-7 7-8Z" fill="#ac4e37" stroke="#773c2d"/>
      </g>
      <g class="pot-fire" stroke-linejoin="round">
        <path d="M59 95c-2-6 4-9 2-14 7 4 8 8 7 13Z" fill="#a84d35"/>
        <path d="M69 96c-3-6 7-13 6-19 7 6 9 13 6 19Z" fill="#cf8748"/>
        <path d="M87 96c-4-8 5-11 4-16 7 5 9 11 5 16Z" fill="#a84d35"/>
      </g>
      <g class="pot-steam" stroke="#956237" stroke-width="2" stroke-linecap="round">
        <path d="M55 41c-8-7 8-10 3-19"/>
        <path d="M81 34c7-7-8-11-2-20"/>
        <path d="M104 42c-7-7 8-10 4-18"/>
      </g>
      <g class="pot-bubbles" fill="#d49a54">
        <circle cx="70" cy="49" r="2.4"/><circle cx="88" cy="45" r="3"/><circle cx="98" cy="51" r="1.8"/>
      </g>
      <g class="pot-ingredients" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5">
        <path d="m65 43-6-9 10-7 7 8Z" fill="#c76040" stroke="#824532"/>
        <path d="M85 33c-1-5 9-10 16-9-1 8-5 13-13 15Z" fill="#7e8e55" stroke="#3e634a"/>
        <path d="m92 33 6-6" stroke="#3e634a"/>
      </g>
      <path d="M48 61c-12-8-21-4-17 4 3 5 9 5 17 6m65-10c12-8 20-4 17 3-2 5-9 7-18 7" stroke="#2a4c3d" stroke-width="4" stroke-linecap="round"/>
      <path d="M43 59c1 21 11 34 37 34 24 0 36-13 37-34Z" fill="#315746" stroke="#203e35" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M50 68c3 12 7 16 15 19m-14-24c20 7 41 7 59 0" stroke="#79906b" stroke-width="1.8" stroke-linecap="round"/>
      <g class="pot-lid" stroke-linecap="round" stroke-linejoin="round">
        <path d="M43 58c9-11 21-14 37-14 15 0 28 3 36 14-16 4-56 5-73 0Z" fill="#54775e" stroke="#203e35" stroke-width="2.2"/>
        <path d="M69 45c0-8 19-9 20 0m-39 12c12-8 30-8 41-6" stroke="#d2a167" stroke-width="2.2"/>
      </g>
      <g class="pot-sparks" stroke="#ad613a" stroke-width="2" stroke-linecap="round">
        <path d="m42 52-6-2m82-1 7-4m-84-6-3-5m80 4 3-6"/>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.kitchen-artwork { display: block; width: 100%; max-width: 100%; pointer-events: none; overflow: visible; }
.kitchen-artwork g, .kitchen-artwork .pot-steam path, .kitchen-artwork .pot-bubbles circle { transform-box: fill-box; transform-origin: center; }
.pot-fire, .pot-bubbles, .pot-ingredients, .pot-sparks { opacity: 0; }
.pot-steam { opacity: .55; }
.heat-idle .pot-steam { opacity: .35; }
:is(.heat-warming, .heat-boiling) .pot-fire { opacity: 1; transform-origin: center bottom; }
.heat-boiling .pot-bubbles { opacity: 1; }
.cue-seal .seal-mark { opacity: 1; }
@media (prefers-reduced-motion: no-preference) {
  :is(.heat-invite, .heat-warming, .heat-boiling) .pot-steam path { animation: art-steam 2.9s var(--art-ease) infinite; }
  :is(.heat-invite, .heat-warming, .heat-boiling) .pot-steam path:nth-child(2) { animation-duration: 2.1s; animation-delay: -.8s; }
  :is(.heat-invite, .heat-warming, .heat-boiling) .pot-steam path:nth-child(3) { animation-duration: 3.4s; animation-delay: -1.7s; }
  .heat-invite .pot-lid { animation: art-lid 5.2s var(--art-ease) infinite; }
  .heat-boiling .pot-lid { animation: art-lid 1.2s var(--art-ease) infinite; }
  :is(.heat-warming, .heat-boiling) .pot-fire { animation: art-fire 1.35s ease-in-out infinite alternate; }
  .heat-boiling .pot-fire { animation-duration: .56s; }
  .heat-boiling .pot-bubbles circle { animation: art-steam .8s ease-out infinite; }
  .heat-boiling .pot-bubbles circle:nth-child(2) { animation-delay: -.36s; }
  .heat-boiling .pot-bubbles circle:nth-child(3) { animation-delay: -.56s; }
  .cue-drop .pot-ingredients { animation: art-drop var(--art-cue) var(--art-ease) both; }
  .cue-drop .pot-lid { animation: art-drop-lid var(--art-cue) var(--art-ease) both; }
  :is(.cue-drop, .heat-ready) .pot-sparks { animation: art-sparks var(--art-cue) ease-out both; }
  .cue-seal .seal-handle { animation: art-seal var(--art-cue) var(--art-press) both; }
  .cue-seal .seal-mark { animation: art-imprint var(--art-cue) ease-out both; }
}
@keyframes art-steam { 0% { opacity: 0; transform: translateY(4px); } 30% { opacity: 1; } 100% { opacity: 0; transform: translate(2px, -9px); } }
@keyframes art-lid { 0%, 64%, 100% { transform: none; } 73% { transform: translateY(-4px) rotate(-2deg); } 84% { transform: translateY(-1px) rotate(1deg); } }
@keyframes art-fire { from { transform: scale(.97, .79) skewX(-4deg); } to { transform: scale(1.08, 1.05) skewX(5deg); } }
@keyframes art-drop { 0% { opacity: 0; transform: translateY(-16px) rotate(-10deg); } 18% { opacity: 1; } 47% { transform: translateY(17px) rotate(8deg); } 62% { opacity: .8; transform: translateY(10px); } 80%, 100% { opacity: 0; transform: translateY(23px); } }
@keyframes art-drop-lid { 0%, 100% { transform: none; } 30%, 48% { transform: translate(6px, -9px) rotate(9deg); } 76% { transform: translateY(-2px); } }
@keyframes art-sparks { 0%, 23%, 100% { opacity: 0; } 50% { opacity: .9; transform: scale(1.13); } }
@keyframes art-seal { 0% { transform: translateY(-9px); } 45% { transform: translateY(12px) scaleY(.93); } 66% { transform: translateY(-5px); } 100% { transform: none; } }
@keyframes art-imprint { 0%, 43% { opacity: 0; } 49% { opacity: 1; transform: scale(1.04); } 100% { opacity: 1; } }
</style>
