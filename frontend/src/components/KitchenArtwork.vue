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
    <g v-else-if="scene === 'fridge'" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7">
      <ellipse cx="81" cy="101" rx="48" ry="5" fill="#b48048" opacity=".21"/>
      <g stroke="#203e35">
        <path d="M48 93v6h8l2-6m45 0 2 6h8v-6" fill="#d2a167"/>
        <path d="M43 23q0-12 13-13l50 1q14 0 14 13v63q0 9-10 9H52q-9 0-9-9Z" fill="#315746"/>
        <path d="M49 26q0-8 8-8h46q8 0 8 8v31H49Z" fill="#765339"/>
        <path d="M49 64h62v22q0 5-6 5H56q-7 0-7-6Z" fill="#658270"/>
        <path d="M55 71v12m44-13v9" stroke="#d2a167" stroke-width="3"/>
      </g>
      <path class="fridge-glow" d="M51 26q0-6 7-6h44q7 0 7 6v29H51Z" fill="#f6d59a"/>
      <g class="fridge-produce">
        <path d="M76 52c-7-4-8-12-4-16 4 0 7 3 8 6-2-7 2-12 8-13 3 4 2 10-2 14 4-4 8-5 12-3-1 6-6 11-14 12Z" fill="#799358" stroke="#315746"/>
        <path d="m80 52 6-16" stroke="#315746"/>
        <path d="M64 40c7-3 13 1 13 6 0 6-6 9-12 8-8-1-10-10-1-14Z" fill="#ac4e37" stroke="#773c2d"/>
        <path d="m62 42 5-2 4 2m-4-2-1-3" stroke="#315746"/>
      </g>
      <path d="M50 55h60" stroke="#d2a167"/>
      <g class="fridge-door" stroke="#203e35">
        <path d="M47 25q0-11 11-11l45 1q11 0 11 11v33H47Z" fill="#53765f"/>
        <path d="M53 29q0-8 7-8h31" stroke="#8ca484"/>
        <path d="M102 33v13q0 4-3 5" stroke="#d2a167" stroke-width="4"/>
        <path d="M46 24v6m0 19v6" stroke="#d2a167" stroke-width="2.4"/>
      </g>
    </g>
    <g v-else-if="scene === 'journal'" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6">
      <ellipse cx="78" cy="96" rx="64" ry="6" fill="#b48048" opacity=".21"/>
      <path d="M15 37q32-9 61 3 23-12 51-5l4 52q-29-4-54 8-30-10-61-4Z" fill="#c7a87d" stroke="#79553c"/>
      <path d="M21 44v40m4-43v43m91-43 3 44m3-45 3 43" stroke="#aa895e"/>
      <path d="M22 31q29-7 54 7 24-13 45-8l4 51q-23-4-48 9-25-11-54-6Z" fill="#e9d3ad" stroke="#916b49"/>
      <path d="M22 31q29-7 54 7l1 48q-28-11-54-7Z" fill="#faf0da" stroke="#916b49"/>
      <path d="M31 41q15-3 28 3m-28 7q18-2 35 5m-35 4q15-2 28 3m-28 6q19-1 35 4" stroke="#be9c73"/>
      <g class="journal-page">
        <path d="M76 38q22-15 45-9l4 49q-24-5-48 8Z" fill="#fff3dc" stroke="#916b49"/>
        <path d="M85 45q13-8 27-7m-26 15q12-6 20-6m-20 14q13-7 26-7" stroke="#be9c73"/>
        <path d="M87 71q9-5 16-5" stroke="#658270"/>
      </g>
      <g class="journal-pen" stroke="#79553c">
        <path d="m128 78 1-8 15-37q2-4 5-2t1 5l-15 36Z" fill="#d2a167"/>
        <path d="m130 68 6 3-8 7Z" fill="#315746"/>
        <path d="m142 39 5 2m-3 1-4 11" stroke="#f7dda6"/>
      </g>
      <g class="journal-seal">
        <circle cx="108" cy="83" r="12" fill="#d2a167" opacity=".32"/>
        <path d="M99 83q-1-5 4-7 3-4 8-2 6 0 7 6 3 5-2 9-2 5-8 3-7 1-9-5Z" fill="#ac4e37" stroke="#773c2d"/>
        <path d="m104 83 3 3 5-6" stroke="#f0b782"/>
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
