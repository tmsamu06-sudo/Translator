<script setup>
defineProps({ featured: Boolean, mirrored: Boolean });
</script>

<template>
  <svg
    class="landscape"
    :class="{ featured }"
    aria-hidden="true"
    viewBox="0 0 400 200"
    preserveAspectRatio="none"
  >
    <g fill="currentColor" :transform="mirrored ? 'translate(400 0) scale(-1 1)' : null">
      <path opacity=".16" d="M0 130L61 87 92 99 111 96 154 119 199 93 223 87 248 66 266 82 289 90 308 108 370 69 400 60V200H0Z" />
      <path opacity=".27" d="M0 85Q34 88 74 115T148 132L209 106 241 120 279 122 342 93 366 99 400 80V200H0Z" />
      <path opacity=".36" d="M0 108Q40 91 109 137L156 147 217 139 275 154 322 147Q365 114 400 107V200H0Z" />
      <path :fill="featured ? '#254986' : 'currentColor'" opacity=".63" d="M0 140Q53 129 120 160L216 174Q289 166 341 139L400 130V200H0Z" />
      <path :fill="featured ? '#112e65' : 'currentColor'" opacity=".83" d="M0 162Q70 148 171 196L240 200 345 169 400 145V200H0Z" />
    </g>
    <path :stroke="featured ? '#132d67' : 'currentColor'" fill="none" stroke-width="1.6" stroke-linecap="round" d="M205 59q6 -1 9 5q3 -7 10 -8M230 43q5 0 7 4q3 -5 8 -5M180 48q4 0 6 3q2 -4 6 -4" />
    <path v-if="featured" fill="#112e65" d="M301 185v-34l-9 -2 14 -7v-7l-10 -2 13 -7v-6l-9 -2 12 -7 3 -13 3 13 12 7 -9 2v6l13 7 -10 2v7l14 7 -9 2v34z" />
  </svg>
</template>

<style scoped>
.landscape {
  position: absolute;
  inset: 0 0 0 auto;
  width: 100%;
  height: 100%;
  background: radial-gradient(circle at 78% 34%, white min(4vw, 20px), transparent calc(min(4vw, 20px) + 1px));
}

.featured {
  width: 65%;
  color: #a9cdff;
  background: radial-gradient(circle at 76% 31%, #ffdfac min(6vw, 34px), transparent calc(min(6vw, 34px) + 1px)) #345da6;
  mask-image: linear-gradient(90deg, transparent, black 64%);
}
</style>
